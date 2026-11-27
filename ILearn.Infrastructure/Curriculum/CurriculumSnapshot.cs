using System.IO.Compression;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ILearn.Infrastructure.Curriculum;

public sealed record CurriculumSnapshot(
    IReadOnlyList<Course> Courses,
    IReadOnlyList<Lesson> Lessons,
    IReadOnlyList<CodeExercise> CodeRoomSamples,
    IReadOnlyList<InterviewSubject> Interviews,
    IReadOnlyDictionary<string, StudyQuestion[][]> StudyAssessments,
    IReadOnlyDictionary<string, int> RetiredActivityXp) : ICurriculum
{
    public IReadOnlyList<CodeSubject> CodeSubjects { get; init; } = [];
    public IReadOnlyList<CodeTemplate> CodeTemplates { get; init; } = [];

    [JsonIgnore]
    public IReadOnlyList<CodeExercise> CodeExercises { get; } = BuildCodeExercises(Courses, Lessons, CodeRoomSamples);

    public static readonly JsonSerializerOptions Serialization = new()
    {
        Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        IgnoreReadOnlyProperties = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public CurriculumSnapshot RequirePublishedEdition()
    {
        if (Courses.Count == 0 || Lessons.Count == 0 || CodeTemplates.Count == 0 || CodeSubjects.Count == 0)
            throw new InvalidDataException("Import or publish the current study curriculum before running ILearn.");
        return this;
    }

    public CurriculumSnapshot Validate()
    {
        AcademyValidator.Validate(Courses, Lessons);
        AssessmentValidator.Validate(Lessons, StudyAssessments);
        CodeRoomValidator.Validate(this);
        InterviewValidator.Validate(Interviews, Courses, Lessons);

        var activeKeys = ActivityRewards().Select(entry => entry.Key).ToHashSet(StringComparer.Ordinal);
        if (RetiredActivityXp.Any(entry => entry.Value <= 0 || activeKeys.Contains(entry.Key)))
            throw new InvalidDataException("Retired activity rewards must be positive and separate from active activity keys.");

        return this;
    }

    public IEnumerable<KeyValuePair<string, int>> ActivityRewards() =>
        Lessons.SelectMany(lesson => lesson.Activities.Select(activity => KeyValuePair.Create(lesson.ActivityKey(activity.Id), activity.Xp)))
            .Concat(CodeExercises.Select(exercise => KeyValuePair.Create(exercise.Key, exercise.Xp)));

    public CurriculumSnapshot NormalizeCodeSubjects()
    {
        if (CodeSubjects.Count > 0) return this;

        var courseById = Courses.ToDictionary(c => c.Id, StringComparer.Ordinal);
        var subjects = new List<CodeSubject>();
        var seen = new HashSet<string>(StringComparer.Ordinal);

        foreach (var course in Courses)
        {
            if (seen.Add(course.Id))
                subjects.Add(new CodeSubject(course.Id, course.Title, course.Id));
        }
        foreach (var sample in CodeRoomSamples)
        {
            if (seen.Add(sample.Subject))
                subjects.Add(new CodeSubject(sample.Subject, sample.Technology, courseById.ContainsKey(sample.Subject) ? sample.Subject : null));
        }

        return this with { CodeSubjects = subjects.AsReadOnly() };
    }

    public void WritePack(Stream destination)
    {
        using var compressed = new GZipStream(destination, CompressionLevel.SmallestSize, leaveOpen: true);
        JsonSerializer.Serialize(compressed, new Pack(2, this), Serialization);
    }

    public static CurriculumSnapshot ReadPack(byte[] bytes)
    {
        using var input = new MemoryStream(bytes, writable: false);
        using var compressed = new GZipStream(input, CompressionMode.Decompress);
        var pack = JsonSerializer.Deserialize<Pack>(compressed, Serialization);
        if (pack is not { Version: 1 or 2 or 3, Content: { } content })
            throw new InvalidDataException("Unsupported curriculum pack.");
        return content.NormalizeCodeSubjects().Validate();
    }

    static IReadOnlyList<CodeExercise> BuildCodeExercises(
        IReadOnlyList<Course> courses,
        IReadOnlyList<Lesson> lessons,
        IReadOnlyList<CodeExercise> samples)
    {
        var courseTitles = courses.ToDictionary(c => c.Id, c => c.Title, StringComparer.Ordinal);
        var coreCourses = courses.Where(c => c.IsCore).Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        return Array.AsReadOnly<CodeExercise>(
            [.. samples, .. lessons
                .Where(lesson => !coreCourses.Contains(lesson.Subject))
                .SelectMany(lesson => lesson.Activities
                    .Where(activity => activity.Kind == "workshop")
                    .Select(activity => new CodeExercise
                    {
                        Subject = lesson.Subject,
                        Technology = courseTitles.GetValueOrDefault(lesson.Subject) ?? lesson.Subject,
                        LessonId = lesson.Id,
                        LessonTitle = lesson.Title,
                        Template = string.IsNullOrWhiteSpace(activity.CodeRoomTemplate) ? "implement" : activity.CodeRoomTemplate,
                        Activity = activity
                    }))]);
    }

    sealed record Pack(int Version, CurriculumSnapshot Content);
}
