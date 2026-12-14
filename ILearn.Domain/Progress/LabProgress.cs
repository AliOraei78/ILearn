using System.Text.Json.Serialization;

namespace ILearn.Domain.Progress;

[JsonConverter(typeof(JsonStringEnumConverter))]
public enum LabProgressStatus
{
    NotStarted,
    InProgress,
    Completed,
    Skipped
}

/// <summary>Step-by-step PRIMM checkpoint state for resume across sessions or tight daily budgets.</summary>
public sealed class UserLabProgress
{
    public string ChapterId { get; set; } = "";
    public string LabId { get; set; } = "";
    public LabProgressStatus Status { get; set; } = LabProgressStatus.NotStarted;
    public int CurrentStep { get; set; }
    public string PredictAnswer { get; set; } = "";
    public List<string> CompletedCheckpoints { get; set; } = [];
    public int SpentSeconds { get; set; }
    public int RemainingEstimatedMinutes { get; set; }
    public string ReadmeLogDraft { get; set; } = "";
    public DateTimeOffset? StartedAt { get; set; }
    public DateTimeOffset? CompletedAt { get; set; }
    public DateTimeOffset UpdatedAt { get; set; } = DateTimeOffset.UtcNow;
    public bool CompletedOnce { get; set; }
}
