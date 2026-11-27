using ILearn.Infrastructure.Curriculum;
using Npgsql;

namespace ILearn.ContentTool;

public static class CurriculumPublisher
{
    public static CurriculumSnapshot KeepEarnedRewards(CurriculumSnapshot next, CurriculumSnapshot previous)
    {
        var retired = new Dictionary<string, int>(previous.RetiredActivityXp, StringComparer.Ordinal);
        foreach (var (key, value) in previous.ActivityRewards().Concat(next.RetiredActivityXp))
            retired.TryAdd(key, value);
        foreach (var (key, _) in next.ActivityRewards())
            retired.Remove(key);
        return next with { RetiredActivityXp = retired };
    }

    public static async Task Write(NpgsqlDataSource source, CurriculumSnapshot content, long? replacingRevision = null)
    {
        content.Validate().RequirePublishedEdition();

        await using var connection = await source.OpenConnectionAsync();
        await using var transaction = await connection.BeginTransactionAsync();

        await using var gate = new NpgsqlCommand("SELECT revision FROM curriculum_revision WHERE singleton FOR UPDATE", connection, transaction);
        var revision = (long)(await gate.ExecuteScalarAsync() ?? throw new InvalidDataException("Missing curriculum revision."));

        if (replacingRevision is { } expected)
        {
            if (revision != expected)
                throw new InvalidOperationException("The curriculum changed while the new edition was being prepared. Try again.");
            await using var clear = new NpgsqlCommand(ClearPublishedContent, connection, transaction);
            await clear.ExecuteNonQueryAsync();
        }
        else
        {
            await using var exists = new NpgsqlCommand("SELECT EXISTS (SELECT 1 FROM curriculum_courses)", connection, transaction);
            if (await exists.ExecuteScalarAsync() is true)
                throw new InvalidOperationException("The curriculum database already contains content. Import requires an empty curriculum.");
        }

        await using var batch = new NpgsqlBatch(connection, transaction);
        CodeRoomWriter.AppendTemplates(batch, content);
        AcademyWriter.AppendCore(batch, content);
        AcademyWriter.AppendActivitiesAndAssessments(batch, content);
        CodeRoomWriter.AppendSubjectsAndExercises(batch, content);
        InterviewWriter.AppendAll(batch, content);
        batch.BatchCommands.Add(new NpgsqlBatchCommand("UPDATE curriculum_revision SET schema_version = 2 WHERE singleton"));

        await batch.ExecuteNonQueryAsync();
        await transaction.CommitAsync();
    }

    const string ClearPublishedContent = """
        DELETE FROM interview_question_sources;
        DELETE FROM interview_questions;
        DELETE FROM interview_sources;
        DELETE FROM interview_subjects;
        DELETE FROM code_room_exercise_files;
        DELETE FROM code_room_exercises;
        DELETE FROM code_room_subjects;
        DELETE FROM curriculum_chapter_interview_rubric;
        DELETE FROM curriculum_chapter_interview_scenarios;
        DELETE FROM curriculum_chapter_job_ready;
        DELETE FROM curriculum_assessment_questions;
        DELETE FROM curriculum_session_activities;
        DELETE FROM curriculum_activity_files;
        DELETE FROM curriculum_activities;
        DELETE FROM curriculum_sessions;
        DELETE FROM curriculum_chapter_prerequisites;
        DELETE FROM curriculum_chapters;
        DELETE FROM curriculum_phases;
        DELETE FROM curriculum_course_placements;
        DELETE FROM curriculum_courses;
        DELETE FROM code_room_templates;
        DELETE FROM curriculum_retired_xp;
        """;
}
