using Npgsql;

namespace ILearn.Infrastructure.Learning;

static class CurriculumSchema
{
    public static async Task Initialize(NpgsqlDataSource source, CancellationToken cancellationToken)
    {
        await using var connection = await source.OpenConnectionAsync(cancellationToken);
        await using var transaction = await connection.BeginTransactionAsync(cancellationToken);
        await using var command = new NpgsqlCommand(Definition, connection, transaction);
        await command.ExecuteNonQueryAsync(cancellationToken);
        await transaction.CommitAsync(cancellationToken);
    }

    const string Definition = """
        SELECT pg_advisory_xact_lock(hashtextextended('ILearn.CurriculumSchema', 0));

        CREATE TABLE IF NOT EXISTS curriculum_revision (
            singleton boolean PRIMARY KEY CHECK (singleton),
            revision bigint NOT NULL DEFAULT 0,
            study_routine boolean NOT NULL DEFAULT false
        );
        ALTER TABLE curriculum_revision ADD COLUMN IF NOT EXISTS study_routine boolean NOT NULL DEFAULT false;
        INSERT INTO curriculum_revision(singleton) VALUES (true) ON CONFLICT DO NOTHING;

        CREATE TABLE IF NOT EXISTS curriculum_courses (
            id text PRIMARY KEY CHECK (id ~ '^[a-z0-9][a-z0-9-]*$'),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            display_title text NOT NULL CHECK (btrim(display_title) <> ''),
            summary text NOT NULL
        );
        CREATE TABLE IF NOT EXISTS curriculum_phases (
            course_id text REFERENCES curriculum_courses(id) ON DELETE CASCADE,
            number integer CHECK (number >= 0),
            title text NOT NULL,
            PRIMARY KEY (course_id, number)
        );
        CREATE TABLE IF NOT EXISTS curriculum_chapters (
            id text PRIMARY KEY CHECK (id ~ '^[A-Z0-9][A-Z0-9-]*$'),
            course_id text NOT NULL,
            phase_number integer NOT NULL,
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            summary text NOT NULL,
            topics text NOT NULL,
            objective text NOT NULL,
            example text NOT NULL,
            example_output text NOT NULL,
            archived boolean NOT NULL DEFAULT false,
            FOREIGN KEY (course_id, phase_number) REFERENCES curriculum_phases(course_id, number)
        );
        CREATE TABLE IF NOT EXISTS curriculum_chapter_prerequisites (
            chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            prerequisite_id text REFERENCES curriculum_chapters(id),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            PRIMARY KEY (chapter_id, prerequisite_id),
            UNIQUE (chapter_id, sort_order) DEFERRABLE,
            CHECK (chapter_id <> prerequisite_id)
        );
        CREATE INDEX IF NOT EXISTS curriculum_chapters_course_phase ON curriculum_chapters(course_id, phase_number);
        CREATE INDEX IF NOT EXISTS curriculum_chapter_prerequisites_parent ON curriculum_chapter_prerequisites(prerequisite_id);
        CREATE TABLE IF NOT EXISTS curriculum_sessions (
            chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            resume_index integer CHECK (resume_index >= 0 AND resume_index < 2147483647),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            goal text NOT NULL,
            body text NOT NULL,
            common_mistake text NOT NULL,
            practice_prompt text,
            practice_criteria text,
            show_with_activity boolean,
            PRIMARY KEY (chapter_id, resume_index),
            UNIQUE (chapter_id, sort_order) DEFERRABLE,
            CHECK ((practice_prompt IS NULL) = (practice_criteria IS NULL) AND
                   (practice_prompt IS NULL) = (show_with_activity IS NULL))
        );
        CREATE TABLE IF NOT EXISTS curriculum_activities (
            chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            id text NOT NULL CHECK (id ~ '^[a-zA-Z0-9][a-zA-Z0-9-]*$'),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            kind text NOT NULL,
            title text NOT NULL,
            prompt text NOT NULL,
            data json NOT NULL CHECK (json_typeof(data) = 'object'),
            PRIMARY KEY (chapter_id, id),
            UNIQUE (chapter_id, sort_order) DEFERRABLE
        );
        CREATE TABLE IF NOT EXISTS curriculum_session_activities (
            chapter_id text NOT NULL,
            resume_index integer NOT NULL,
            activity_id text NOT NULL,
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            PRIMARY KEY (chapter_id, activity_id),
            FOREIGN KEY (chapter_id, resume_index) REFERENCES curriculum_sessions(chapter_id, resume_index) ON DELETE CASCADE,
            FOREIGN KEY (chapter_id, activity_id) REFERENCES curriculum_activities(chapter_id, id) ON DELETE CASCADE,
            UNIQUE (chapter_id, resume_index, sort_order) DEFERRABLE
        );
        CREATE TABLE IF NOT EXISTS curriculum_assessment_questions (
            chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            variant_order integer CHECK (variant_order >= 0),
            question_order integer CHECK (question_order >= 0),
            skill text NOT NULL,
            prompt text NOT NULL,
            answer text NOT NULL,
            feedback text NOT NULL,
            options text[],
            PRIMARY KEY (chapter_id, variant_order, question_order)
        );
        ALTER TABLE curriculum_assessment_questions
            ADD COLUMN IF NOT EXISTS content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0);
        CREATE TABLE IF NOT EXISTS curriculum_foundations (
            id text PRIMARY KEY,
            course_id text NOT NULL REFERENCES curriculum_courses(id),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            data jsonb NOT NULL CHECK (data ? 'Id' AND data->>'Id' = id AND data->>'Path' = course_id)
        );
        CREATE TABLE IF NOT EXISTS curriculum_code_templates (
            id text PRIMARY KEY CHECK (btrim(id) <> ''),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            description text NOT NULL CHECK (btrim(description) <> ''),
            accepts_code boolean NOT NULL
        );
        CREATE TABLE IF NOT EXISTS curriculum_code_samples (
            exercise_key text PRIMARY KEY,
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            data json NOT NULL CHECK (json_typeof(data) = 'object')
        );
        CREATE TABLE IF NOT EXISTS curriculum_interviews (
            id text PRIMARY KEY,
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            data json NOT NULL CHECK (data->>'Id' IS NOT NULL AND data->>'Id' = id)
        );
        CREATE TABLE IF NOT EXISTS curriculum_catalog (
            sort_order integer PRIMARY KEY CHECK (sort_order >= 0),
            label text NOT NULL CHECK (btrim(label) <> '')
        );

        CREATE TABLE IF NOT EXISTS curriculum_retired_xp (
            activity_key text PRIMARY KEY,
            xp integer NOT NULL CHECK (xp > 0)
        );

        CREATE OR REPLACE FUNCTION bump_curriculum_revision() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            UPDATE curriculum_revision SET revision = revision + 1 WHERE singleton;
            RETURN NULL;
        END;
        $$;
        DO $$
        DECLARE relation text;
        BEGIN
            FOREACH relation IN ARRAY ARRAY['curriculum_courses', 'curriculum_phases', 'curriculum_chapters',
                'curriculum_chapter_prerequisites', 'curriculum_sessions', 'curriculum_activities',
                'curriculum_session_activities', 'curriculum_assessment_questions', 'curriculum_foundations',
                'curriculum_code_templates', 'curriculum_code_samples', 'curriculum_interviews', 'curriculum_catalog', 'curriculum_retired_xp'] LOOP
                EXECUTE format('CREATE OR REPLACE TRIGGER curriculum_changed AFTER INSERT OR UPDATE OR DELETE OR TRUNCATE ON %I '
                    'FOR EACH STATEMENT EXECUTE FUNCTION bump_curriculum_revision()', relation);
            END LOOP;
        END;
        $$;
        """;
}
