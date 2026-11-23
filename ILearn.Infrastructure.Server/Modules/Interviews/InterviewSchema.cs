namespace ILearn.Infrastructure.Curriculum;

static class InterviewSchema
{
    public const string TablesSql = """
        CREATE TABLE IF NOT EXISTS interview_subjects (
            id text PRIMARY KEY CHECK (id ~ '^[a-z0-9][a-z0-9-]*$'),
            course_id text NOT NULL REFERENCES curriculum_courses(id),
            sort_order integer NOT NULL UNIQUE DEFERRABLE CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            selection_note text NOT NULL CHECK (btrim(selection_note) <> ''),
            reviewed_on date NOT NULL
        );

        CREATE TABLE IF NOT EXISTS interview_sources (
            subject_id text NOT NULL REFERENCES interview_subjects(id) ON DELETE CASCADE,
            id text NOT NULL CHECK (btrim(id) <> ''),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            url text NOT NULL CHECK (url ~ '^https://'),
            role text NOT NULL CHECK (role IN ('selection','verification')),
            PRIMARY KEY (subject_id, id),
            UNIQUE (subject_id, sort_order) DEFERRABLE
        );

        CREATE TABLE IF NOT EXISTS interview_questions (
            subject_id text NOT NULL REFERENCES interview_subjects(id) ON DELETE CASCADE,
            id text NOT NULL CHECK (btrim(id) <> ''),
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0),
            category text NOT NULL CHECK (btrim(category) <> ''),
            level text NOT NULL CHECK (level IN ('مقدماتی','متوسط','پیشرفته')),
            title text NOT NULL CHECK (btrim(title) <> ''),
            prompt text NOT NULL CHECK (btrim(prompt) <> ''),
            code text NOT NULL DEFAULT '',
            answer_format text NOT NULL DEFAULT 'text',
            hint text NOT NULL DEFAULT '',
            explanation text NOT NULL DEFAULT '',
            solution text NOT NULL DEFAULT '',
            solution_code text NOT NULL DEFAULT '',
            accepted_answers text[] NOT NULL DEFAULT '{}',
            rubric_criteria text[] NOT NULL DEFAULT '{}',
            placeholder text,
            preparation_chapter_id text,
            preparation_resume_index integer,
            PRIMARY KEY (subject_id, id),
            UNIQUE (subject_id, sort_order) DEFERRABLE,
            CHECK ((preparation_chapter_id IS NULL) = (preparation_resume_index IS NULL)),
            FOREIGN KEY (preparation_chapter_id, preparation_resume_index)
                REFERENCES curriculum_sessions(chapter_id, resume_index)
        );

        CREATE TABLE IF NOT EXISTS interview_question_sources (
            subject_id text NOT NULL,
            question_id text NOT NULL,
            source_id text NOT NULL,
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            PRIMARY KEY (subject_id, question_id, source_id),
            UNIQUE (subject_id, question_id, sort_order) DEFERRABLE,
            FOREIGN KEY (subject_id, question_id) REFERENCES interview_questions(subject_id, id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id, source_id) REFERENCES interview_sources(subject_id, id) ON DELETE CASCADE
        );
        """;

    public static readonly string[] TableNames =
    [
        "interview_subjects",
        "interview_sources",
        "interview_questions",
        "interview_question_sources"
    ];
}
