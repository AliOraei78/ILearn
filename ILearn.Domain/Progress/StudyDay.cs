namespace ILearn.Domain.Progress;

public sealed class StudyDay
{
    public int PlannedMinutes { get; set; }
    public List<string> Planned { get; set; } = [];
    public StudyFeeling? Feeling { get; set; }
    public bool EmergencyMode { get; set; }
    public int? EmergencyMinutes { get; set; }
    public bool Completed { get; set; }
    public List<StudyExtraRecord> ExtraPractices { get; set; } = [];
}

public sealed record StudyExtraRecord(string Key, string Kind, string TopicId, string Title, int Xp);
