namespace ILearn.Infrastructure.Server.AiTutor;

/// <summary>SQL DDL definitions and idempotent migrations for AI tutor threads, turns, and provider settings.</summary>
internal static class AiTutorSchema
{
    public const string DefinitionSql = """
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

        CREATE TABLE IF NOT EXISTS player_ai_settings (
            profile_id uuid PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
            provider text NOT NULL DEFAULT 'openrouter',
            endpoint text NOT NULL DEFAULT '',
            model text NOT NULL DEFAULT '',
            reasoning text NOT NULL DEFAULT 'off',
            api_key_protected text NOT NULL DEFAULT '',
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        """;
}
