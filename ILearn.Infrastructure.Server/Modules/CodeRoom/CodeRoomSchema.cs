namespace ILearn.Infrastructure.Curriculum;

static class CodeRoomSchema
{
    public const string DefinitionTablesSql = """
        CREATE TABLE IF NOT EXISTS code_room_templates (
            id text PRIMARY KEY CHECK (btrim(id) <> ''),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            description text NOT NULL CHECK (btrim(description) <> ''),
            accepts_code boolean NOT NULL
        );

        CREATE TABLE IF NOT EXISTS code_room_subjects (
            id text PRIMARY KEY CHECK (id ~ '^[a-z0-9][a-z0-9-]*$'),
            course_id text REFERENCES curriculum_courses(id),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> '')
        );
        """;

    public const string ExerciseTablesSql = """
        CREATE TABLE IF NOT EXISTS code_room_exercises (
            exercise_key text PRIMARY KEY CHECK (btrim(exercise_key) <> ''),
            subject_id text NOT NULL REFERENCES code_room_subjects(id) ON DELETE CASCADE,
            chapter_id text REFERENCES curriculum_chapters(id),
            topic_code text NOT NULL CHECK (btrim(topic_code) <> ''),
            topic_title text NOT NULL CHECK (btrim(topic_title) <> ''),
            template_id text NOT NULL REFERENCES code_room_templates(id),
            activity_id text NOT NULL CHECK (btrim(activity_id) <> ''),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0),
            kind text NOT NULL CHECK (kind IN ('workshop','explain','repair')),
            title text NOT NULL CHECK (btrim(title) <> ''),
            prompt text NOT NULL CHECK (btrim(prompt) <> ''),
            code text NOT NULL DEFAULT '',
            answer_format text NOT NULL DEFAULT '',
            preparation text,
            hint text NOT NULL DEFAULT '',
            explanation text NOT NULL DEFAULT '',
            solution text NOT NULL DEFAULT '',
            solution_code text NOT NULL DEFAULT '',
            accepted_answers text[] NOT NULL DEFAULT '{}',
            rubric_criteria text[] NOT NULL DEFAULT '{}',
            placeholder text,
            UNIQUE (subject_id, topic_code, activity_id),
            CHECK (chapter_id IS NULL OR chapter_id = topic_code)
        );

        CREATE INDEX IF NOT EXISTS code_room_exercises_subject ON code_room_exercises(subject_id, sort_order);
        CREATE INDEX IF NOT EXISTS code_room_exercises_chapter ON code_room_exercises(chapter_id) WHERE chapter_id IS NOT NULL;

        CREATE TABLE IF NOT EXISTS code_room_exercise_files (
            exercise_key text NOT NULL REFERENCES code_room_exercises(exercise_key) ON DELETE CASCADE,
            file_path text NOT NULL CHECK (btrim(file_path) <> ''),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            content text NOT NULL,
            PRIMARY KEY (exercise_key, file_path),
            UNIQUE (exercise_key, sort_order) DEFERRABLE
        );
        """;

    public static readonly string[] TableNames =
    [
        "code_room_templates",
        "code_room_subjects",
        "code_room_exercises",
        "code_room_exercise_files"
    ];
}
