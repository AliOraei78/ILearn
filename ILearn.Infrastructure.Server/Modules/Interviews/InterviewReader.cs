using Npgsql;
using static ILearn.Infrastructure.Curriculum.SqlReaderHelpers;

namespace ILearn.Infrastructure.Curriculum;

static class InterviewReader
{
    public static async Task<IReadOnlyList<InterviewSubject>> ReadAsync(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        CancellationToken ct)
    {
        await using var command = new NpgsqlCommand(SelectSql, connection, transaction);
        await using var rows = await command.ExecuteReaderAsync(ct);

        var subjects = await ReadRows(rows, r => new InterviewSubject
        {
            Id = r.GetString(0),
            Title = r.GetString(1),
            SelectionNote = r.GetString(2),
            ReviewedOn = r.GetString(3)
        }, ct);

        var sourcesBySubject = (await ReadNext(rows, r => (
            SubjectId: r.GetString(0),
            Source: new InterviewSource
            {
                Id = r.GetString(1),
                Title = r.GetString(2),
                Url = r.GetString(3),
                Role = r.GetString(4)
            }), ct))
            .ToLookup(r => r.SubjectId, r => r.Source, StringComparer.Ordinal);

        var questionSources = (await ReadNext(rows, r =>
            (Key: (r.GetString(0), r.GetString(1)), SourceId: r.GetString(2)), ct))
            .ToLookup(r => r.Key, r => r.SourceId);

        var questionsBySubject = (await ReadNext(rows, r =>
            (SubjectId: r.GetString(0), Question: MapQuestion(r, questionSources)), ct))
            .ToLookup(r => r.SubjectId, r => r.Question, StringComparer.Ordinal);

        foreach (var subject in subjects)
        {
            subject.Sources = sourcesBySubject[subject.Id].ToList();
            subject.Questions = questionsBySubject[subject.Id].ToList();
        }

        return subjects;
    }

    static InterviewQuestion MapQuestion(
        NpgsqlDataReader row,
        ILookup<(string, string), string> questionSources)
    {
        var subjectId = row.GetString(0);
        var questionId = row.GetString(1);
        var prepChapter = NullableString(row, 14);
        var prepResume = row.IsDBNull(15) ? (int?)null : row.GetInt32(15);

        return new InterviewQuestion
        {
            Category = row.GetString(2),
            Level = row.GetString(3),
            SourceIds = questionSources[(subjectId, questionId)].ToArray(),
            Preparation = prepChapter is not null && prepResume is { } resume
                ? new InterviewLesson(prepChapter, resume)
                : null,
            Activity = new Activity
            {
                Id = questionId,
                ContentVersion = row.GetInt32(4),
                Kind = "explain",
                Title = row.GetString(5),
                Prompt = row.GetString(6),
                Code = row.GetString(7),
                AnswerFormat = row.GetString(8),
                Hint = row.GetString(9),
                Explanation = row.GetString(10),
                Solution = row.GetString(11),
                SolutionCode = row.GetString(12),
                AcceptedAnswers = row.GetFieldValue<string[]>(13),
                RubricCriteria = row.GetFieldValue<string[]>(16),
                Placeholder = NullableString(row, 17)
            }
        };
    }

    const string SelectSql = """
        SELECT id, title, selection_note, to_char(reviewed_on, 'YYYY-MM-DD')
          FROM interview_subjects
         ORDER BY sort_order;
        SELECT subject_id, id, title, url, role
          FROM interview_sources
         ORDER BY subject_id, sort_order;
        SELECT subject_id, question_id, source_id
          FROM interview_question_sources
         ORDER BY subject_id, question_id, sort_order;
        SELECT subject_id, id, category, level, content_version, title, prompt, code, answer_format,
               hint, explanation, solution, solution_code, accepted_answers,
               preparation_chapter_id, preparation_resume_index, rubric_criteria, placeholder
          FROM interview_questions
         ORDER BY subject_id, sort_order;
        """;
}
