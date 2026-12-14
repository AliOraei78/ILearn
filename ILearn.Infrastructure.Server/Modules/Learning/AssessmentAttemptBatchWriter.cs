using Npgsql;

namespace ILearn.Infrastructure.Server.Learning;

/// <summary>Reads and idempotently appends relational interview/assessment attempt rows.</summary>
internal static class AssessmentAttemptBatchWriter
{
    public static async Task ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        Guid owner,
        ICollection<UserAssessmentAttempt> target)
    {
        var seenAttemptIds = target.Select(a => a.Id).ToHashSet();
        await using var cmd = new NpgsqlCommand("""
            SELECT id, chapter_id, scenario_order, attempt_mode, evaluation_mode, main_answer,
                   follow_up_answers, checked_rubric_indices, triggered_red_flag_indices,
                   score, pass_threshold, passed, missed_criteria,
                   routed_lesson_resume_indices, routed_lab_ids, created_at, study_date
              FROM user_assessment_attempts
             WHERE profile_id = $1
             ORDER BY created_at ASC, id ASC
            """, connection, transaction);
        cmd.Parameters.AddWithValue(owner);

        await using var reader = await cmd.ExecuteReaderAsync();
        while (await reader.ReadAsync())
        {
            var id = reader.GetGuid(0);
            if (!seenAttemptIds.Add(id)) continue;
            target.Add(new UserAssessmentAttempt(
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

    public static NpgsqlBatchCommand BuildInsertCommand(Guid owner, UserAssessmentAttempt attempt)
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
