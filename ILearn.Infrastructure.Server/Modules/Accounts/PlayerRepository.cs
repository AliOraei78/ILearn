using System.Data;
using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using Npgsql;

namespace ILearn.Infrastructure.Accounts;

public sealed class PlayerRepository(NpgsqlDataSource source, SchemaInitializer schema) : IPlayerRepository
{
    static readonly JsonSerializerOptions ServerProgressJson = CreateServerProgressOptions();
    readonly SemaphoreSlim gate = new(1, 1);

    static JsonSerializerOptions CreateServerProgressOptions()
    {
        var resolver = new DefaultJsonTypeInfoResolver();
        resolver.Modifiers.Add(typeInfo =>
        {
            if (typeInfo.Type != typeof(StudyProgress)) return;
            for (var i = typeInfo.Properties.Count - 1; i >= 0; i--)
            {
                if (typeInfo.Properties[i].Name is nameof(StudyProgress.LabProgress) or nameof(StudyProgress.AssessmentAttempts))
                    typeInfo.Properties.RemoveAt(i);
            }
        });
        return new JsonSerializerOptions { TypeInfoResolver = resolver };
    }

    public async Task<Player> Profile(Guid owner)
    {
        return await StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("SELECT name, avatar FROM profiles WHERE id = $1");
            command.Parameters.AddWithValue(owner);
            await using var reader = await command.ExecuteReaderAsync();
            if (!await reader.ReadAsync()) throw new UnauthorizedAccessException();
            return new Player(owner, reader.GetString(0), reader.GetString(1));
        });
    }

    public async Task SaveProfile(Player player)
    {
        await StorageErrors.Run(async () =>
        {
            if (!PlayerPolicies.IsValidName(player.Name) || !PlayerPolicies.IsValidAvatar(player.Avatar))
                throw new ArgumentException("نام یا کاراکتر معتبر نیست.");
            var name = player.Name.Trim();
            await using var command = source.CreateCommand(
                "UPDATE profiles SET name = $1, normalized_name = $2, avatar = $3 WHERE id = $4");
            command.Parameters.AddWithValue(name);
            command.Parameters.AddWithValue(name.ToUpperInvariant());
            command.Parameters.AddWithValue(player.Avatar);
            command.Parameters.AddWithValue(player.Id);
            await command.ExecuteNonQueryAsync();
        });
    }

    public async Task Avatar(Guid owner, string avatar)
    {
        await StorageErrors.Run(async () =>
        {
            if (!PlayerPolicies.IsValidAvatar(avatar))
                throw new ArgumentException();
            await using var command = source.CreateCommand("UPDATE profiles SET avatar = $1 WHERE id = $2");
            command.Parameters.AddWithValue(avatar);
            command.Parameters.AddWithValue(owner);
            await command.ExecuteNonQueryAsync();
        });
    }

    public async Task<Progress> Load(Guid owner)
    {
        return await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await using var connection = await source.OpenConnectionAsync();
            await using (var insert = new NpgsqlCommand("INSERT INTO progress(profile_id, data) VALUES($1, '{}') ON CONFLICT DO NOTHING", connection))
            {
                insert.Parameters.AddWithValue(owner);
                await insert.ExecuteNonQueryAsync();
            }

            await using var transaction = await connection.BeginTransactionAsync(IsolationLevel.RepeatableRead);

            Progress result;
            await using (var command = new NpgsqlCommand("SELECT data::text, revision FROM progress WHERE profile_id = $1", connection, transaction))
            {
                command.Parameters.AddWithValue(owner);
                await using var reader = await command.ExecuteReaderAsync();
                await reader.ReadAsync();
                result = JsonSerializer.Deserialize<Progress>(reader.GetString(0)) ?? throw new InvalidDataException();
                result.Revision = reader.GetInt64(1);
            }

            result.Study ??= new();
            result.Study.LabProgress ??= [];
            result.Study.AssessmentAttempts ??= [];

            await using (var labCmd = new NpgsqlCommand(
                """
                SELECT chapter_id, lab_id, status, current_step, predict_answer, completed_checkpoints,
                       spent_seconds, remaining_estimated_minutes, readme_log_draft, started_at, completed_at, updated_at, completed_once
                  FROM user_lab_progress
                 WHERE profile_id = $1
                """, connection, transaction))
            {
                labCmd.Parameters.AddWithValue(owner);
                await using var reader = await labCmd.ExecuteReaderAsync();
                while (await reader.ReadAsync())
                {
                    var lp = new UserLabProgress
                    {
                        ChapterId = reader.GetString(0),
                        LabId = reader.GetString(1),
                        Status = Enum.Parse<LabProgressStatus>(reader.GetString(2), ignoreCase: true),
                        CurrentStep = reader.GetInt32(3),
                        PredictAnswer = reader.GetString(4),
                        CompletedCheckpoints = [.. reader.GetFieldValue<string[]>(5)],
                        SpentSeconds = reader.GetInt32(6),
                        RemainingEstimatedMinutes = reader.GetInt32(7),
                        ReadmeLogDraft = reader.GetString(8),
                        StartedAt = reader.IsDBNull(9) ? null : reader.GetFieldValue<DateTimeOffset>(9),
                        CompletedAt = reader.IsDBNull(10) ? null : reader.GetFieldValue<DateTimeOffset>(10),
                        UpdatedAt = reader.GetFieldValue<DateTimeOffset>(11),
                        CompletedOnce = reader.GetBoolean(12)
                    };
                    result.Study.LabProgress[lp.LabId] = lp;
                }
            }

            var seenAttemptIds = result.Study.AssessmentAttempts.Select(a => a.Id).ToHashSet();
            await using (var attemptCmd = new NpgsqlCommand(
                """
                SELECT id, chapter_id, scenario_order, attempt_mode, evaluation_mode, main_answer,
                       follow_up_answers, checked_rubric_indices, triggered_red_flag_indices,
                       score, pass_threshold, passed, missed_criteria,
                       routed_lesson_resume_indices, routed_lab_ids, created_at, study_date
                  FROM user_assessment_attempts
                 WHERE profile_id = $1
                 ORDER BY created_at ASC, id ASC
                """, connection, transaction))
            {
                attemptCmd.Parameters.AddWithValue(owner);
                await using var reader = await attemptCmd.ExecuteReaderAsync();
                while (await reader.ReadAsync())
                {
                    var id = reader.GetGuid(0);
                    if (!seenAttemptIds.Add(id)) continue;
                    result.Study.AssessmentAttempts.Add(new UserAssessmentAttempt(
                        id,
                        reader.GetString(1),
                        reader.GetInt32(2),
                        Enum.Parse<AssessmentAttemptMode>(reader.GetString(3), ignoreCase: true),
                        reader.GetString(4),
                        reader.GetString(5),
                        reader.GetFieldValue<string[]>(6),
                        reader.GetFieldValue<int[]>(7),
                        reader.GetFieldValue<int[]>(8),
                        reader.GetInt32(9),
                        reader.GetInt32(10),
                        reader.GetBoolean(11),
                        reader.GetFieldValue<string[]>(12),
                        reader.GetFieldValue<int[]>(13),
                        reader.GetFieldValue<string[]>(14),
                        reader.GetFieldValue<DateTimeOffset>(15),
                        reader.IsDBNull(16) ? null : DateOnly.FromDateTime(reader.GetDateTime(16))));
                }
            }

            await transaction.CommitAsync();
            return ProgressMigrator.NormalizeOnLoad(result);
        });
    }

    public async Task Save(Guid owner, Progress progress)
    {
        await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await gate.WaitAsync();
            try
            {
                ProgressMigrator.NormalizeOnLoad(progress);
                await using var connection = await source.OpenConnectionAsync();
                await using var transaction = await connection.BeginTransactionAsync();

                long nextRevision;
                await using (var command = new NpgsqlCommand(
                    "UPDATE progress SET data = $1::jsonb, revision = revision + 1 WHERE profile_id = $2 AND revision = $3 RETURNING revision",
                    connection, transaction))
                {
                    command.Parameters.AddWithValue(JsonSerializer.Serialize(progress, ServerProgressJson));
                    command.Parameters.AddWithValue(owner);
                    command.Parameters.AddWithValue(progress.Revision);
                    var scalar = await command.ExecuteScalarAsync()
                        ?? throw new InvalidOperationException("سیوت توی تب دیگه تغییر کرده. نوشته‌ات اینجا باقی مونده؛ قبل از بستن صفحه نگهش دار.");
                    nextRevision = (long)scalar;
                }

                await using (var batch = new NpgsqlBatch(connection, transaction))
                {
                    foreach (var lp in progress.Study.LabProgress.Values)
                    {
                        if (string.IsNullOrWhiteSpace(lp.LabId)) continue;
                        batch.BatchCommands.Add(BuildUpsertLabCommand(owner, lp));
                    }

                    var seenAttemptIds = new HashSet<Guid>();
                    foreach (var attempt in progress.Study.AssessmentAttempts)
                    {
                        if (seenAttemptIds.Add(attempt.Id))
                            batch.BatchCommands.Add(BuildInsertAttemptCommand(owner, attempt));
                    }

                    if (batch.BatchCommands.Count > 0)
                        await batch.ExecuteNonQueryAsync();
                }

                await transaction.CommitAsync();
                progress.Revision = nextRevision;
            }
            finally
            {
                gate.Release();
            }
        });
    }

    static NpgsqlBatchCommand BuildUpsertLabCommand(Guid owner, UserLabProgress lp)
    {
        const string sql = """
            INSERT INTO user_lab_progress (
                profile_id, chapter_id, lab_id, status, current_step, predict_answer,
                completed_checkpoints, spent_seconds, remaining_estimated_minutes, readme_log_draft,
                started_at, completed_at, updated_at, completed_once
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            ON CONFLICT (profile_id, lab_id) DO UPDATE SET
                chapter_id = EXCLUDED.chapter_id,
                status = EXCLUDED.status,
                current_step = EXCLUDED.current_step,
                predict_answer = EXCLUDED.predict_answer,
                completed_checkpoints = EXCLUDED.completed_checkpoints,
                spent_seconds = EXCLUDED.spent_seconds,
                remaining_estimated_minutes = EXCLUDED.remaining_estimated_minutes,
                readme_log_draft = EXCLUDED.readme_log_draft,
                started_at = COALESCE(user_lab_progress.started_at, EXCLUDED.started_at),
                completed_at = EXCLUDED.completed_at,
                updated_at = EXCLUDED.updated_at,
                completed_once = user_lab_progress.completed_once OR EXCLUDED.completed_once;
            """;

        var status = Enum.IsDefined(lp.Status) ? lp.Status : LabProgressStatus.NotStarted;
        var cmd = new NpgsqlBatchCommand(sql);
        cmd.Parameters.AddWithValue(owner);
        cmd.Parameters.AddWithValue(lp.ChapterId ?? "");
        cmd.Parameters.AddWithValue(lp.LabId ?? "");
        cmd.Parameters.AddWithValue(status.ToString());
        cmd.Parameters.AddWithValue(Math.Clamp(lp.CurrentStep, 0, 6));
        cmd.Parameters.AddWithValue(lp.PredictAnswer ?? "");
        cmd.Parameters.AddWithValue(lp.CompletedCheckpoints?.ToArray() ?? []);
        cmd.Parameters.AddWithValue(Math.Max(0, lp.SpentSeconds));
        cmd.Parameters.AddWithValue(Math.Max(0, lp.RemainingEstimatedMinutes));
        cmd.Parameters.AddWithValue(lp.ReadmeLogDraft ?? "");
        cmd.Parameters.AddWithValue(lp.StartedAt is { } started ? started.ToUniversalTime() : DBNull.Value);
        cmd.Parameters.AddWithValue(lp.CompletedAt is { } completed ? completed.ToUniversalTime() : DBNull.Value);
        cmd.Parameters.AddWithValue(lp.UpdatedAt.ToUniversalTime());
        cmd.Parameters.AddWithValue(lp.CompletedOnce || status == LabProgressStatus.Completed);
        return cmd;
    }

    static NpgsqlBatchCommand BuildInsertAttemptCommand(Guid owner, UserAssessmentAttempt attempt)
    {
        const string sql = """
            INSERT INTO user_assessment_attempts (
                id, profile_id, chapter_id, scenario_order, attempt_mode, evaluation_mode,
                main_answer, follow_up_answers, checked_rubric_indices, triggered_red_flag_indices,
                score, pass_threshold, passed, missed_criteria, routed_lesson_resume_indices, routed_lab_ids, created_at, study_date
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
            ON CONFLICT (profile_id, id) DO NOTHING;
            """;

        var evalMode = string.Equals(attempt.EvaluationMode, "ai", StringComparison.Ordinal) ? "ai" : "offline-rubric";
        var mode = Enum.IsDefined(attempt.AttemptMode) ? attempt.AttemptMode : AssessmentAttemptMode.Official;
        var cmd = new NpgsqlBatchCommand(sql);
        cmd.Parameters.AddWithValue(attempt.Id);
        cmd.Parameters.AddWithValue(owner);
        cmd.Parameters.AddWithValue(attempt.ChapterId ?? "");
        cmd.Parameters.AddWithValue(Math.Max(0, attempt.ScenarioOrder));
        cmd.Parameters.AddWithValue(mode.ToString());
        cmd.Parameters.AddWithValue(evalMode);
        cmd.Parameters.AddWithValue(attempt.MainAnswer ?? "");
        cmd.Parameters.AddWithValue(attempt.FollowUpAnswers ?? []);
        cmd.Parameters.AddWithValue(attempt.CheckedRubricIndices ?? []);
        cmd.Parameters.AddWithValue(attempt.TriggeredRedFlagIndices ?? []);
        cmd.Parameters.AddWithValue(Math.Clamp(attempt.Score, 0, 100));
        cmd.Parameters.AddWithValue(Math.Clamp(attempt.PassThreshold, 50, 100));
        cmd.Parameters.AddWithValue(attempt.Passed);
        cmd.Parameters.AddWithValue(attempt.MissedCriteria ?? []);
        cmd.Parameters.AddWithValue(attempt.RoutedLessonResumeIndices ?? []);
        cmd.Parameters.AddWithValue(attempt.RoutedLabIds ?? []);
        cmd.Parameters.AddWithValue(attempt.CreatedAt.ToUniversalTime());
        cmd.Parameters.AddWithValue(attempt.StudyDate is { } studyDate ? studyDate.ToDateTime(TimeOnly.MinValue) : DBNull.Value);
        return cmd;
    }
}
