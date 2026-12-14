namespace ILearn.Domain.Academy;

public sealed class Lesson
{
    public const string DevFoundationsSubject = CourseSubjects.DevFoundations;
    public const string CSharpCoreSubject = CourseSubjects.CSharpCore;
    public const string PostgresSqlCoreSubject = CourseSubjects.PostgresSqlCore;
    public const string EfCoreDapperCoreSubject = CourseSubjects.EfCoreDapperCore;
    public const string RestApiCoreSubject = CourseSubjects.RestApiCore;
    public const string DockerCicdTestingCoreSubject = CourseSubjects.DockerCicdTestingCore;
    public const string ArchitectureDddCoreSubject = CourseSubjects.ArchitectureDddCore;
    public const string DistributedMicroservicesCoreSubject = CourseSubjects.DistributedMicroservicesCore;
    public const string CloudDevopsNosqlElectivesSubject = CourseSubjects.CloudDevopsNosqlElectives;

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
    public PracticalLab[] PracticalLabs { get; set; } = [];

    public bool HasPracticalLab => PracticalLabs is { Length: > 0 };
    public bool IsModularV4 => JobReady?.UsesModularFlow == true || HasPracticalLab;

    public string Subject => string.IsNullOrWhiteSpace(CourseId) ? SubjectFor(Id) : CourseId;
    public string ActivityKey(string activityId) => $"{Subject}/{Id}/{activityId}";

    public PracticalLab? FindLab(string? labId) => LessonNavigation.FindLab(this, labId);
    public PracticalLab[] OrderedPracticalLabs() => LessonNavigation.OrderedPracticalLabs(this);
    public int GetLabSequenceNumber(string? labId) => LessonNavigation.GetLabSequenceNumber(this, labId);
    public int? PrimaryLinkedLessonNumber(PracticalLab lab) => LessonNavigation.PrimaryLinkedLessonNumber(this, lab);
    public PracticalLab[] LabsAfterLesson(int lessonResumeIndex) => LessonNavigation.LabsAfterLesson(this, lessonResumeIndex);

    public static string SubjectFor(string id) => CourseSubjects.SubjectFor(id);

    public int GetSessionResumeIndex(int position) => LessonNavigation.GetSessionResumeIndex(this, position);
    public int ActiveSessionCount() => LessonNavigation.ActiveSessionCount(this);
    public int ActiveSessionNumber(int position) => LessonNavigation.ActiveSessionNumber(this, position);

    public int? PreviousActiveSessionPosition(int position) =>
        Sessions is { Length: > 0 } ? LessonNavigation.StepActiveSessionPosition(this, Math.Min(position - 1, Sessions.Length - 1), -1) : null;

    public int? NextActiveSessionPosition(int position) =>
        Sessions is { Length: > 0 } ? LessonNavigation.StepActiveSessionPosition(this, Math.Max(position + 1, 0), 1) : null;

    public int GetSessionPosition(int resumeIndex) => LessonNavigation.GetSessionPosition(this, resumeIndex);
}
