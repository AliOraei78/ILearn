using System.Text.Json;
using ILearn.Application.Learning;
using ILearn.Domain.Learning;
using ILearn.Infrastructure.Learning;

namespace ILearn.ContentTool;

public static class LegacyCurriculum
{
    public static CurriculumSnapshot LoadDirectory(string directory) =>
        Load(name => File.ReadAllText(Path.Combine(directory, name)));

    public static CurriculumSnapshot Load(Func<string, string> read)
    {
        var courses = Parse<List<Course>>(read, "curriculum-courses.json");
        var lessons = LoadLessons(read);
        var assessments = LoadStudyAssessments(
            read("study-csharp.json"), read("study-csharp-objects.json"), read("study-csharp-generics.json"),
            read("study-csharp-runtime.json"), read("study-csharp-advanced.json"),
            read("study-sql.json"), read("study-api.json"), read("study-postgresql.json"));
        AddStudyPractices(lessons, read("study-practice-foundations.json"), read("study-practice-runtime.json"),
            read("study-practice-advanced.json"), read("study-practice-delivery.json"));
        var interviews = Parse<List<InterviewSubject>>(read, "interviews.json");
        var catalog = read("catalog.txt").Split(['\r', '\n'], StringSplitOptions.RemoveEmptyEntries);
        var foundations = Parse<List<StudyFoundation>>(read, "study-foundations.json");
        var exercises = Parse<List<CodeExercise>>(read, "code-room.json");
        return new CurriculumSnapshot(courses.AsReadOnly(), lessons.AsReadOnly(), exercises.AsReadOnly(), interviews.AsReadOnly(),
            Array.AsReadOnly(catalog), foundations.AsReadOnly(), assessments, new Dictionary<string, int>())
        {
            CodeTemplates = Parse<List<CodeTemplate>>(read, "code-templates.json").AsReadOnly()
        }.Validate();
    }

    static T Parse<T>(Func<string, string> read, string file) where T : class =>
        JsonSerializer.Deserialize<T>(read(file)) ?? throw new InvalidDataException("Empty curriculum file: " + file);

    static IReadOnlyDictionary<string, StudyQuestion[][]> LoadStudyAssessments(params string[] packs)
    {
        var assessments = new Dictionary<string, StudyQuestion[][]>(StringComparer.Ordinal);
        foreach (var pack in packs)
        {
            var chapters = JsonSerializer.Deserialize<Dictionary<string, StudyQuestion[][]>>(pack)
                ?? throw new InvalidDataException("Study assessment pack is empty.");
            foreach (var (id, variants) in chapters)
                if (!assessments.TryAdd(id, variants))
                    throw new InvalidDataException("Duplicate study assessments for " + id);
        }
        return new System.Collections.ObjectModel.ReadOnlyDictionary<string, StudyQuestion[][]>(assessments);
    }

    static void AddStudyPractices(IReadOnlyList<Lesson> lessons, params string[] packs)
    {
        var byId = lessons.ToDictionary(lesson => lesson.Id, StringComparer.Ordinal);
        foreach (var pack in packs)
        {
            var chapters = JsonSerializer.Deserialize<Dictionary<string, Dictionary<int, LessonPractice>>>(pack)
                ?? throw new InvalidDataException("Study practice pack is empty.");
            foreach (var (id, practices) in chapters)
            {
                if (!byId.TryGetValue(id, out var lesson) || practices is null)
                    throw new InvalidDataException("Unknown chapter in study practice pack: " + id);
                foreach (var (index, practice) in practices)
                {
                    var position = lesson.GetSessionPosition(index);
                    var session = lesson.Sessions[position];
                    if (lesson.GetSessionResumeIndex(position) != index || session.Practice is not null ||
                        session.ActivityIds.Length != 0 || practice is null ||
                        string.IsNullOrWhiteSpace(practice.Prompt) || string.IsNullOrWhiteSpace(practice.Criteria))
                        throw new InvalidDataException($"Invalid study practice for {id}/{index}.");
                    session.Practice = practice with { ShowWithActivity = false };
                }
            }
        }
    }

    static List<Lesson> LoadLessons(Func<string, string> read)
    {
        var lessons = JsonSerializer.Deserialize<List<Lesson>>(read("lessons.json"))!;
        var revisions = JsonSerializer.Deserialize<Dictionary<string, Activity>>(read("revisions.json"))!;
        var introductions = JsonSerializer.Deserialize<Dictionary<string, string>>(read("introductions.json"))!;
        foreach (var lesson in lessons) if (introductions.TryGetValue(lesson.Id, out var introduction)) lesson.Summary = introduction;
        foreach (var lesson in lessons) foreach (var activity in lesson.Activities)
        {
            if (revisions.TryGetValue(lesson.Id + "/" + activity.Id, out var revision))
            {
                activity.Prompt = revision.Prompt; activity.Solution = revision.Solution; activity.SolutionCode = revision.SolutionCode;
            }
            if (!activity.IsAi && activity.Game is null && activity.Puzzle is null) activity.Solution += "\nانتخاب‌های درست:\n" + string.Join("\n", activity.Answers.Select(key =>
            {
                var parts = key.Split(':');
                return parts.Length == 2 ? activity.Rows[int.Parse(parts[0])] + ": " + activity.Options[int.Parse(parts[1])] : activity.Options[int.Parse(key)];
            }));
        }
        var roadmap = JsonSerializer.Deserialize<List<Lesson>>(read("csharp-v2.json"))
            ?? throw new InvalidDataException("C# curriculum is empty.");
        if (!roadmap.Select(l => l.Id).SequenceEqual(Enumerable.Range(1, 123).Select(i => $"R{i:000}")))
            throw new InvalidDataException("C# units must cover R001 through R123 in order.");
        foreach (var lesson in roadmap)
        {
            if (lesson.Phase is < 1 or > 11 || lesson.Activities.Count < 4 || lesson.Activities.Select(a => a.Id).Distinct().Count() != lesson.Activities.Count ||
                lesson.Prerequisites.Any(id => string.CompareOrdinal(id, lesson.Id) >= 0 || !roadmap.Any(l => l.Id == id)))
                throw new InvalidDataException("Invalid C# unit: " + lesson.Id);
        }
        List<Lesson> curriculum = [.. roadmap, .. lessons];
        var teaching = JsonSerializer.Deserialize<Dictionary<string, LessonSession[]>>(read("teaching.json"))
            ?? throw new InvalidDataException("Teaching content is empty.");
        if (teaching.Count != curriculum.Count)
            throw new InvalidDataException("Teaching content must cover every curriculum chapter.");
        foreach (var lesson in curriculum)
        {
            if (!teaching.TryGetValue(lesson.Id, out var sessions) || sessions is null)
                throw new InvalidDataException("Invalid teaching sessions for " + lesson.Id);
            lesson.Sessions = sessions;
        }

        var restApi = JsonSerializer.Deserialize<List<Lesson>>(read("rest-api.json"))
            ?? throw new InvalidDataException("REST API curriculum is empty.");
        if (restApi.Count == 0 || !restApi.Select(l => l.Id).SequenceEqual(Enumerable.Range(1, restApi.Count).Select(i => $"API{i:000}")))
            throw new InvalidDataException("REST API units must be consecutive from API001.");
        foreach (var lesson in restApi)
        {
            if (lesson.Phase < 1 || string.IsNullOrWhiteSpace(lesson.PhaseTitle) ||
                string.IsNullOrWhiteSpace(lesson.Objective) || string.IsNullOrWhiteSpace(lesson.Summary) ||
                lesson.Activities.Count(a => !a.IsAi) < 3 || !lesson.Activities.Any(a => a.Kind == "workshop") ||
                lesson.Activities.Select(a => a.Id).Distinct().Count() != lesson.Activities.Count ||
                lesson.Prerequisites.Any(id => !roadmap.Any(l => l.Id == id) &&
                    (!restApi.Any(l => l.Id == id) || string.CompareOrdinal(id, lesson.Id) >= 0)))
                throw new InvalidDataException("Invalid REST API unit: " + lesson.Id);
        }
        curriculum.InsertRange(roadmap.Count, restApi);

        var sql = LoadWorkshopPath(read("sql-fundamentals.json"), "SQL", "000", []);
        curriculum.InsertRange(roadmap.Count + restApi.Count, sql);
        var postgres = LoadWorkshopPath(read("postgresql.json"), "PG", "00", sql);
        curriculum.InsertRange(roadmap.Count + restApi.Count + sql.Count, postgres);

        return curriculum;
    }

    static List<Lesson> LoadWorkshopPath(string content, string prefix, string numberFormat, IReadOnlyList<Lesson> prerequisites)
    {
        var units = JsonSerializer.Deserialize<List<Lesson>>(content)
            ?? throw new InvalidDataException(prefix + " curriculum is empty.");
        var expectedIds = Enumerable.Range(1, units.Count)
            .Select(number => prefix + number.ToString(numberFormat, System.Globalization.CultureInfo.InvariantCulture));
        if (units.Count == 0 || !units.Select(lesson => lesson.Id).SequenceEqual(expectedIds))
            throw new InvalidDataException(prefix + " units must have consecutive IDs.");

        foreach (var lesson in units)
        {
            if (lesson.Phase < 1 || string.IsNullOrWhiteSpace(lesson.PhaseTitle) ||
                string.IsNullOrWhiteSpace(lesson.Objective) || string.IsNullOrWhiteSpace(lesson.Summary) ||
                lesson.Activities.Count(activity => activity.Kind == "workshop") != 1 ||
                lesson.Activities.Select(activity => activity.Id).Distinct().Count() != lesson.Activities.Count ||
                lesson.Prerequisites.Any(id => !prerequisites.Any(unit => unit.Id == id) &&
                    (!units.Any(unit => unit.Id == id) || string.CompareOrdinal(id, lesson.Id) >= 0)))
                throw new InvalidDataException("Invalid " + prefix + " unit: " + lesson.Id);

        }
        return units;
    }

}
