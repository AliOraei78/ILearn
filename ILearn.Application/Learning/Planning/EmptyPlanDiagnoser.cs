using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Explains why a daily plan has no actionable tasks and selects nearby chapters for display.</summary>
internal static class EmptyPlanDiagnoser
{
    public static StudyDayDiagnosis Diagnose(
        StudyPlanner planner,
        StudyProgress progress,
        DateOnly date,
        double suggestedMaximumMultiplier)
    {
        if (progress.Settings is not { } settings)
            return new(EmptyPlanReason.NotConfigured, 0, 0);

        var daily = planner.BuildDailyPlan(progress, date);
        var budget = daily.BudgetMinutes;
        var remaining = daily.RemainingBudgetMinutes;
        var candidates = CandidatePrioritizer.OrderCandidates(
            planner.Catalog,
            planner.CatalogOrder,
            planner.Graph,
            progress,
            date,
            suggestedMaximumMultiplier);

        if (daily.IsRestDay)
            return new(EmptyPlanReason.RestDay, budget, remaining, NextTask: candidates.FirstOrDefault());

        if (daily.RemainingSteps.Count > 0)
            return new(EmptyPlanReason.None, budget, remaining, NextTask: daily.RemainingSteps[0].Task);

        if (daily.IsCompleted)
            return new(EmptyPlanReason.DailyLessonsCompleted, budget, remaining, NextTask: candidates.FirstOrDefault());

        if (candidates.Count > 0)
            return new(EmptyPlanReason.NextTaskExceedsBudget, budget, remaining, NextTask: candidates[0]);

        var blocked = settings.Paths
            .Select(path => planner.CourseReadiness(path, progress))
            .Where(info => info.AvailableChapters == 0 && info.FirstBlockedChapter is not null)
            .ToArray();

        if (blocked.Length > 0)
            return new(EmptyPlanReason.BlockedByPrerequisites, budget, remaining, BlockedCourses: blocked);

        var nextReview = settings.Paths
            .SelectMany(path => planner.Catalog.Where(topic => topic.Path == path))
            .Select(topic => (Topic: topic, Date: progress.Topics.GetValueOrDefault(topic.Id)?.ReviewOn))
            .Where(item => item.Date is { } due && due > date)
            .OrderBy(item => item.Date!.Value)
            .FirstOrDefault();

        if (nextReview.Date is { } upcoming)
            return new(EmptyPlanReason.AllMasteredWaitingReview, budget, remaining,
                NextReviewDate: upcoming, NextReviewTopic: nextReview.Topic);

        return new(EmptyPlanReason.AllCompleted, budget, remaining);
    }

    public static IReadOnlyList<StudyTopic> ChaptersNear(
        StudyPlanner planner,
        StudyProgress progress,
        StudyTopic? focus,
        int count)
    {
        var path = focus?.Path ?? progress.Settings?.Paths.FirstOrDefault();
        if (string.IsNullOrWhiteSpace(path)) return [];
        var chapters = planner.Catalog.Where(topic => topic.Path == path).ToArray();
        if (chapters.Length == 0) return [];

        int position;
        if (focus is not null)
        {
            position = Array.FindIndex(chapters, topic => topic.Id == focus.Id);
        }
        else
        {
            position = Array.FindIndex(chapters, topic => progress.Topics.GetValueOrDefault(topic.Id)?.Open == true);
            if (position < 0)
                position = Array.FindIndex(chapters, topic =>
                    progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true && planner.Unlocked(topic, progress));
            if (position < 0)
                position = Array.FindIndex(chapters, topic =>
                    progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true);
            if (position < 0)
                position = chapters.Length - 1;
        }

        var start = Math.Clamp(position - 1, 0, Math.Max(0, chapters.Length - count));
        return chapters.Skip(start).Take(count).ToArray();
    }
}
