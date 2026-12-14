namespace ILearn.Infrastructure.Curriculum;

/// <summary>Normalized SQL schema DDL for curriculum courses, chapters, labs, and interviews.</summary>
static class AcademySchema
{
    public const string CoreTablesSql = """
        DROP TABLE IF EXISTS curriculum_course_placements;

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
            session_type text NOT NULL DEFAULT 'Lesson'
                CONSTRAINT chk_curriculum_sessions_type CHECK (session_type IN ('ChapterBriefing', 'Lesson', 'PracticalLab', 'Interview')),
            estimated_minutes integer NOT NULL DEFAULT 15
                CONSTRAINT chk_curriculum_sessions_minutes CHECK (estimated_minutes BETWEEN 1 AND 120),
            is_deprecated boolean NOT NULL DEFAULT false,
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

        ALTER TABLE curriculum_sessions
            ADD COLUMN IF NOT EXISTS session_type text NOT NULL DEFAULT 'Lesson',
            ADD COLUMN IF NOT EXISTS estimated_minutes integer NOT NULL DEFAULT 15,
            ADD COLUMN IF NOT EXISTS is_deprecated boolean NOT NULL DEFAULT false;

        DO $$
        DECLARE dup record;
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_sessions'::regclass
                   AND conname = 'chk_curriculum_sessions_type'
            ) THEN
                ALTER TABLE curriculum_sessions ADD CONSTRAINT chk_curriculum_sessions_type
                    CHECK (session_type IN ('ChapterBriefing', 'Lesson', 'PracticalLab', 'Interview'));
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_sessions'::regclass
                   AND conname = 'chk_curriculum_sessions_minutes'
            ) THEN
                ALTER TABLE curriculum_sessions ADD CONSTRAINT chk_curriculum_sessions_minutes
                    CHECK (estimated_minutes BETWEEN 1 AND 120);
            END IF;
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'curriculum_sessions'::regclass
                   AND contype = 'c'
                   AND (conname LIKE 'curriculum_sessions_session_type_check%' OR
                        conname LIKE 'curriculum_sessions_estimated_minutes_check%')
            LOOP
                EXECUTE format('ALTER TABLE curriculum_sessions DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
        END
        $$;

        CREATE TABLE IF NOT EXISTS curriculum_practical_labs (
            id text PRIMARY KEY CHECK (id ~ '^[A-Z0-9][A-Z0-9_-]*$'),
            chapter_id text NOT NULL REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            sort_order integer NOT NULL CHECK (sort_order >= 0),
            title text NOT NULL CHECK (btrim(title) <> ''),
            lab_tier text NOT NULL CHECK (lab_tier IN ('MicroLab', 'CrisisLab')),
            lab_archetype text NOT NULL CHECK (lab_archetype IN (
                'TechniqueVsWithout', 'BugAndFix', 'PerformanceBenchmark', 'ComparisonXY'
            )),
            estimated_minutes integer NOT NULL CHECK (estimated_minutes BETWEEN 5 AND 90),
            isolated_module_path text NOT NULL,
            required_packages_and_setup text NOT NULL,
            initial_experiment_code text NULL,
            predict_prompt text NOT NULL,
            how_to_run_and_observe text NOT NULL,
            expected_initial_output text NOT NULL,
            fix_or_next_mission_and_acceptance_criteria text NOT NULL,
            interview_trap_hands_on_test text NULL,
            anti_pattern_and_when_not_to_use text NULL,
            failure_mode_and_edge_case text NULL,
            tradeoff_and_testability_check text NULL,
            reference_solution_spoiler text NOT NULL,
            readme_log_template text NOT NULL,
            UNIQUE (chapter_id, sort_order) DEFERRABLE,
            CONSTRAINT uq_curriculum_practical_labs_id_chapter UNIQUE (id, chapter_id)
        );

        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_practical_labs'::regclass
                   AND conname = 'uq_curriculum_practical_labs_id_chapter'
            ) THEN
                ALTER TABLE curriculum_practical_labs
                    ADD CONSTRAINT uq_curriculum_practical_labs_id_chapter UNIQUE (id, chapter_id);
            END IF;
        END
        $$;

        CREATE TABLE IF NOT EXISTS curriculum_practical_lab_lessons (
            lab_id text NOT NULL,
            chapter_id text NOT NULL,
            lesson_resume_index integer NOT NULL,
            PRIMARY KEY (lab_id, lesson_resume_index),
            FOREIGN KEY (chapter_id, lesson_resume_index)
                REFERENCES curriculum_sessions(chapter_id, resume_index) ON DELETE CASCADE,
            CONSTRAINT fk_practical_lab_lessons_lab_chapter FOREIGN KEY (lab_id, chapter_id)
                REFERENCES curriculum_practical_labs(id, chapter_id) ON DELETE CASCADE
        );

        DO $$
        DECLARE dup record;
        BEGIN
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'curriculum_practical_lab_lessons'::regclass
                   AND contype = 'f'
                   AND conname LIKE 'curriculum_practical_lab_lessons_lab_id_fkey%'
            LOOP
                EXECUTE format('ALTER TABLE curriculum_practical_lab_lessons DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_practical_lab_lessons'::regclass
                   AND conname = 'fk_practical_lab_lessons_lab_chapter'
            ) THEN
                ALTER TABLE curriculum_practical_lab_lessons
                    ADD CONSTRAINT fk_practical_lab_lessons_lab_chapter FOREIGN KEY (lab_id, chapter_id)
                    REFERENCES curriculum_practical_labs(id, chapter_id) ON DELETE CASCADE;
            END IF;
        END
        $$;
        """;

    public const string JobReadyTablesSql = """
        CREATE TABLE IF NOT EXISTS curriculum_chapter_job_ready (
            chapter_id text PRIMARY KEY REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
            is_foundation_primer boolean NOT NULL DEFAULT false,
            problem_solved text NOT NULL,
            when_not_to_use text NOT NULL,
            essential_prereqs_note text NOT NULL DEFAULT '',
            review_deep_summary text NOT NULL,
            red_flags text[] NOT NULL DEFAULT '{}',
            interview_scenario_title text NOT NULL DEFAULT '',
            interview_main_question text NOT NULL DEFAULT '',
            interview_code text NOT NULL DEFAULT '',
            interview_model_answer text NOT NULL DEFAULT '',
            interview_follow_ups text[] NOT NULL DEFAULT '{}',
            core_question text NOT NULL DEFAULT '',
            big_picture text NOT NULL DEFAULT '',
            briefing_estimated_minutes integer NOT NULL DEFAULT 7
                CONSTRAINT chk_job_ready_briefing_minutes CHECK (briefing_estimated_minutes BETWEEN 3 AND 20),
            interview_estimated_minutes integer NOT NULL DEFAULT 20
                CONSTRAINT chk_job_ready_interview_minutes CHECK (interview_estimated_minutes BETWEEN 10 AND 45),
            uses_modular_flow boolean NOT NULL DEFAULT false
        );

        ALTER TABLE curriculum_chapter_job_ready
            DROP COLUMN IF EXISTS project_checklist,
            ADD COLUMN IF NOT EXISTS core_question text NOT NULL DEFAULT '',
            ADD COLUMN IF NOT EXISTS big_picture text NOT NULL DEFAULT '',
            ADD COLUMN IF NOT EXISTS briefing_estimated_minutes integer NOT NULL DEFAULT 7,
            ADD COLUMN IF NOT EXISTS interview_estimated_minutes integer NOT NULL DEFAULT 20,
            ADD COLUMN IF NOT EXISTS uses_modular_flow boolean NOT NULL DEFAULT false;

        DO $$
        DECLARE dup record;
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_job_ready'::regclass
                   AND conname = 'chk_job_ready_briefing_minutes'
            ) THEN
                ALTER TABLE curriculum_chapter_job_ready ADD CONSTRAINT chk_job_ready_briefing_minutes
                    CHECK (briefing_estimated_minutes BETWEEN 3 AND 20);
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_job_ready'::regclass
                   AND conname = 'chk_job_ready_interview_minutes'
            ) THEN
                ALTER TABLE curriculum_chapter_job_ready ADD CONSTRAINT chk_job_ready_interview_minutes
                    CHECK (interview_estimated_minutes BETWEEN 10 AND 45);
            END IF;
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_job_ready'::regclass
                   AND contype = 'c'
                   AND (conname LIKE 'curriculum_chapter_job_ready_briefing_estimated_minutes_check%' OR
                        conname LIKE 'curriculum_chapter_job_ready_interview_estimated_minutes_chec%')
            LOOP
                EXECUTE format('ALTER TABLE curriculum_chapter_job_ready DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
        END
        $$;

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
            linked_lesson_resume_index integer NULL,
            linked_lab_id text NULL,
            PRIMARY KEY (chapter_id, scenario_order, sort_order),
            CONSTRAINT fk_rubric_linked_lesson FOREIGN KEY (chapter_id, linked_lesson_resume_index)
                REFERENCES curriculum_sessions(chapter_id, resume_index) ON DELETE SET NULL (linked_lesson_resume_index),
            CONSTRAINT fk_rubric_linked_lab FOREIGN KEY (linked_lab_id, chapter_id)
                REFERENCES curriculum_practical_labs(id, chapter_id) ON DELETE SET NULL (linked_lab_id)
        );

        ALTER TABLE curriculum_chapter_interview_rubric
            ADD COLUMN IF NOT EXISTS linked_lesson_resume_index integer NULL,
            ADD COLUMN IF NOT EXISTS linked_lab_id text NULL;

        DO $$
        DECLARE dup record;
        BEGIN
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_interview_rubric'::regclass
                   AND contype = 'f'
                   AND conname LIKE 'curriculum_chapter_interview_rubric_linked_lab_id_fkey%'
            LOOP
                EXECUTE format('ALTER TABLE curriculum_chapter_interview_rubric DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_interview_rubric'::regclass
                   AND conname = 'fk_rubric_linked_lesson'
            ) THEN
                ALTER TABLE curriculum_chapter_interview_rubric ADD CONSTRAINT fk_rubric_linked_lesson
                    FOREIGN KEY (chapter_id, linked_lesson_resume_index)
                    REFERENCES curriculum_sessions(chapter_id, resume_index) ON DELETE SET NULL (linked_lesson_resume_index);
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'curriculum_chapter_interview_rubric'::regclass
                   AND conname = 'fk_rubric_linked_lab'
            ) THEN
                ALTER TABLE curriculum_chapter_interview_rubric ADD CONSTRAINT fk_rubric_linked_lab
                    FOREIGN KEY (linked_lab_id, chapter_id)
                    REFERENCES curriculum_practical_labs(id, chapter_id) ON DELETE SET NULL (linked_lab_id);
            END IF;
        END
        $$;
        """;

    public static readonly string[] TableNames =
    [
        "curriculum_courses",
        "curriculum_phases",
        "curriculum_chapters",
        "curriculum_chapter_prerequisites",
        "curriculum_sessions",
        "curriculum_practical_labs",
        "curriculum_practical_lab_lessons",
        "curriculum_chapter_job_ready",
        "curriculum_chapter_interview_scenarios",
        "curriculum_chapter_interview_rubric"
    ];
}
