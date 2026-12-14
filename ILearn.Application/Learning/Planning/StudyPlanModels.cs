using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

public sealed record StudyTask(
    StudyTopic Topic,
    StudyStage Stage,
    int Minutes,
    int SuggestedMaximum,
    int LessonPosition = 0,
    string? LabId = null,
    bool IsPartialLabBlock = false,
    int TotalRemainingMinutes = 0)
{
    public string Key => ProgressKey(Topic.Id, Stage, Stage == StudyStage.Lesson
        ? Topic.Source.GetSessionResumeIndex(LessonPosition)
        : LessonPosition, LabId);

    public static string ProgressKey(string id, StudyStage stage, int position, string? labId = null) =>
        stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(labId)
            ? $"{id}/{stage}/{labId}"
            : stage == StudyStage.Lesson && position > 0
                ? $"{id}/{stage}/{position}"
                : $"{id}/{stage}";
}

public sealed record StudyPlannedStep(StudyTask Task, bool ActionableNow, string Reason);

public sealed record StudyCompletedStep(
    string Key,
    StudyTopic? Topic,
    StudyStage Stage,
    int LessonPosition,
    int EstimatedMinutes,
    int LoggedSeconds,
    string Title,
    bool IsPartial = false,
    string? LabId = null);

public sealed record StudyDailyPlan(
    DateOnly Date,
    int BudgetMinutes,
    bool IsEmergency,
    IReadOnlyList<StudyCompletedStep> CompletedSteps,
    IReadOnlyList<StudyPlannedStep> RemainingSteps,
    int ExtraOfficialStepsCount,
    int TotalCreditedMinutes = 0)
{
    public int CompletedPlannedCount => CompletedSteps.Count;
    public int RemainingCount => RemainingSteps.Count;
    public int TotalPlannedCount => CompletedSteps.Count + RemainingSteps.Count;
    public int CompletedEstimatedMinutes => CompletedSteps.Sum(s => s.EstimatedMinutes);
    public int RemainingEstimatedMinutes => RemainingSteps.Sum(s => s.Task.Minutes);
    public int TotalEstimatedMinutes => CompletedEstimatedMinutes + RemainingEstimatedMinutes;
    public int EffectiveCreditedMinutes => Math.Max(TotalCreditedMinutes, CompletedEstimatedMinutes);
    public int RemainingBudgetMinutes => Math.Max(0, BudgetMinutes - EffectiveCreditedMinutes);
    public bool IsRestDay => BudgetMinutes <= 0;
    public bool IsCompleted =>
        !IsRestDay &&
        CompletedPlannedCount >= 1 &&
        RemainingCount == 0 &&
        (CompletedSteps.Any(s => !s.IsPartial) || EffectiveCreditedMinutes >= BudgetMinutes);
}

public sealed record CourseReadinessInfo(
    string CourseId,
    int TotalChapters,
    int MasteredChapters,
    int UnlockedChapters,
    int AvailableChapters,
    IReadOnlyList<string> RequiredCourseIds,
    StudyTopic? FirstBlockedChapter,
    IReadOnlyList<StudyTopic> BlockingPrerequisites,
    IReadOnlyList<StudyTopic> RootPrerequisites);

public enum EmptyPlanReason
{
    None,
    NotConfigured,
    RestDay,
    BudgetExhausted,
    DailyLessonsCompleted,
    NextTaskExceedsBudget,
    BlockedByPrerequisites,
    AllMasteredWaitingReview,
    AllCompleted
}

public sealed record StudyDayDiagnosis(
    EmptyPlanReason Reason,
    int BudgetMinutes,
    int RemainingMinutes,
    StudyTask? NextTask = null,
    IReadOnlyList<CourseReadinessInfo>? BlockedCourses = null,
    DateOnly? NextReviewDate = null,
    StudyTopic? NextReviewTopic = null);
