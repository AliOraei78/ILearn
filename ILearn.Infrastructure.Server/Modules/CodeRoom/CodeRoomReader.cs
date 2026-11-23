using Npgsql;
using static ILearn.Infrastructure.Curriculum.SqlReaderHelpers;

namespace ILearn.Infrastructure.Curriculum;

static class CodeRoomReader
{
    internal sealed record CodeRoomData(
        IReadOnlyList<CodeSubject> Subjects,
        IReadOnlyList<CodeTemplate> Templates,
        IReadOnlyList<CodeExercise> Exercises);

    public static async Task<CodeRoomData> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        CancellationToken ct)
    {
        await using var command = new NpgsqlCommand(SelectSql, connection, transaction);
        await using var rows = await command.ExecuteReaderAsync(ct);

        var subjects = await ReadRows(rows, r =>
            new CodeSubject(r.GetString(0), r.GetString(1), NullableString(r, 2)), ct);

        var templates = await ReadNext(rows, r =>
            new CodeTemplate(r.GetString(0), r.GetString(1), r.GetString(2), r.GetBoolean(3)), ct);

        var files = (await ReadNext(rows, r =>
            (Key: r.GetString(0), Path: r.GetString(1), Content: r.GetString(2)), ct))
            .ToLookup(r => r.Key, StringComparer.Ordinal);

        var exercises = await ReadNext(rows, r => MapExercise(r, files), ct);

        return new CodeRoomData(subjects, templates, exercises);
    }

    static CodeExercise MapExercise(
        NpgsqlDataReader row,
        ILookup<string, (string Key, string Path, string Content)> files)
    {
        var key = row.GetString(0);
        var refFiles = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var file in files[key])
            refFiles[file.Path] = file.Content;

        return new CodeExercise
        {
            Subject = row.GetString(1),
            Technology = row.GetString(2),
            LessonId = row.GetString(3),
            LessonTitle = row.GetString(4),
            Template = row.GetString(5),
            Preparation = NullableString(row, 6),
            Activity = new Activity
            {
                Id = row.GetString(7),
                ContentVersion = row.GetInt32(8),
                Kind = row.GetString(9),
                Title = row.GetString(10),
                Prompt = row.GetString(11),
                Code = row.GetString(12),
                AnswerFormat = row.GetString(13),
                Hint = row.GetString(14),
                Explanation = row.GetString(15),
                Solution = row.GetString(16),
                SolutionCode = row.GetString(17),
                AcceptedAnswers = row.GetFieldValue<string[]>(18),
                RubricCriteria = row.GetFieldValue<string[]>(19),
                Placeholder = NullableString(row, 20),
                ReferenceFiles = refFiles
            }
        };
    }

    const string SelectSql = """
        SELECT id, title, course_id FROM code_room_subjects ORDER BY sort_order;
        SELECT id, title, description, accepts_code FROM code_room_templates ORDER BY sort_order;
        SELECT exercise_key, file_path, content FROM code_room_exercise_files ORDER BY exercise_key, sort_order;
        SELECT e.exercise_key, e.subject_id, s.title, e.topic_code, e.topic_title, e.template_id, e.preparation,
               e.activity_id, e.content_version, e.kind, e.title, e.prompt, e.code, e.answer_format,
               e.hint, e.explanation, e.solution, e.solution_code, e.accepted_answers, e.rubric_criteria, e.placeholder
          FROM code_room_exercises e
          JOIN code_room_subjects s ON s.id = e.subject_id
         ORDER BY e.sort_order;
        """;
}
