namespace ILearn.Infrastructure.Curriculum;

static class AcademySchema
{
    public const string CoreTablesSql = """
        CREATE TABLE IF NOT EXISTS curriculum_courses (
            id text PRIMARY KEY CHECK (id ~ '^[a-z0-9][a-z0-9-]*$'),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            display_title text NOT NULL CHECK (btrim(display_title) <> ''),
            summary text NOT NULL,
            track text NOT NULL DEFAULT 'reference' CHECK (track IN ('core', 'reference'))
        );

        ALTER TABLE curriculum_courses ADD COLUMN IF NOT EXISTS track text NOT NULL DEFAULT 'reference';
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'curriculum_courses_track_check') THEN
                ALTER TABLE curriculum_courses ADD CONSTRAINT curriculum_courses_track_check CHECK (track IN ('core', 'reference'));
            END IF;
        END $$;

        CREATE TABLE IF NOT EXISTS curriculum_course_placements (
            course_id text REFERENCES curriculum_courses(id) ON DELETE CASCADE,
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            skill text NOT NULL,
            prompt text NOT NULL,
            code text NOT NULL DEFAULT '',
            options text[] NOT NULL DEFAULT '{}',
            option_hints text[] NOT NULL DEFAULT '{}',
            answer_index integer NOT NULL CHECK (answer_index >= 0),
            feedback text NOT NULL,
            recommended_topic_id text,
            PRIMARY KEY (course_id, sort_order)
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
        """;

    public const string ActivityAndAssessmentTablesSql = """
        CREATE TABLE IF NOT EXISTS curriculum_activities (
            chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            id text NOT NULL CHECK (id ~ '^[a-zA-Z0-9][a-zA-Z0-9-]*$'),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0),
            kind text NOT NULL CHECK (kind IN ('choice','bug-line','fill-blank','order','match','repair','explain','workshop')),
            title text NOT NULL CHECK (btrim(title) <> ''),
            prompt text NOT NULL CHECK (btrim(prompt) <> ''),
            code text NOT NULL DEFAULT '',
            answer_format text NOT NULL DEFAULT '',
            options text[] NOT NULL DEFAULT '{}',
            option_hints text[] NOT NULL DEFAULT '{}',
            rows text[] NOT NULL DEFAULT '{}',
            answers text[] NOT NULL DEFAULT '{}',
            accepted_answers text[] NOT NULL DEFAULT '{}',
            rubric_criteria text[] NOT NULL DEFAULT '{}',
            code_room_template text REFERENCES code_room_templates(id),
            placeholder text,
            explanation text NOT NULL DEFAULT '',
            hint text NOT NULL DEFAULT '',
            solution text NOT NULL DEFAULT '',
            solution_code text NOT NULL DEFAULT '',
            multiple boolean NOT NULL DEFAULT false,
            PRIMARY KEY (chapter_id, id),
            UNIQUE (chapter_id, sort_order) DEFERRABLE
        );

        CREATE TABLE IF NOT EXISTS curriculum_activity_files (
            chapter_id text NOT NULL,
            activity_id text NOT NULL,
            file_path text NOT NULL CHECK (btrim(file_path) <> ''),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            content text NOT NULL,
            PRIMARY KEY (chapter_id, activity_id, file_path),
            FOREIGN KEY (chapter_id, activity_id) REFERENCES curriculum_activities(chapter_id, id) ON DELETE CASCADE,
            UNIQUE (chapter_id, activity_id, sort_order) DEFERRABLE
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
            content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0),
            skill text NOT NULL,
            kind text,
            prompt text NOT NULL,
            code text,
            answer text NOT NULL,
            accepted_answers text[],
            feedback text NOT NULL,
            options text[],
            option_hints text[],
            placeholder text,
            PRIMARY KEY (chapter_id, variant_order, question_order)
        );

        CREATE TABLE IF NOT EXISTS curriculum_retired_xp (
            activity_key text PRIMARY KEY,
            xp integer NOT NULL CHECK (xp > 0)
        );

        CREATE TABLE IF NOT EXISTS curriculum_chapter_job_ready (
            chapter_id text PRIMARY KEY REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            is_foundation_primer boolean NOT NULL DEFAULT false,
            problem_solved text NOT NULL,
            when_not_to_use text NOT NULL,
            essential_prereqs_note text NOT NULL DEFAULT '',
            review_deep_summary text NOT NULL,
            red_flags text[] NOT NULL DEFAULT '{}',
            project_checklist text[] NOT NULL DEFAULT '{}',
            interview_scenario_title text NOT NULL DEFAULT '',
            interview_main_question text NOT NULL DEFAULT '',
            interview_code text NOT NULL DEFAULT '',
            interview_model_answer text NOT NULL DEFAULT '',
            interview_follow_ups text[] NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS curriculum_chapter_interview_scenarios (
            chapter_id text REFERENCES curriculum_chapter_job_ready(chapter_id) ON DELETE CASCADE,
            scenario_order integer NOT NULL CHECK (scenario_order >= 1),
            scenario_title text NOT NULL,
            main_question text NOT NULL,
            code text NOT NULL DEFAULT '',
            model_answer text NOT NULL,
            follow_ups text[] NOT NULL DEFAULT '{}',
            PRIMARY KEY (chapter_id, scenario_order)
        );

        CREATE TABLE IF NOT EXISTS curriculum_chapter_interview_rubric (
            chapter_id text REFERENCES curriculum_chapter_job_ready(chapter_id) ON DELETE CASCADE,
            scenario_order integer NOT NULL DEFAULT 0 CHECK (scenario_order >= 0),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            criterion text NOT NULL,
            weight integer NOT NULL CHECK (weight > 0),
            red_flag_hint text NOT NULL DEFAULT '',
            PRIMARY KEY (chapter_id, scenario_order, sort_order)
        );

        ALTER TABLE curriculum_chapter_interview_rubric
            ADD COLUMN IF NOT EXISTS scenario_order integer NOT NULL DEFAULT 0 CHECK (scenario_order >= 0);

        DO $$
        DECLARE
            pk_name text;
            pk_cols integer;
        BEGIN
            SELECT c.conname, array_length(c.conkey, 1)
              INTO pk_name, pk_cols
              FROM pg_constraint c
             WHERE c.conrelid = 'public.curriculum_chapter_interview_rubric'::regclass
               AND c.contype = 'p';
            IF pk_name IS NOT NULL AND pk_cols = 2 THEN
                EXECUTE format('ALTER TABLE public.curriculum_chapter_interview_rubric DROP CONSTRAINT %I', pk_name);
                ALTER TABLE public.curriculum_chapter_interview_rubric ADD PRIMARY KEY (chapter_id, scenario_order, sort_order);
            END IF;
        END;
        $$;
        """;

    public static readonly string[] TableNames =
    [
        "curriculum_courses",
        "curriculum_course_placements",
        "curriculum_phases",
        "curriculum_chapters",
        "curriculum_chapter_prerequisites",
        "curriculum_chapter_job_ready",
        "curriculum_chapter_interview_scenarios",
        "curriculum_chapter_interview_rubric",
        "curriculum_sessions",
        "curriculum_activities",
        "curriculum_activity_files",
        "curriculum_session_activities",
        "curriculum_assessment_questions",
        "curriculum_retired_xp"
    ];
}
