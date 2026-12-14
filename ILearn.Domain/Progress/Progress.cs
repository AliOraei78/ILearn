namespace ILearn.Domain.Progress;

public sealed class Progress
{
    public const int CurrentVersion = 3;

    public long Revision { get; set; }
    public int Version { get; set; } = CurrentVersion;
    public StudyProgress Study { get; set; } = new();
}
