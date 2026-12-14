namespace ILearn.Application.Learning;

public sealed record StudyDayStatus(
    DateOnly Date,
    bool IsCompleted,
    bool IsEmergency,
    int BudgetMinutes,
    int CompletedSteps,
    int LoggedMinutes,
    int LoggedSeconds,
    int ExtraCount,
    int ExtraXp,
    int PlannedSteps = 0,
    int CompletedPlannedSteps = 0);

public sealed record StudyMilestoneBadge(
    string Id,
    string Title,
    string Description,
    bool Earned,
    int Current,
    int Target);

public sealed record StudyProgressSummary(
    int CompletedDays,
    int CompletedSteps,
    int TodayCompletedSteps,
    bool TodayCompleted,
    int TodayExtraCount,
    int CurrentStreak,
    int LongestStreak,
    int RecentCompletedDays,
    int TotalExtraPractices,
    int ExtraDays,
    int TotalBonusXp,
    IReadOnlyList<StudyMilestoneBadge> Badges,
    StudyMilestoneBadge? NextBadge);

public sealed record StudyExtraRewardResult(
    bool Recorded,
    int XpAwarded,
    int TodayExtraCount,
    StudyMilestoneBadge? NewlyUnlockedBadge,
    string Message);
