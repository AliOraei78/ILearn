namespace ILearn.Application.Learning;

/// <summary>Computes daily completion flags, credited time, and active session elapsed duration per date.</summary>
internal static class DayStatusCalculator
{
    public static StudyDayStatus Compute(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly date,
        DateOnly today,
        DateTimeOffset now)
    {
        var activePaths = progress.Settings?.Paths.ToHashSet(StringComparer.Ordinal);
        var day = progress.Days.GetValueOrDefault(date);
        var plannedSet = day?.Planned is { Count: > 0 } p ? p.ToHashSet(StringComparer.Ordinal) : null;

        var completedKeys = new HashSet<string>(StringComparer.Ordinal);
        var fullyCompletedKeys = new HashSet<string>(StringComparer.Ordinal);
        var creditedMinutesOnDate = 0;

        foreach (var (topicId, state) in progress.Topics)
        {
            var topic = planner.Find(topicId);
            var inActivePath = topic is null || activePaths is null || activePaths.Contains(topic.Path);
            foreach (var session in state.Sessions)
            {
                if (session.Date != date || !session.CountsTowardDailyBudget || !(session.Completed || session.CreditedMinutes > 0))
                    continue;
                var key = PrerequisiteGraph.SessionProgressKey(topicId, topic, session);
                if (date < today && !inActivePath && (plannedSet is null || !plannedSet.Contains(key)))
                    continue;
                completedKeys.Add(key);
                if (session.Completed)
                    fullyCompletedKeys.Add(key);
                creditedMinutesOnDate += session.CreditedMinutes;
            }
        }

        var completedSessions = completedKeys.Count;
        var fullyCompletedSessions = fullyCompletedKeys.Count;
        var loggedSeconds = progress.Topics.Values.Sum(t =>
            t.Sessions.Where(s => s.Date == date).Sum(s => s.Seconds) +
            (date == today && t.ActiveOn == date ? StudySessionEngine.Elapsed(t, now) : 0));

        var extraFreeCount = day?.ExtraPractices.Count(e => e.Kind == "free") ?? 0;
        var extraCount = day?.ExtraPractices.Count ?? 0;
        var extraXp = day?.ExtraPractices.Sum(e => e.Xp) ?? 0;

        var (budget, isEmergency, plannedSteps, completedPlannedSteps, isCompleted) =
            ResolveCompletionMetrics(progress, planner, day, date, today, completedSessions, fullyCompletedSessions, extraCount, creditedMinutesOnDate, completedKeys);

        return new(
            date,
            isCompleted,
            isEmergency,
            budget,
            completedSessions + extraFreeCount,
            loggedSeconds / 60,
            loggedSeconds,
            extraCount,
            extraXp,
            plannedSteps,
            completedPlannedSteps);
    }

    static (int Budget, bool IsEmergency, int PlannedSteps, int CompletedPlannedSteps, bool IsCompleted) ResolveCompletionMetrics(
        StudyProgress progress,
        StudyPlanner planner,
        StudyDay? day,
        DateOnly date,
        DateOnly today,
        int completedSessions,
        int fullyCompletedSessions,
        int extraCount,
        int creditedMinutesOnDate,
        HashSet<string> completedKeys)
    {
        var isEmergency = day?.EmergencyMode == true;
        if (progress.Settings is null)
            return (0, isEmergency, 0, 0, false);

        if (date == today)
        {
            var daily = planner.BuildDailyPlan(progress, date);
            var completed = daily.IsRestDay
                ? completedSessions >= 1 || extraCount > 0 || (day?.Completed == true)
                : daily.IsCompleted;
            return (daily.BudgetMinutes, daily.IsEmergency, daily.TotalPlannedCount, daily.CompletedPlannedCount, completed);
        }

        if (date > today)
            return (StudyScheduleSettings.Budget(progress, date), isEmergency, 0, 0, false);

        var budget = isEmergency
            ? (day!.EmergencyMinutes ?? StudyScheduleSettings.EffectiveEmergencyMinutes(progress.Settings))
            : day is not null
                ? day.PlannedMinutes
                : StudyScheduleSettings.Budget(progress, date);

        if (day is { Planned.Count: > 0 })
        {
            var plannedSteps = day.Planned.Count;
            var completedPlannedSteps = day.Planned.Count(completedKeys.Contains);
            var allPlannedCredited = completedPlannedSteps == plannedSteps &&
                                     (creditedMinutesOnDate >= budget || day.Planned.All(key =>
                                         progress.Topics.Any(pair =>
                                         {
                                             var topic = planner.Find(pair.Key);
                                             return pair.Value.Sessions.Any(s =>
                                                 s.Date == date && s.Completed && s.CountsTowardDailyBudget &&
                                                 PrerequisiteGraph.SessionProgressKey(pair.Key, topic, s) == key);
                                         })));
            var completed = budget <= 0
                ? completedSessions >= 1 || extraCount > 0 || day.Completed
                : day.Completed || (completedSessions >= 1 && allPlannedCredited);
            return (budget, isEmergency, plannedSteps, completedPlannedSteps, completed);
        }

        var fallbackCompleted = day is not null
            ? budget <= 0
                ? completedSessions >= 1 || extraCount > 0 || day.Completed
                : isEmergency
                    ? day.Completed || fullyCompletedSessions >= 1 || (completedSessions >= 1 && creditedMinutesOnDate >= budget)
                    : day.Completed
            : fullyCompletedSessions >= 1 || (budget > 0 && completedSessions >= 1 && creditedMinutesOnDate >= budget);

        return (budget, isEmergency, 0, 0, fallbackCompleted);
    }
}
