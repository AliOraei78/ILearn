using Npgsql;

namespace ILearn.Infrastructure.Server.Learning;

/// <summary>Reads and batch-upserts relational practical lab progress rows for a learner.</summary>
internal static class LabProgressBatchWriter
{
    public static async Task ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid owner,
        IDictionary<string, UserLabProgress> target)
    {
        await using var cmd = new NpgsqlCommand("""
            SELECT chapter_id, lab_id, status, current_step, predict_answer, completed_checkpoints,
                   spent_seconds, remaining_estimated_minutes, readme_log_draft, started_at, completed_at, updated_at, completed_once
              FROM user_lab_progress
             WHERE profile_id = $1
            """, connection, transaction);
        cmd.Parameters.AddWithValue(owner);

        await using var reader = await cmd.ExecuteReaderAsync();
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
            target[lp.LabId] = lp;
        }
    }

    public static NpgsqlBatchCommand BuildUpsertCommand(Guid owner, UserLabProgress lp)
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
}
