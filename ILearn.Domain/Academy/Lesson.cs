namespace ILearn.Domain.Academy;

public sealed class Lesson
{
    public const string DevFoundationsSubject = "dev-foundations";
    public const string CSharpCoreSubject = "csharp-core";
    public const string PostgresSqlCoreSubject = "postgres-sql-core";
    public const string EfCoreDapperCoreSubject = "efcore-dapper-core";
    public const string RestApiCoreSubject = "rest-api-core";
    public const string DockerCicdTestingCoreSubject = "docker-cicd-testing-core";
    public const string ArchitectureDddCoreSubject = "architecture-ddd-core";
    public const string DistributedMicroservicesCoreSubject = "distributed-microservices-core";
    public const string CloudDevopsNosqlElectivesSubject = "cloud-devops-nosql-electives";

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

    public PracticalLab? FindLab(string? labId) =>
        string.IsNullOrWhiteSpace(labId) || PracticalLabs is not { Length: > 0 }
            ? null
            : PracticalLabs.FirstOrDefault(l => string.Equals(l.Id, labId, StringComparison.Ordinal));

    /// <summary>Returns all chapter labs in canonical educational order (linked lesson position, SortOrder, Id).</summary>
    public PracticalLab[] OrderedPracticalLabs()
    {
        if (PracticalLabs is not { Length: > 0 })
            return [];

        if (Sessions is not { Length: > 0 })
            return [.. PracticalLabs.OrderBy(l => l.SortOrder).ThenBy(l => l.Id, StringComparer.Ordinal)];

        var activeSessions = Sessions
            .Select((s, pos) => (Session: s, Pos: pos, Resume: GetSessionResumeIndex(pos)))
            .Where(x => !x.Session.IsDeprecated)
            .ToArray();
        if (activeSessions.Length == 0)
            return [.. PracticalLabs.OrderBy(l => l.SortOrder).ThenBy(l => l.Id, StringComparer.Ordinal)];

        var ordered = new List<PracticalLab>(PracticalLabs.Length);
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var session in activeSessions)
        {
            foreach (var lab in LabsAfterLesson(session.Resume))
            {
                if (seen.Add(lab.Id))
                    ordered.Add(lab);
            }
        }

        foreach (var lab in PracticalLabs.OrderBy(l => l.SortOrder).ThenBy(l => l.Id, StringComparer.Ordinal))
        {
            if (seen.Add(lab.Id))
                ordered.Add(lab);
        }

        return [.. ordered];
    }

    /// <summary>Returns 1-based canonical sequence number of a lab inside this chapter, or 0 if not found.</summary>
    public int GetLabSequenceNumber(string? labId)
    {
        if (string.IsNullOrWhiteSpace(labId))
            return 0;

        var ordered = OrderedPracticalLabs();
        for (var i = 0; i < ordered.Length; i++)
        {
            if (string.Equals(ordered[i].Id, labId, StringComparison.Ordinal))
                return i + 1;
        }
        return 0;
    }

    /// <summary>Returns the 1-based active lesson number after which this lab is scheduled.</summary>
    public int? PrimaryLinkedLessonNumber(PracticalLab lab)
    {
        if (Sessions is not { Length: > 0 })
            return null;

        var activeSessions = Sessions
            .Select((s, pos) => (Session: s, Pos: pos, Resume: GetSessionResumeIndex(pos)))
            .Where(x => !x.Session.IsDeprecated)
            .ToArray();
        if (activeSessions.Length == 0)
            return null;

        var activeResumeSet = activeSessions.Select(x => x.Resume).ToHashSet();
        var activeLinked = lab.LinkedLessonResumeIndices?
            .Where(activeResumeSet.Contains)
            .ToArray();

        var anchorResume = activeLinked is { Length: > 0 }
            ? activeLinked.MaxBy(GetSessionPosition)
            : activeSessions[^1].Resume;

        return ActiveSessionNumber(GetSessionPosition(anchorResume));
    }

    /// <summary>Returns labs scheduled immediately after the specified lesson resume index.</summary>
    public PracticalLab[] LabsAfterLesson(int lessonResumeIndex)
    {
        if (PracticalLabs is not { Length: > 0 } || Sessions is not { Length: > 0 }) return [];
        var activeSessions = Sessions
            .Select((s, pos) => (Session: s, Pos: pos, Resume: GetSessionResumeIndex(pos)))
            .Where(x => !x.Session.IsDeprecated)
            .ToArray();
        if (activeSessions.Length == 0) return [];
        var activeResumeSet = activeSessions.Select(x => x.Resume).ToHashSet();
        var lastResumeIndex = activeSessions[^1].Resume;
        return PracticalLabs
            .Where(lab =>
            {
                var activeLinked = lab.LinkedLessonResumeIndices?
                    .Where(activeResumeSet.Contains)
                    .ToArray();
                return activeLinked is { Length: > 0 }
                    ? activeLinked.Contains(lessonResumeIndex) &&
                      lessonResumeIndex == activeLinked.MaxBy(GetSessionPosition)
                    : lessonResumeIndex == lastResumeIndex;
            })
            .OrderBy(lab => lab.SortOrder)
            .ThenBy(lab => lab.Id, StringComparer.Ordinal)
            .ToArray();
    }

    public static string SubjectFor(string id)
    {
        if (id.StartsWith("DEV", StringComparison.Ordinal)) return DevFoundationsSubject;
        if (id.StartsWith("CSJ", StringComparison.Ordinal)) return CSharpCoreSubject;
        if (id.StartsWith("PGJ", StringComparison.Ordinal)) return PostgresSqlCoreSubject;
        if (id.StartsWith("EFJ", StringComparison.Ordinal)) return EfCoreDapperCoreSubject;
        if (id.StartsWith("RAJ", StringComparison.Ordinal)) return RestApiCoreSubject;
        if (id.StartsWith("DCT", StringComparison.Ordinal)) return DockerCicdTestingCoreSubject;
        if (id.StartsWith("ARC", StringComparison.Ordinal)) return ArchitectureDddCoreSubject;
        if (id.StartsWith("MSD", StringComparison.Ordinal)) return DistributedMicroservicesCoreSubject;
        if (id.StartsWith("OPS", StringComparison.Ordinal)) return CloudDevopsNosqlElectivesSubject;
        return CSharpCoreSubject;
    }

    public int GetSessionResumeIndex(int position) =>
        Sessions is { Length: > 0 } && position >= 0 && position < Sessions.Length
            ? Sessions[position].ResumeIndex ?? position
            : Math.Max(0, position);

    public int ActiveSessionCount() =>
        Sessions is { Length: > 0 } ? Sessions.Count(s => !s.IsDeprecated) : 0;

    public int ActiveSessionNumber(int position)
    {
        if (Sessions is not { Length: > 0 })
            return 1;

        var clamped = Math.Clamp(position, 0, Sessions.Length - 1);
        var number = 0;
        for (var i = 0; i <= clamped; i++)
        {
            if (!Sessions[i].IsDeprecated)
                number++;
        }

        return Math.Max(1, number);
    }

    public int? PreviousActiveSessionPosition(int position)
    {
        if (Sessions is not { Length: > 0 })
            return null;

        for (var i = Math.Min(position - 1, Sessions.Length - 1); i >= 0; i--)
        {
            if (!Sessions[i].IsDeprecated)
                return i;
        }

        return null;
    }

    public int? NextActiveSessionPosition(int position)
    {
        if (Sessions is not { Length: > 0 })
            return null;

        for (var i = Math.Max(position + 1, 0); i < Sessions.Length; i++)
        {
            if (!Sessions[i].IsDeprecated)
                return i;
        }

        return null;
    }

    public int GetSessionPosition(int resumeIndex)
    {
        if (Sessions is not { Length: > 0 })
            return 0;

        for (int position = 0; position < Sessions.Length; position++)
        {
            if (GetSessionResumeIndex(position) == resumeIndex)
                return position;
        }

        return Math.Clamp(resumeIndex, 0, Sessions.Length - 1);
    }
}
