using System.Data;
using System.Text.Json;
using ILearn.Application.Learning;
using ILearn.Domain.Learning;
using Npgsql;

namespace ILearn.Infrastructure.Learning;

public sealed record CurriculumRevision(long Number, CurriculumSnapshot Content);

public sealed class PostgresCurriculum(NpgsqlDataSource source)
{
    public Task Initialize(CancellationToken cancellationToken = default) =>
        CurriculumSchema.Initialize(source, cancellationToken);

    public async Task<CurriculumRevision?> Read(long? knownRevision = null, CancellationToken cancellationToken = default)
    {
        await using var connection = await source.OpenConnectionAsync(cancellationToken);
        await using var transaction = await connection.BeginTransactionAsync(IsolationLevel.RepeatableRead, cancellationToken);
        await using var version = new NpgsqlCommand("SELECT revision, study_routine FROM curriculum_revision WHERE singleton", connection, transaction);
        await using var metadata = await version.ExecuteReaderAsync(cancellationToken);
        if (!await metadata.ReadAsync(cancellationToken)) throw new InvalidDataException("Missing curriculum revision.");
        var revision = metadata.GetInt64(0);
        var studyRoutine = metadata.GetBoolean(1);
        await metadata.CloseAsync();
        if (revision == knownRevision) return null;

        await using var command = new NpgsqlCommand(SelectContent, connection, transaction);
        await using var rows = await command.ExecuteReaderAsync(cancellationToken);
        var courses = await ReadRows(rows, row => new Course(row.GetString(0), row.GetString(1), row.GetString(2), row.GetString(3)), cancellationToken);
        var chapters = await ReadNext(rows, row => new Lesson
        {
            Id = row.GetString(0), CourseId = row.GetString(1), Title = row.GetString(2), Summary = row.GetString(3),
            Phase = row.GetInt32(4), PhaseTitle = row.GetString(5), Topics = row.GetString(6), Objective = row.GetString(7),
            Example = row.GetString(8), ExampleOutput = row.GetString(9), Archived = row.GetBoolean(10)
        }, cancellationToken);
        var prerequisites = (await ReadNext(rows, row => (Chapter: row.GetString(0), Prerequisite: row.GetString(1)), cancellationToken))
            .ToLookup(row => row.Chapter, row => row.Prerequisite, StringComparer.Ordinal);
        var activities = (await ReadNext(rows, row => (Chapter: row.GetString(0), Activity: ReadActivity(row)), cancellationToken))
            .ToLookup(row => row.Chapter, row => row.Activity, StringComparer.Ordinal);
        var sessionActivities = (await ReadNext(rows, row => ((row.GetString(0), row.GetInt32(1)), row.GetString(2)), cancellationToken))
            .ToLookup(row => row.Item1, row => row.Item2);
        var sessions = (await ReadNext(rows, row => (Chapter: row.GetString(0), Session: ReadSession(row, sessionActivities)), cancellationToken))
            .ToLookup(row => row.Chapter, row => row.Session, StringComparer.Ordinal);
        foreach (var chapter in chapters)
        {
            chapter.Prerequisites = prerequisites[chapter.Id].ToArray();
            chapter.Activities = activities[chapter.Id].ToList();
            chapter.Sessions = sessions[chapter.Id].ToArray();
        }

        var questions = await ReadNext(rows, row => (Chapter: row.GetString(0), Variant: row.GetInt32(1), Question:
            new StudyQuestion(row.GetString(2), row.GetString(3), row.GetString(4), row.GetString(5),
                row.IsDBNull(6) ? null : row.GetFieldValue<string[]>(6)) { ContentVersion = row.GetInt32(7) }), cancellationToken);
        var assessments = questions.GroupBy(row => row.Chapter, StringComparer.Ordinal)
            .ToDictionary(chapter => chapter.Key, chapter => chapter.GroupBy(row => row.Variant)
                .Select(variant => variant.Select(row => row.Question).ToArray()).ToArray(), StringComparer.Ordinal);
        var foundations = await ReadNext(rows, row => Json<StudyFoundation>(row, 0), cancellationToken);
        var templates = await ReadNext(rows, row => new CodeTemplate(row.GetString(0), row.GetString(1), row.GetString(2), row.GetBoolean(3)), cancellationToken);
        var exercises = await ReadNext(rows, row => Json<CodeExercise>(row, 0), cancellationToken);
        var interviews = await ReadNext(rows, row => Json<InterviewSubject>(row, 0), cancellationToken);
        var catalog = await ReadNext(rows, row => row.GetString(0), cancellationToken);
        var retired = await ReadNext(rows, row => (Key: row.GetString(0), Xp: row.GetInt32(1)), cancellationToken);
        await rows.CloseAsync();
        await transaction.CommitAsync(cancellationToken);

        return new CurriculumRevision(revision, new CurriculumSnapshot(courses, chapters, exercises, interviews, catalog,
            foundations, ReadOnly(assessments), ReadOnly(retired.ToDictionary(row => row.Key, row => row.Xp, StringComparer.Ordinal)), studyRoutine)
            { CodeTemplates = templates }.Validate());
    }

    static Activity ReadActivity(NpgsqlDataReader row)
    {
        var activity = Json<Activity>(row, 5);
        activity.Id = row.GetString(1);
        activity.Kind = row.GetString(2);
        activity.Title = row.GetString(3);
        activity.Prompt = row.GetString(4);
        return activity;
    }

    static LessonSession ReadSession(NpgsqlDataReader row, ILookup<(string, int), string> activities) => new()
    {
        ResumeIndex = row.GetInt32(1), Title = row.GetString(2), Goal = row.GetString(3),
        Text = row.GetString(4), CommonMistake = row.GetString(5),
        ActivityIds = activities[(row.GetString(0), row.GetInt32(1))].ToArray(),
        Practice = row.IsDBNull(6) ? null : new LessonPractice(row.GetString(6), row.GetString(7), row.GetBoolean(8))
    };

    static IReadOnlyDictionary<string, T> ReadOnly<T>(Dictionary<string, T> dictionary) =>
        new System.Collections.ObjectModel.ReadOnlyDictionary<string, T>(dictionary);

    static T Json<T>(NpgsqlDataReader row, int ordinal) =>
        JsonSerializer.Deserialize<T>(row.GetString(ordinal), CurriculumSnapshot.Serialization)
        ?? throw new InvalidDataException("Invalid curriculum data in " + row.GetName(ordinal));

    static async Task<IReadOnlyList<T>> ReadNext<T>(NpgsqlDataReader rows, Func<NpgsqlDataReader, T> map, CancellationToken token)
    {
        await rows.NextResultAsync(token);
        return await ReadRows(rows, map, token);
    }

    static async Task<IReadOnlyList<T>> ReadRows<T>(NpgsqlDataReader rows, Func<NpgsqlDataReader, T> map, CancellationToken token)
    {
        var values = new List<T>();
        while (await rows.ReadAsync(token)) values.Add(map(rows));
        return values.AsReadOnly();
    }

    const string SelectContent = """
        SELECT id, title, display_title, summary FROM curriculum_courses ORDER BY sort_order;
        SELECT chapter.id, chapter.course_id, chapter.title, chapter.summary, phase.number, phase.title,
               chapter.topics, chapter.objective, chapter.example, chapter.example_output, chapter.archived
          FROM curriculum_chapters chapter JOIN curriculum_phases phase
            ON phase.course_id = chapter.course_id AND phase.number = chapter.phase_number ORDER BY chapter.sort_order;
        SELECT chapter_id, prerequisite_id FROM curriculum_chapter_prerequisites ORDER BY chapter_id, sort_order;
        SELECT chapter_id, id, kind, title, prompt, data FROM curriculum_activities ORDER BY chapter_id, sort_order;
        SELECT chapter_id, resume_index, activity_id FROM curriculum_session_activities ORDER BY chapter_id, resume_index, sort_order;
        SELECT chapter_id, resume_index, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity
          FROM curriculum_sessions ORDER BY chapter_id, sort_order;
        SELECT chapter_id, variant_order, skill, prompt, answer, feedback, options, content_version
          FROM curriculum_assessment_questions ORDER BY chapter_id, variant_order, question_order;
        SELECT data FROM curriculum_foundations ORDER BY sort_order;
        SELECT id, title, description, accepts_code FROM curriculum_code_templates ORDER BY sort_order;
        SELECT data FROM curriculum_code_samples ORDER BY sort_order;
        SELECT data FROM curriculum_interviews ORDER BY sort_order;
        SELECT label FROM curriculum_catalog ORDER BY sort_order;
        SELECT activity_key, xp FROM curriculum_retired_xp ORDER BY activity_key;
        """;
}
