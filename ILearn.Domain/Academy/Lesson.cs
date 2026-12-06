namespace ILearn.Domain.Academy;

public sealed class Lesson
{
    public const string CSharpCoreSubject = "csharp-core";
    public const string RestApiCoreSubject = "rest-api-core";

    public string Id { get; set; } = "";
    public string Title { get; set; } = "";
    public string Summary { get; set; } = "";
    public int Phase { get; set; }
    public string PhaseTitle { get; set; } = "";
    public string[] Prerequisites { get; set; } = [];
    public string Topics { get; set; } = "";
    public string Objective { get; set; } = "";
    public string Example { get; set; } = "";
    public string ExampleOutput { get; set; } = "";
    public LessonSession[] Sessions { get; set; } = [];
    public List<Activity> Activities { get; set; } = [];
    public string? CourseId { get; init; }
    public JobReadyModuleMeta? JobReady { get; set; }

    public string Subject => string.IsNullOrWhiteSpace(CourseId) ? SubjectFor(Id) : CourseId;
    public string ActivityKey(string activityId) => $"{Subject}/{Id}/{activityId}";

    public static string SubjectFor(string id) => id.StartsWith("RAJ", StringComparison.Ordinal)
        ? RestApiCoreSubject
        : id.StartsWith("CSJ", StringComparison.Ordinal)
            ? CSharpCoreSubject
            : CSharpCoreSubject;

    public int GetSessionResumeIndex(int position) => Sessions[position].ResumeIndex ?? position;

    public int GetSessionPosition(int resumeIndex)
    {
        for (int position = 0; position < Sessions.Length; position++)
        {
            if (GetSessionResumeIndex(position) == resumeIndex)
                return position;
        }

        return Math.Clamp(resumeIndex, 0, Sessions.Length - 1);
    }
}
