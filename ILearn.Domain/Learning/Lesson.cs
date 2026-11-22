namespace ILearn.Domain.Learning;

public sealed class Lesson
{
    public const string CSharpSubject = "csharp";
    public const string RestApiSubject = "rest-api";
    public const string SqlSubject = "sql-fundamentals";
    public const string PostgreSqlSubject = "postgresql";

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
    public bool? Archived { get; init; }
    public bool Legacy => Archived ?? (Subject == CSharpSubject && Id.StartsWith('S'));
    public string Subject => CourseId ?? SubjectFor(Id);
    public string SaveKey => $"{Subject}/{Id}";
    public string ActivityKey(string activityId) => $"{SaveKey}/{activityId}";

    public static string SubjectFor(string id) => id.StartsWith("API", StringComparison.Ordinal) ? RestApiSubject
        : id.StartsWith("SQL", StringComparison.Ordinal) ? SqlSubject
        : id.StartsWith("PG", StringComparison.Ordinal) ? PostgreSqlSubject : CSharpSubject;

    public static string SubjectTitle(string subject) => subject switch
    {
        RestApiSubject => "REST API",
        SqlSubject => "مبانی SQL",
        PostgreSqlSubject => "PostgreSQL",
        _ => "C#"
    };
    public static string ProgressKey(string id) => $"{SubjectFor(id)}/{id}";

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
