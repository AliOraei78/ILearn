namespace ILearn.Domain.Academy;

public sealed class Lesson
{
    public const string CSharpSubject = "csharp";
    public const string RestApiSubject = "rest-api";
    public const string SqlSubject = "sql-fundamentals";
    public const string PostgreSqlSubject = "postgresql";
    public const string SqlServerSubject = "sql-server";
    public const string EfCoreSubject = "ef-core";
    public const string DapperSubject = "dapper";
    public const string AuthSecuritySubject = "auth-security";
    public const string DockerSubject = "docker";
    public const string DiTestingTddSubject = "di-testing-tdd";
    public const string ArchitecturePatternsSubject = "architecture-patterns";
    public const string GitSubject = "git";
    public const string CSharpCoreSubject = "csharp-core";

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
    public string SaveKey => $"{Subject}/{Id}";
    public string ActivityKey(string activityId) => $"{SaveKey}/{activityId}";

    public static string SubjectFor(string id) => id.StartsWith("API", StringComparison.Ordinal) ? RestApiSubject
        : id.StartsWith("SQL", StringComparison.Ordinal) ? SqlSubject
        : id.StartsWith("PG", StringComparison.Ordinal) ? PostgreSqlSubject
        : id.StartsWith("TSQL", StringComparison.Ordinal) ? SqlServerSubject
        : id.StartsWith("EF", StringComparison.Ordinal) ? EfCoreSubject
        : id.StartsWith("DAP", StringComparison.Ordinal) ? DapperSubject
        : id.StartsWith("AUTH", StringComparison.Ordinal) ? AuthSecuritySubject
        : id.StartsWith("DOC", StringComparison.Ordinal) ? DockerSubject
        : id.StartsWith("TST", StringComparison.Ordinal) ? DiTestingTddSubject
        : id.StartsWith("ARC", StringComparison.Ordinal) ? ArchitecturePatternsSubject
        : id.StartsWith("GIT", StringComparison.Ordinal) ? GitSubject
        : id.StartsWith("CSJ", StringComparison.Ordinal) ? CSharpCoreSubject : CSharpSubject;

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
