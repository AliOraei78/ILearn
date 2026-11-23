using System.Globalization;
using System.Text.Json;
using Npgsql;

namespace ILearn.Infrastructure.Curriculum;

static class CurriculumMigration
{
    public static async Task<bool> MigrateIfLegacyAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        CancellationToken ct)
    {
        if (!await HasLegacySchemaAsync(connection, transaction, ct))
            return false;

        await EnsureNoArchivedChaptersAsync(connection, transaction, ct);
        await EnsureTargetTablesAsync(connection, transaction, ct);
        await MigrateCodeTemplatesAsync(connection, transaction, ct);
        await MigrateActivitiesAsync(connection, transaction, ct);
        await MigrateCodeRoomSamplesAsync(connection, transaction, ct);
        await MigrateInterviewsAsync(connection, transaction, ct);
        await DropLegacyObjectsAsync(connection, transaction, ct);
        return true;
    }

    static async Task<bool> HasLegacySchemaAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        const string sql = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'public' AND table_name = 'curriculum_activities' AND column_name = 'data'
            ) OR to_regclass('public.curriculum_interviews') IS NOT NULL
              OR to_regclass('public.curriculum_code_samples') IS NOT NULL
              OR to_regclass('public.curriculum_code_templates') IS NOT NULL;
            """;
        await using var cmd = new NpgsqlCommand(sql, connection, transaction);
        return (bool)(await cmd.ExecuteScalarAsync(ct))!;
    }

    static async Task EnsureNoArchivedChaptersAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        const string sql = """
            SELECT CASE WHEN EXISTS (
                SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'public' AND table_name = 'curriculum_chapters' AND column_name = 'archived'
            ) THEN EXISTS (SELECT 1 FROM curriculum_chapters WHERE archived)
              ELSE false END;
            """;
        await using var cmd = new NpgsqlCommand(sql, connection, transaction);
        if ((bool)(await cmd.ExecuteScalarAsync(ct))!)
            throw new InvalidOperationException("Cannot migrate database with archived legacy chapters. Publish the current study edition first.");
    }

    static async Task EnsureTargetTablesAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        var ddl = string.Join("\n",
            CodeRoomSchema.DefinitionTablesSql,
            """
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
            """,
            CodeRoomSchema.ExerciseTablesSql,
            InterviewSchema.TablesSql);
        await using var cmd = new NpgsqlCommand(ddl, connection, transaction);
        await cmd.ExecuteNonQueryAsync(ct);
    }

    static async Task MigrateCodeTemplatesAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        const string sql = """
            DO $$
            BEGIN
                IF to_regclass('public.curriculum_code_templates') IS NOT NULL THEN
                    INSERT INTO code_room_templates (id, sort_order, title, description, accepts_code)
                    SELECT id, sort_order, title, description, accepts_code
                      FROM curriculum_code_templates
                    ON CONFLICT (id) DO NOTHING;
                END IF;
            END $$;
            """;
        await using var cmd = new NpgsqlCommand(sql, connection, transaction);
        await cmd.ExecuteNonQueryAsync(ct);
    }

    static async Task MigrateActivitiesAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        const string hasDataSql = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'public' AND table_name = 'curriculum_activities' AND column_name = 'data'
            );
            """;
        await using var checkCmd = new NpgsqlCommand(hasDataSql, connection, transaction);
        if (!(bool)(await checkCmd.ExecuteScalarAsync(ct))!) return;

        var rows = new List<(string ChapterId, string ActivityId, Activity Data)>();
        await using (var readCmd = new NpgsqlCommand("SELECT chapter_id, id, data::text FROM curriculum_activities ORDER BY chapter_id, sort_order", connection, transaction))
        await using (var reader = await readCmd.ExecuteReaderAsync(ct))
        {
            while (await reader.ReadAsync(ct))
            {
                var activity = JsonSerializer.Deserialize<Activity>(reader.GetString(2), CurriculumSnapshot.Serialization)
                    ?? throw new InvalidDataException("Invalid activity JSON during migration.");
                rows.Add((reader.GetString(0), reader.GetString(1), activity));
            }
        }

        const string alterSql = """
            ALTER TABLE curriculum_activities
                ADD COLUMN IF NOT EXISTS content_version integer NOT NULL DEFAULT 0 CHECK (content_version >= 0),
                ADD COLUMN IF NOT EXISTS code text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS answer_format text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS options text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS option_hints text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS rows text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS answers text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS accepted_answers text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS rubric_criteria text[] NOT NULL DEFAULT '{}',
                ADD COLUMN IF NOT EXISTS code_room_template text REFERENCES code_room_templates(id),
                ADD COLUMN IF NOT EXISTS placeholder text,
                ADD COLUMN IF NOT EXISTS explanation text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS hint text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS solution text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS solution_code text NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS multiple boolean NOT NULL DEFAULT false;
            """;
        await using (var alterCmd = new NpgsqlCommand(alterSql, connection, transaction))
            await alterCmd.ExecuteNonQueryAsync(ct);

        await using var batch = new NpgsqlBatch(connection, transaction);
        foreach (var (chapterId, activityId, a) in rows)
        {
            var update = new NpgsqlBatchCommand("""
                UPDATE curriculum_activities
                   SET content_version = $1, code = $2, answer_format = $3,
                       options = $4, option_hints = $5, rows = $6, answers = $7,
                       accepted_answers = $8, rubric_criteria = $9, code_room_template = $10,
                       placeholder = $11, explanation = $12, hint = $13, solution = $14,
                       solution_code = $15, multiple = $16
                 WHERE chapter_id = $17 AND id = $18
                """);
            update.Parameters.AddWithValue(a.ContentVersion);
            update.Parameters.AddWithValue(a.Code);
            update.Parameters.AddWithValue(a.AnswerFormat);
            update.Parameters.AddWithValue(a.Options);
            update.Parameters.AddWithValue(a.OptionHints);
            update.Parameters.AddWithValue(a.Rows);
            update.Parameters.AddWithValue(a.Answers);
            update.Parameters.AddWithValue(a.AcceptedAnswers);
            update.Parameters.AddWithValue(a.RubricCriteria);
            update.Parameters.AddWithValue((object?)a.CodeRoomTemplate ?? DBNull.Value);
            update.Parameters.AddWithValue((object?)a.Placeholder ?? DBNull.Value);
            update.Parameters.AddWithValue(a.Explanation);
            update.Parameters.AddWithValue(a.Hint);
            update.Parameters.AddWithValue(a.Solution);
            update.Parameters.AddWithValue(a.SolutionCode);
            update.Parameters.AddWithValue(a.Multiple);
            update.Parameters.AddWithValue(chapterId);
            update.Parameters.AddWithValue(activityId);
            batch.BatchCommands.Add(update);

            var fileOrder = 0;
            foreach (var (path, content) in a.ReferenceFiles)
            {
                var insertFile = new NpgsqlBatchCommand("""
                    INSERT INTO curriculum_activity_files (chapter_id, activity_id, file_path, sort_order, content)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (chapter_id, activity_id, file_path) DO NOTHING
                    """);
                insertFile.Parameters.AddWithValue(chapterId);
                insertFile.Parameters.AddWithValue(activityId);
                insertFile.Parameters.AddWithValue(path);
                insertFile.Parameters.AddWithValue(fileOrder++);
                insertFile.Parameters.AddWithValue(content);
                batch.BatchCommands.Add(insertFile);
            }
        }
        if (batch.BatchCommands.Count > 0)
            await batch.ExecuteNonQueryAsync(ct);

        const string finalizeSql = """
            ALTER TABLE curriculum_activities DROP COLUMN data;
            ALTER TABLE curriculum_activities
                ADD CONSTRAINT curriculum_activities_kind_check
                CHECK (kind IN ('choice','bug-line','fill-blank','order','match','repair','explain','workshop'));
            """;
        await using var finalizeCmd = new NpgsqlCommand(finalizeSql, connection, transaction);
        await finalizeCmd.ExecuteNonQueryAsync(ct);
    }

    static async Task MigrateCodeRoomSamplesAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        await using var existsCmd = new NpgsqlCommand("SELECT to_regclass('public.curriculum_code_samples') IS NOT NULL", connection, transaction);
        if (!(bool)(await existsCmd.ExecuteScalarAsync(ct))!) return;

        var courses = new List<(string Id, string Title)>();
        await using (var cmd = new NpgsqlCommand("SELECT id, title FROM curriculum_courses ORDER BY sort_order", connection, transaction))
        await using (var reader = await cmd.ExecuteReaderAsync(ct))
            while (await reader.ReadAsync(ct)) courses.Add((reader.GetString(0), reader.GetString(1)));

        var chapterIds = new HashSet<string>(StringComparer.Ordinal);
        await using (var cmd = new NpgsqlCommand("SELECT id FROM curriculum_chapters", connection, transaction))
        await using (var reader = await cmd.ExecuteReaderAsync(ct))
            while (await reader.ReadAsync(ct)) chapterIds.Add(reader.GetString(0));

        var samples = new List<(string Key, int Order, CodeExercise Exercise)>();
        await using (var cmd = new NpgsqlCommand("SELECT exercise_key, sort_order, data::text FROM curriculum_code_samples ORDER BY sort_order", connection, transaction))
        await using (var reader = await cmd.ExecuteReaderAsync(ct))
        {
            while (await reader.ReadAsync(ct))
            {
                var ex = JsonSerializer.Deserialize<CodeExercise>(reader.GetString(2), CurriculumSnapshot.Serialization)
                    ?? throw new InvalidDataException("Invalid code sample JSON during migration.");
                samples.Add((reader.GetString(0), reader.GetInt32(1), ex));
            }
        }

        await using var batch = new NpgsqlBatch(connection, transaction);
        var subjectOrder = 0;
        var seenSubjects = new HashSet<string>(StringComparer.Ordinal);
        foreach (var (id, title) in courses)
        {
            seenSubjects.Add(id);
            AddCodeSubject(batch, id, id, subjectOrder++, title);
        }
        foreach (var (_, _, ex) in samples)
        {
            if (seenSubjects.Add(ex.Subject))
                AddCodeSubject(batch, ex.Subject, null, subjectOrder++, ex.Technology);
        }

        foreach (var (key, order, ex) in samples)
        {
            var a = ex.Activity;
            var cmd = new NpgsqlBatchCommand("""
                INSERT INTO code_room_exercises (
                    exercise_key, subject_id, chapter_id, topic_code, topic_title, template_id, activity_id, sort_order,
                    content_version, kind, title, prompt, code, answer_format, preparation, hint, explanation,
                    solution, solution_code, accepted_answers, rubric_criteria, placeholder)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21,$22)
                ON CONFLICT (exercise_key) DO NOTHING
                """);
            cmd.Parameters.AddWithValue(key);
            cmd.Parameters.AddWithValue(ex.Subject);
            cmd.Parameters.AddWithValue(chapterIds.Contains(ex.LessonId) ? ex.LessonId : DBNull.Value);
            cmd.Parameters.AddWithValue(ex.LessonId);
            cmd.Parameters.AddWithValue(ex.LessonTitle);
            cmd.Parameters.AddWithValue(ex.Template);
            cmd.Parameters.AddWithValue(a.Id);
            cmd.Parameters.AddWithValue(order);
            cmd.Parameters.AddWithValue(a.ContentVersion);
            cmd.Parameters.AddWithValue(a.Kind);
            cmd.Parameters.AddWithValue(a.Title);
            cmd.Parameters.AddWithValue(a.Prompt);
            cmd.Parameters.AddWithValue(a.Code);
            cmd.Parameters.AddWithValue(a.AnswerFormat);
            cmd.Parameters.AddWithValue((object?)ex.Preparation ?? DBNull.Value);
            cmd.Parameters.AddWithValue(a.Hint);
            cmd.Parameters.AddWithValue(a.Explanation);
            cmd.Parameters.AddWithValue(a.Solution);
            cmd.Parameters.AddWithValue(a.SolutionCode);
            cmd.Parameters.AddWithValue(a.AcceptedAnswers);
            cmd.Parameters.AddWithValue(a.RubricCriteria);
            cmd.Parameters.AddWithValue((object?)a.Placeholder ?? DBNull.Value);
            batch.BatchCommands.Add(cmd);

            var fileOrder = 0;
            foreach (var (path, content) in a.ReferenceFiles)
            {
                var fCmd = new NpgsqlBatchCommand("""
                    INSERT INTO code_room_exercise_files (exercise_key, file_path, sort_order, content)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (exercise_key, file_path) DO NOTHING
                    """);
                fCmd.Parameters.AddWithValue(key);
                fCmd.Parameters.AddWithValue(path);
                fCmd.Parameters.AddWithValue(fileOrder++);
                fCmd.Parameters.AddWithValue(content);
                batch.BatchCommands.Add(fCmd);
            }
        }

        if (batch.BatchCommands.Count > 0)
            await batch.ExecuteNonQueryAsync(ct);
    }

    static void AddCodeSubject(NpgsqlBatch batch, string id, string? courseId, int order, string title)
    {
        var cmd = new NpgsqlBatchCommand("""
            INSERT INTO code_room_subjects (id, course_id, sort_order, title)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (id) DO NOTHING
            """);
        cmd.Parameters.AddWithValue(id);
        cmd.Parameters.AddWithValue((object?)courseId ?? DBNull.Value);
        cmd.Parameters.AddWithValue(order);
        cmd.Parameters.AddWithValue(title);
        batch.BatchCommands.Add(cmd);
    }

    static async Task MigrateInterviewsAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        await using var existsCmd = new NpgsqlCommand("SELECT to_regclass('public.curriculum_interviews') IS NOT NULL", connection, transaction);
        if (!(bool)(await existsCmd.ExecuteScalarAsync(ct))!) return;

        var subjects = new List<(string Id, int Order, InterviewSubject Subject)>();
        await using (var cmd = new NpgsqlCommand("SELECT id, sort_order, data::text FROM curriculum_interviews ORDER BY sort_order", connection, transaction))
        await using (var reader = await cmd.ExecuteReaderAsync(ct))
        {
            while (await reader.ReadAsync(ct))
            {
                var subject = JsonSerializer.Deserialize<InterviewSubject>(reader.GetString(2), CurriculumSnapshot.Serialization)
                    ?? throw new InvalidDataException("Invalid interview JSON during migration.");
                subjects.Add((reader.GetString(0), reader.GetInt32(1), subject));
            }
        }

        await using var batch = new NpgsqlBatch(connection, transaction);
        foreach (var (id, order, subject) in subjects)
        {
            var sCmd = new NpgsqlBatchCommand("""
                INSERT INTO interview_subjects (id, course_id, sort_order, title, selection_note, reviewed_on)
                VALUES ($1, $1, $2, $3, $4, $5)
                ON CONFLICT (id) DO NOTHING
                """);
            sCmd.Parameters.AddWithValue(id);
            sCmd.Parameters.AddWithValue(order);
            sCmd.Parameters.AddWithValue(subject.Title);
            sCmd.Parameters.AddWithValue(subject.SelectionNote);
            sCmd.Parameters.AddWithValue(DateOnly.ParseExact(subject.ReviewedOn, "yyyy-MM-dd", CultureInfo.InvariantCulture));
            batch.BatchCommands.Add(sCmd);

            for (var sIdx = 0; sIdx < subject.Sources.Count; sIdx++)
            {
                var src = subject.Sources[sIdx];
                var srcCmd = new NpgsqlBatchCommand("""
                    INSERT INTO interview_sources (subject_id, id, sort_order, title, url, role)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    ON CONFLICT (subject_id, id) DO NOTHING
                    """);
                srcCmd.Parameters.AddWithValue(id);
                srcCmd.Parameters.AddWithValue(src.Id);
                srcCmd.Parameters.AddWithValue(sIdx);
                srcCmd.Parameters.AddWithValue(src.Title);
                srcCmd.Parameters.AddWithValue(src.Url);
                srcCmd.Parameters.AddWithValue(src.Role);
                batch.BatchCommands.Add(srcCmd);
            }

            for (var qIdx = 0; qIdx < subject.Questions.Count; qIdx++)
            {
                var q = subject.Questions[qIdx];
                var a = q.Activity;
                var qCmd = new NpgsqlBatchCommand("""
                    INSERT INTO interview_questions (
                        subject_id, id, sort_order, content_version, category, level, title, prompt, code,
                        answer_format, hint, explanation, solution, solution_code, accepted_answers,
                        rubric_criteria, placeholder, preparation_chapter_id, preparation_resume_index)
                    VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19)
                    ON CONFLICT (subject_id, id) DO NOTHING
                    """);
                qCmd.Parameters.AddWithValue(id);
                qCmd.Parameters.AddWithValue(a.Id);
                qCmd.Parameters.AddWithValue(qIdx);
                qCmd.Parameters.AddWithValue(a.ContentVersion);
                qCmd.Parameters.AddWithValue(q.Category);
                qCmd.Parameters.AddWithValue(q.Level);
                qCmd.Parameters.AddWithValue(a.Title);
                qCmd.Parameters.AddWithValue(a.Prompt);
                qCmd.Parameters.AddWithValue(a.Code);
                qCmd.Parameters.AddWithValue(string.IsNullOrEmpty(a.AnswerFormat) ? "text" : a.AnswerFormat);
                qCmd.Parameters.AddWithValue(a.Hint);
                qCmd.Parameters.AddWithValue(a.Explanation);
                qCmd.Parameters.AddWithValue(a.Solution);
                qCmd.Parameters.AddWithValue(a.SolutionCode);
                qCmd.Parameters.AddWithValue(a.AcceptedAnswers);
                qCmd.Parameters.AddWithValue(a.RubricCriteria);
                qCmd.Parameters.AddWithValue((object?)a.Placeholder ?? DBNull.Value);
                qCmd.Parameters.AddWithValue((object?)q.Preparation?.ChapterId ?? DBNull.Value);
                qCmd.Parameters.AddWithValue((object?)q.Preparation?.ResumeIndex ?? DBNull.Value);
                batch.BatchCommands.Add(qCmd);

                for (var qsIdx = 0; qsIdx < q.SourceIds.Length; qsIdx++)
                {
                    var qsCmd = new NpgsqlBatchCommand("""
                        INSERT INTO interview_question_sources (subject_id, question_id, source_id, sort_order)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (subject_id, question_id, source_id) DO NOTHING
                        """);
                    qsCmd.Parameters.AddWithValue(id);
                    qsCmd.Parameters.AddWithValue(a.Id);
                    qsCmd.Parameters.AddWithValue(q.SourceIds[qsIdx]);
                    qsCmd.Parameters.AddWithValue(qsIdx);
                    batch.BatchCommands.Add(qsCmd);
                }
            }
        }

        if (batch.BatchCommands.Count > 0)
            await batch.ExecuteNonQueryAsync(ct);
    }

    static async Task DropLegacyObjectsAsync(NpgsqlConnection connection, NpgsqlTransaction transaction, CancellationToken ct)
    {
        const string sql = """
            DROP TABLE IF EXISTS
                curriculum_interviews,
                curriculum_code_samples,
                curriculum_code_templates,
                curriculum_foundations,
                curriculum_catalog;
            ALTER TABLE curriculum_chapters DROP COLUMN IF EXISTS archived;
            ALTER TABLE curriculum_revision ADD COLUMN IF NOT EXISTS schema_version integer NOT NULL DEFAULT 2;
            ALTER TABLE curriculum_revision DROP COLUMN IF EXISTS study_routine;
            UPDATE curriculum_revision SET revision = revision + 1, schema_version = 2 WHERE singleton;
            """;
        await using var cmd = new NpgsqlCommand(sql, connection, transaction);
        await cmd.ExecuteNonQueryAsync(ct);
    }
}
