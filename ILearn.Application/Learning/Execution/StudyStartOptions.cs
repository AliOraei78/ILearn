namespace ILearn.Application.Learning;

public enum StudyBlockedReason { DailyBudgetComplete, RestDay }

public sealed class StudyStartBlockedException(StudyBlockedReason reason, string message) : InvalidOperationException(message)
{
    public StudyBlockedReason Reason { get; } = reason;
}

public sealed record StudyStartOptions(
    bool AllowOutsideBudget = false,
    bool AllowOutsideActivePaths = false,
    int? LessonPosition = null,
    string? LabId = null,
    bool TestOut = false);
