using Npgsql;

namespace ILearn.Infrastructure.Accounts;

public sealed class SchemaInitializer(NpgsqlDataSource source)
{
    readonly SemaphoreSlim initialization = new(1, 1);
    bool initialized;

    public async Task Initialize()
    {
        await initialization.WaitAsync();
        try
        {
            if (initialized) return;
            await using var schemaConnection = await source.OpenConnectionAsync();
            await using var schemaTransaction = await schemaConnection.BeginTransactionAsync();
            await using (var schemaLock = new NpgsqlCommand("SELECT pg_advisory_xact_lock(hashtextextended('ILearn.Schema',0))", schemaConnection, schemaTransaction))
                await schemaLock.ExecuteNonQueryAsync();

            await using var command = new NpgsqlCommand(DefinitionSql, schemaConnection, schemaTransaction);
            await command.ExecuteNonQueryAsync();
            await schemaTransaction.CommitAsync();
            initialized = true;
        }
        finally
        {
            initialization.Release();
        }
    }

    const string DefinitionSql = """
        CREATE TABLE IF NOT EXISTS profiles (
            id uuid PRIMARY KEY,
            name text NOT NULL,
            normalized_name text UNIQUE NOT NULL,
            password_hash text NOT NULL,
            avatar text NOT NULL
        );
        CREATE TABLE IF NOT EXISTS progress (
            profile_id uuid PRIMARY KEY REFERENCES profiles(id),
            data jsonb NOT NULL,
            revision bigint NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS tutor_chat_turns (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            topic text NOT NULL,
            question text NOT NULL,
            answer text NOT NULL
        );
        CREATE INDEX IF NOT EXISTS tutor_chat_turns_profile_id ON tutor_chat_turns(profile_id, id);

        CREATE TABLE IF NOT EXISTS tutor_chat_threads (
            id uuid PRIMARY KEY,
            profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            title text NOT NULL,
            topic text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        CREATE INDEX IF NOT EXISTS tutor_chat_threads_profile_updated
            ON tutor_chat_threads(profile_id, updated_at DESC, id DESC);

        ALTER TABLE tutor_chat_turns
            ADD COLUMN IF NOT EXISTS thread_id uuid;
        DO $$
        DECLARE dup record;
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conrelid = 'tutor_chat_turns'::regclass
                   AND conname = 'fk_tutor_chat_turns_thread'
            ) THEN
                ALTER TABLE tutor_chat_turns ADD CONSTRAINT fk_tutor_chat_turns_thread
                    FOREIGN KEY (thread_id) REFERENCES tutor_chat_threads(id) ON DELETE CASCADE;
            END IF;
            FOR dup IN
                SELECT conname FROM pg_constraint
                 WHERE conrelid = 'tutor_chat_turns'::regclass
                   AND contype = 'f'
                   AND conname LIKE 'tutor_chat_turns_thread_id_fkey%'
            LOOP
                EXECUTE format('ALTER TABLE tutor_chat_turns DROP CONSTRAINT IF EXISTS %I', dup.conname);
            END LOOP;
        END
        $$;
        ALTER TABLE tutor_chat_turns
            ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT clock_timestamp();
        CREATE INDEX IF NOT EXISTS tutor_chat_turns_profile_thread_id
            ON tutor_chat_turns(profile_id, thread_id, id);

        INSERT INTO tutor_chat_threads(id, profile_id, title, topic, created_at, updated_at)
        SELECT md5('legacy-tutor-thread:' || legacy.profile_id::text)::uuid,
               legacy.profile_id,
               'گفت‌وگوی پیشین',
               COALESCE((
                   SELECT t.topic
                     FROM tutor_chat_turns t
                    WHERE t.profile_id = legacy.profile_id AND t.thread_id IS NULL
                    ORDER BY t.id DESC
                    LIMIT 1
               ), 'مربی هوش مصنوعی'),
               legacy.first_at,
               legacy.last_at
          FROM (
              SELECT profile_id, MIN(created_at) AS first_at, MAX(created_at) AS last_at
                FROM tutor_chat_turns
               WHERE thread_id IS NULL
               GROUP BY profile_id
          ) AS legacy
        ON CONFLICT (id) DO NOTHING;

        UPDATE tutor_chat_turns
           SET thread_id = md5('legacy-tutor-thread:' || profile_id::text)::uuid
         WHERE thread_id IS NULL;

        ALTER TABLE profiles ADD COLUMN IF NOT EXISTS email text;
        ALTER TABLE profiles ADD COLUMN IF NOT EXISTS security_stamp text NOT NULL DEFAULT '';
        CREATE UNIQUE INDEX IF NOT EXISTS profiles_email ON profiles(email);

        CREATE TABLE IF NOT EXISTS pending_signups (
            email text PRIMARY KEY,
            name text NOT NULL,
            password_hash text NOT NULL,
            code_hash text NOT NULL,
            expires_at timestamptz NOT NULL,
            next_send_at timestamptz NOT NULL,
            attempts integer NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS email_deliveries (
            email text NOT NULL,
            ip_hash text NOT NULL,
            sent_at timestamptz NOT NULL
        );
        CREATE INDEX IF NOT EXISTS email_deliveries_sent ON email_deliveries(sent_at);
        CREATE INDEX IF NOT EXISTS email_deliveries_email_sent ON email_deliveries(email, sent_at);

        CREATE TABLE IF NOT EXISTS password_resets (
            email text PRIMARY KEY,
            code_hash text NOT NULL,
            original_stamp text NOT NULL,
            expires_at timestamptz NOT NULL,
            next_send_at timestamptz NOT NULL,
            attempts integer NOT NULL DEFAULT 0
        );

        ALTER TABLE profiles ALTER COLUMN password_hash DROP NOT NULL;
        ALTER TABLE profiles ADD COLUMN IF NOT EXISTS email_confirmed boolean NOT NULL DEFAULT false;
        ALTER TABLE profiles DROP CONSTRAINT IF EXISTS profiles_normalized_name_key;
        CREATE UNIQUE INDEX IF NOT EXISTS profiles_legacy_name ON profiles(normalized_name) WHERE email IS NULL;
        UPDATE profiles SET email_confirmed = true WHERE password_hash IS NOT NULL AND email IS NOT NULL AND NOT email_confirmed;

        CREATE TABLE IF NOT EXISTS email_challenges (
            email text PRIMARY KEY,
            code_hash text NOT NULL,
            expires_at timestamptz NOT NULL,
            next_send_at timestamptz NOT NULL,
            attempts integer NOT NULL DEFAULT 0
        );
        ALTER TABLE pending_signups ADD COLUMN IF NOT EXISTS avatar text NOT NULL DEFAULT 'avatar-01';

        CREATE TABLE IF NOT EXISTS player_sessions (
            id uuid PRIMARY KEY,
            profile_id uuid NOT NULL REFERENCES profiles(id),
            created_at timestamptz NOT NULL,
            last_seen_at timestamptz NOT NULL,
            revoked boolean NOT NULL DEFAULT false
        );
        CREATE INDEX IF NOT EXISTS player_sessions_profile ON player_sessions(profile_id);

        CREATE TABLE IF NOT EXISTS password_grants (
            token_hash text PRIMARY KEY,
            profile_id uuid NOT NULL REFERENCES profiles(id),
            expires_at timestamptz NOT NULL,
            used boolean NOT NULL DEFAULT false
        );

        CREATE TABLE IF NOT EXISTS login_failures (
            email_hash text NOT NULL,
            ip_hash text NOT NULL,
            at timestamptz NOT NULL
        );
        CREATE INDEX IF NOT EXISTS login_failures_at ON login_failures(at);

        CREATE TABLE IF NOT EXISTS player_ai_settings (
            profile_id uuid PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
            provider text NOT NULL DEFAULT 'openrouter',
            endpoint text NOT NULL DEFAULT '',
            model text NOT NULL DEFAULT '',
            reasoning text NOT NULL DEFAULT 'off',
            api_key_protected text NOT NULL DEFAULT '',
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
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
