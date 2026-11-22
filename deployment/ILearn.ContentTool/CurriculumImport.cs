using System.Text.Json;
using ILearn.Infrastructure.Learning;
using Npgsql;
using NpgsqlTypes;

namespace ILearn.ContentTool;

static class CurriculumImport
{
    static readonly JsonSerializerOptions RowSerialization = new(CurriculumSnapshot.Serialization) { IgnoreReadOnlyProperties = false };

    public static async Task Write(NpgsqlDataSource source, CurriculumSnapshot content, long? replacingRevision = null)
    {
        await using var connection = await source.OpenConnectionAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using var gate = new NpgsqlCommand("""
            SELECT revision FROM curriculum_revision WHERE singleton FOR UPDATE;
            """, connection, transaction);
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
        AddRows(batch, "curriculum_courses", "id, sort_order, title, display_title, summary",
            content.Courses.Select((course, index) => new
            {
                id = course.Id, sort_order = index, title = course.Title, display_title = course.DisplayTitle, summary = course.Summary
            }));
        AddRows(batch, "curriculum_phases", "course_id, number, title",
            content.Lessons.Select(chapter => new { course_id = chapter.Subject, number = chapter.Phase, title = chapter.PhaseTitle }).Distinct());
        AddRows(batch, "curriculum_chapters", "id, course_id, phase_number, sort_order, title, summary, topics, objective, example, example_output, archived",
            content.Lessons.Select((chapter, index) => new
            {
                id = chapter.Id, course_id = chapter.Subject, phase_number = chapter.Phase, sort_order = index,
                title = chapter.Title, summary = chapter.Summary, topics = chapter.Topics, objective = chapter.Objective,
                example = chapter.Example, example_output = chapter.ExampleOutput, archived = chapter.Legacy
            }));
        AddRows(batch, "curriculum_chapter_prerequisites", "chapter_id, prerequisite_id, sort_order",
            content.Lessons.SelectMany(chapter => chapter.Prerequisites.Select((id, index) => new
            {
                chapter_id = chapter.Id, prerequisite_id = id, sort_order = index
            })));
        AddRows(batch, "curriculum_activities", "chapter_id, id, sort_order, kind, title, prompt, data",
            content.Lessons.SelectMany(chapter => chapter.Activities.Select((activity, index) => new
            {
                chapter_id = chapter.Id, id = activity.Id, sort_order = index, kind = activity.Kind, title = activity.Title,
                prompt = activity.Prompt, data = ActivityData(activity)
            })));
        AddRows(batch, "curriculum_sessions", "chapter_id, resume_index, sort_order, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity",
            content.Lessons.SelectMany(chapter => chapter.Sessions.Select((session, index) => new
            {
                chapter_id = chapter.Id, resume_index = chapter.GetSessionResumeIndex(index), sort_order = index,
                title = session.Title, goal = session.Goal, body = session.Text, common_mistake = session.CommonMistake,
                practice_prompt = session.Practice?.Prompt, practice_criteria = session.Practice?.Criteria,
                show_with_activity = session.Practice?.ShowWithActivity
            })));
        AddRows(batch, "curriculum_session_activities", "chapter_id, resume_index, activity_id, sort_order",
            content.Lessons.SelectMany(chapter => chapter.Sessions.SelectMany((session, index) =>
                session.ActivityIds.Select((id, order) => new
                {
                    chapter_id = chapter.Id, resume_index = chapter.GetSessionResumeIndex(index), activity_id = id, sort_order = order
                }))));
        AddRows(batch, "curriculum_assessment_questions", "chapter_id, variant_order, question_order, skill, prompt, answer, feedback, options, content_version",
            content.StudyAssessments.SelectMany(entry => entry.Value.SelectMany((variant, variantOrder) =>
                variant.Select((question, questionOrder) => new
                {
                    chapter_id = entry.Key, variant_order = variantOrder, question_order = questionOrder,
                    skill = question.Skill, prompt = question.Prompt, answer = question.Answer, feedback = question.Feedback,
                    options = question.Options, content_version = question.ContentVersion
                }))));
        AddRows(batch, "curriculum_foundations", "id, course_id, sort_order, data",
            content.StudyFoundations.Select((topic, index) => new
            {
                id = topic.Id, course_id = topic.Path, sort_order = index, data = Document(topic)
            }));
        AddRows(batch, "curriculum_code_samples", "exercise_key, sort_order, data",
            content.CodeRoomSamples.Select((exercise, index) => new { exercise_key = exercise.Key, sort_order = index, data = Document(exercise) }));
        AddRows(batch, "curriculum_code_templates", "id, sort_order, title, description, accepts_code",
            content.CodeTemplates.Select((template, index) => new
            {
                id = template.Id, sort_order = index, title = template.Title, description = template.Description,
                accepts_code = template.CodeAnswer
            }));
        AddRows(batch, "curriculum_interviews", "id, sort_order, data",
            content.Interviews.Select((subject, index) => new { id = subject.Id, sort_order = index, data = Document(subject) }));
        AddRows(batch, "curriculum_catalog", "sort_order, label",
            content.Catalog.Select((label, index) => new { sort_order = index, label }));

        AddRows(batch, "curriculum_retired_xp", "activity_key, xp",
            content.RetiredActivityXp.Select(entry => new { activity_key = entry.Key, xp = entry.Value }));
        var edition = new NpgsqlBatchCommand("UPDATE curriculum_revision SET study_routine = $1 WHERE singleton");
        edition.Parameters.Add(new NpgsqlParameter<bool> { TypedValue = content.UsesStudyRoutine });
        batch.BatchCommands.Add(edition);

        await batch.ExecuteNonQueryAsync();
        await transaction.CommitAsync();
    }

    static void AddRows<T>(NpgsqlBatch batch, string table, string columns, IEnumerable<T> rows)
    {
        var command = new NpgsqlBatchCommand($"INSERT INTO {table} ({columns}) SELECT {columns} FROM json_populate_recordset(NULL::{table}, $1)");
        command.Parameters.Add(new NpgsqlParameter { NpgsqlDbType = NpgsqlDbType.Json,
            Value = JsonSerializer.Serialize(rows, RowSerialization) });
        batch.BatchCommands.Add(command);
    }

    static System.Text.Json.Nodes.JsonObject ActivityData(ILearn.Domain.Learning.Activity activity)
    {
        var data = JsonSerializer.SerializeToNode(activity, CurriculumSnapshot.Serialization)!.AsObject();
        foreach (var column in new[] { "Id", "Kind", "Title", "Prompt" }) data.Remove(column);
        return data;
    }

    const string ClearPublishedContent = """
        DELETE FROM curriculum_chapter_prerequisites;
        DELETE FROM curriculum_chapters;
        DELETE FROM curriculum_foundations;
        DELETE FROM curriculum_phases;
        DELETE FROM curriculum_courses;
        DELETE FROM curriculum_code_samples;
        DELETE FROM curriculum_code_templates;
        DELETE FROM curriculum_interviews;
        DELETE FROM curriculum_catalog;
        DELETE FROM curriculum_retired_xp;
        """;

    static JsonElement Document<T>(T value) => JsonSerializer.SerializeToElement(value, CurriculumSnapshot.Serialization);
}
