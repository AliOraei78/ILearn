using System.IO.Compression;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ILearn.Infrastructure.Learning;

public sealed record CurriculumSnapshot(
    IReadOnlyList<Course> Courses,
    IReadOnlyList<Lesson> Lessons,
    IReadOnlyList<CodeExercise> CodeRoomSamples,
    IReadOnlyList<InterviewSubject> Interviews,
    IReadOnlyList<string> Catalog,
    IReadOnlyList<StudyFoundation> StudyFoundations,
    IReadOnlyDictionary<string, StudyQuestion[][]> StudyAssessments,
    IReadOnlyDictionary<string, int> RetiredActivityXp,
    bool UsesStudyRoutine = false) : ICurriculum
{
    public IReadOnlyList<CodeTemplate> CodeTemplates { get; init; } = [];

    public CurriculumSnapshot RequirePublishedEdition()
    {
        if (!UsesStudyRoutine || CodeTemplates.Count == 0)
            throw new InvalidDataException("Import or publish the current study curriculum before running ILearn.");
        return this;
    }

    [JsonIgnore]
    public IReadOnlyList<CodeExercise> CodeExercises { get; } = Array.AsReadOnly<CodeExercise>(
        [.. CodeRoomSamples, .. Lessons.Where(lesson => !lesson.Legacy && lesson.Subject is Lesson.CSharpSubject or Lesson.RestApiSubject)
            .SelectMany(lesson => lesson.Activities.Where(activity => activity.Kind == "workshop")
                .Select(activity => new CodeExercise
                {
                    Subject = lesson.Subject,
                    Technology = lesson.Subject == Lesson.RestApiSubject ? "REST API" : "C#",
                    LessonId = lesson.Id,
                    LessonTitle = lesson.Title,
                    Template = "implement",
                    Activity = activity
                }))]);

    public static readonly JsonSerializerOptions Serialization = new()
    {
        Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        IgnoreReadOnlyProperties = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public CurriculumSnapshot Validate()
    {
        LessonContent.Validate(Courses, Lessons);
        StudyContent.Validate(this);
        ExerciseContent.Validate(this);
        if (Catalog.Count == 0 || Catalog.Any(string.IsNullOrWhiteSpace))
            throw new InvalidDataException("Curriculum catalog is empty or incomplete.");
        var activeKeys = ActivityRewards().Select(entry => entry.Key).ToHashSet(StringComparer.Ordinal);
        if (RetiredActivityXp.Any(entry => entry.Value <= 0 || activeKeys.Contains(entry.Key)))
            throw new InvalidDataException("Retired activity rewards must be positive and separate from active activity keys.");
        if (UsesStudyRoutine && (Lessons.Any(lesson => lesson.Legacy || lesson.Activities.Any(activity =>
            activity.Game is not null || activity.Puzzle is not null || activity.Kind is not ("choice" or "explain" or "workshop") ||
            string.IsNullOrWhiteSpace(activity.Title) || string.IsNullOrWhiteSpace(activity.Hint) ||
            string.IsNullOrWhiteSpace(activity.Explanation) || activity.Kind == "choice" &&
                (activity.Options.Length < 2 || activity.Answers.Length == 0 || !activity.Multiple && activity.Answers.Length != 1 ||
                    activity.Answers.Any(answer => !int.TryParse(answer, out var index) || index < 0 || index >= activity.Options.Length)))) ||
            StudyFoundations.Count != 0))
            throw new InvalidDataException("A study edition must use the shared practice formats and active chapters.");
        return this;
    }

    public IEnumerable<KeyValuePair<string, int>> ActivityRewards() =>
        Lessons.SelectMany(lesson => lesson.Activities.Select(activity => KeyValuePair.Create(lesson.ActivityKey(activity.Id), activity.Xp)))
            .Concat(CodeExercises.Select(exercise => KeyValuePair.Create(exercise.Key, exercise.Xp)));

    public void WritePack(Stream destination)
    {
        using var compressed = new GZipStream(destination, CompressionLevel.SmallestSize, leaveOpen: true);
        JsonSerializer.Serialize(compressed, new Pack(1, this), Serialization);
    }

    public static CurriculumSnapshot ReadPack(byte[] bytes)
    {
        using var input = new MemoryStream(bytes, writable: false);
        using var compressed = new GZipStream(input, CompressionMode.Decompress);
        var pack = JsonSerializer.Deserialize<Pack>(compressed, Serialization);
        if (pack is not { Version: 1, Content: { } content })
            throw new InvalidDataException("Unsupported curriculum pack.");
        return content.Validate();
    }

    sealed record Pack(int Version, CurriculumSnapshot Content);
}
