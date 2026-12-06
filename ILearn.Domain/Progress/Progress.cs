namespace ILearn.Domain.Progress;

public sealed class Progress
{
    public long Revision { get; set; }
    public int Version { get; set; } = 2;
    public StudyProgress Study { get; set; } = new();
}
