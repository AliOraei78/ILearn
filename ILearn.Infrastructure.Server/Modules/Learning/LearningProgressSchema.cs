namespace ILearn.Infrastructure.Server.Learning;

/// <summary>SQL DDL definitions and idempotent migrations for progress, practical lab, and assessment attempt tables.</summary>
internal static class LearningProgressSchema
{
    public const string DefinitionSql = """
        CREATE TABLE IF NOT EXISTS progress (
            profile_id uuid PRIMARY KEY REFERENCES profiles(id),
            data jsonb NOT NULL,
            revision bigint NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS user_lab_progress (
            profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            chapter_id text NOT NULL,
            lab_id text NOT NULL,
            status text NOT NULL DEFAULT 'NotStarted'
                CHECK (status IN ('NotStarted', 'InProgress', 'Completed', 'Skipped')),
            current_step integer NOT NULL DEFAULT 0 CHECK (current_step BETWEEN 0 AND 6),
            predict_answer text NOT NULL DEFAULT '',
            completed_checkpoints text[] NOT NULL DEFAULT '{}',
            spent_seconds integer NOT NULL DEFAULT 0 CHECK (spent_seconds >= 0),
            remaining_estimated_minutes integer NOT NULL DEFAULT 0 CHECK (remaining_estimated_minutes >= 0),
            readme_log_draft text NOT NULL DEFAULT '',
            started_at timestamptz NULL,
            completed_at timestamptz NULL,
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            completed_once boolean NOT NULL DEFAULT false,
            PRIMARY KEY (profile_id, lab_id)
        );
        ALTER TABLE user_lab_progress
            ADD COLUMN IF NOT EXISTS completed_once boolean NOT NULL DEFAULT false;
        CREATE INDEX IF NOT EXISTS idx_user_lab_progress_profile_chapter
            ON user_lab_progress (profile_id, chapter_id);

        CREATE TABLE IF NOT EXISTS user_assessment_attempts (
            id uuid NOT NULL,
            profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            chapter_id text NOT NULL,
            scenario_order integer NOT NULL CHECK (scenario_order >= 0),
            attempt_mode text NOT NULL
                CONSTRAINT chk_user_assessment_attempts_mode
                    CHECK (attempt_mode IN ('Official', 'Review', 'TestOut', 'BlindMock', 'Practice')),
            evaluation_mode text NOT NULL CHECK (evaluation_mode IN ('offline-rubric', 'ai')),
            main_answer text NOT NULL DEFAULT '',
            follow_up_answers text[] NOT NULL DEFAULT '{}',
            checked_rubric_indices integer[] NOT NULL DEFAULT '{}',
            triggered_red_flag_indices integer[] NOT NULL DEFAULT '{}',
            score integer NOT NULL CHECK (score BETWEEN 0 AND 100),
            pass_threshold integer NOT NULL CHECK (pass_threshold BETWEEN 50 AND 100),
            passed boolean NOT NULL,
            missed_criteria text[] NOT NULL DEFAULT '{}',
            routed_lesson_resume_indices integer[] NOT NULL DEFAULT '{}',
            routed_lab_ids text[] NOT NULL DEFAULT '{}',
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            study_date date NULL,
            PRIMARY KEY (profile_id, id)
        );
        ALTER TABLE user_assessment_attempts
            ADD COLUMN IF NOT EXISTS study_date date NULL;
        ALTER TABLE user_assessment_attempts
            ALTER COLUMN main_answer SET DEFAULT '';
        DO $$
        DECLARE dup record;
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.key_column_usage
                 WHERE table_schema = 'public'
                   AND table_name = 'user_assessment_attempts'
                   AND constraint_name = 'user_assessment_attempts_pkey'
                 GROUP BY constraint_name
                 HAVING COUNT(*) = 1 AND MAX(column_name) = 'id'
            ) THEN
                ALTER TABLE user_assessment_attempts DROP CONSTRAINT user_assessment_attempts_pkey;
                ALTER TABLE user_assessment_attempts ADD PRIMARY KEY (profile_id, id);
            END IF;
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'user_assessment_attempts'::regclass
                   AND contype = 'c'
                   AND conname LIKE 'user_assessment_attempts_attempt_mode_check%'
            LOOP
                EXECUTE format('ALTER TABLE user_assessment_attempts DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
            IF EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'user_assessment_attempts'::regclass
                   AND conname = 'chk_user_assessment_attempts_mode'
                   AND pg_get_constraintdef(oid) NOT LIKE '%Practice%'
            ) THEN
                ALTER TABLE user_assessment_attempts DROP CONSTRAINT chk_user_assessment_attempts_mode;
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'user_assessment_attempts'::regclass
                   AND conname = 'chk_user_assessment_attempts_mode'
            ) THEN
                ALTER TABLE user_assessment_attempts ADD CONSTRAINT chk_user_assessment_attempts_mode
                    CHECK (attempt_mode IN ('Official', 'Review', 'TestOut', 'BlindMock', 'Practice'));
            END IF;
        END
        $$;
        CREATE INDEX IF NOT EXISTS idx_user_assessment_attempts_profile_chapter
            ON user_assessment_attempts (profile_id, chapter_id, created_at DESC);
        """;
}
