namespace ILearn.Application.Academy;

public record StudyWeek(int PlannedDays, int StudyDays, int Planned, int Completed, int Minutes, int Budget,
    int Assessments, int Passed, int Help, int Interrupted, int HardDays, int ComfortableDays);

public enum StudyTimeDecision { Accept, Keep, RemindLater, Disable }
public sealed record StudyTimeSuggestion(int Minutes, bool TodayOnly);

public sealed class StudyTime(int weeklyDays = 7, int growthPercent = 10, int cooldownDays = 7)
{
    public static StudyWeek Week(StudyProgress progress, DateOnly start, DateOnly end)
    {
        var emergencyDates = progress.Days
            .Where(x => x.Key >= start && x.Key < end && x.Value.EmergencyMode)
            .Select(x => x.Key)
            .ToHashSet();
        var days = progress.Days.Where(x => x.Key >= start && x.Key < end && !x.Value.EmergencyMode).Select(x => x.Value).ToArray();
        var sessions = progress.Topics.Values.SelectMany(topic => topic.Sessions)
            .Where(session => session.Date >= start && session.Date < end && !emergencyDates.Contains(session.Date)).ToArray();
        var attempts = progress.Topics.Values.SelectMany(topic => topic.Attempts)
            .Where(attempt => attempt.Date >= start && attempt.Date < end && !emergencyDates.Contains(attempt.Date)).ToArray();
        return new(days.Count(day => day.Planned.Count > 0), sessions.Where(s => s.Completed).Select(s => s.Date).Distinct().Count(),
            days.Sum(day => day.Planned.Count), sessions.Count(s => s.Completed), sessions.Sum(s => s.Seconds) / 60,
            days.Sum(day => day.PlannedMinutes), attempts.Length, attempts.Count(a => a.Passed),
            sessions.Sum(s => s.Help), sessions.Count(s => !s.Completed),
            days.Count(day => day.Feeling is StudyFeeling.Hard or StudyFeeling.Exhausted),
            days.Count(day => day.Feeling is StudyFeeling.Easy or StudyFeeling.Good));
    }

    public StudyTimeSuggestion? Suggest(StudyProgress progress, DateOnly date)
    {
        if (progress.Settings is not { Suggestions: true } settings || progress.SuggestAfter > date) return null;
        if (settings.WeekdayMinutes.Count == 7) return null;
        var recent = Week(progress, date.AddDays(-weeklyDays), date);
        var prior = Week(progress, date.AddDays(-2 * weeklyDays), date.AddDays(-weeklyDays));
        if (recent.HardDays >= 2 || (recent.Assessments >= 3 && recent.Passed * 2 < recent.Assessments) ||
            (recent.Interrupted >= 3 && recent.Interrupted > recent.Completed))
            return settings.DailyMinutes > 0 ? new(Math.Max(0, settings.DailyMinutes - Math.Max(1, settings.DailyMinutes / 4)), false) : null;

        if (!Stable(prior) || !Stable(recent) || settings.DailyMinutes == 0) return null;
        var highest = new[] { settings.DailyMinutes }.Concat(settings.WeekdayMinutes.Values).Max();
        if (highest >= 120 && settings.GrowthLimit is null) return null;
        var personalLimit = settings.GrowthLimit ?? 24 * 60;
        var step = Math.Clamp(settings.DailyMinutes * growthPercent / 100, 1, highest >= 120 ? 5 : 10);
        var proposed = Math.Min(personalLimit, settings.DailyMinutes + step);
        return proposed > settings.DailyMinutes ? new(proposed, false) : null;
    }

    public static StudyTimeSuggestion? LightenToday(StudyProgress progress, StudyPlanner planner, DateOnly date)
    {
        var daily = planner.BuildDailyPlan(progress, date);
        if (daily.IsRestDay || daily.IsCompleted) return null;
        var completedEstimated = daily.CompletedEstimatedMinutes;
        var proposed = Math.Max(completedEstimated, daily.BudgetMinutes / 2);
        return proposed < daily.BudgetMinutes ? new(proposed, true) : null;
    }

    public static StudyTimeSuggestion? LightenToday(StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        var budget = StudyPlanner.Budget(progress, date);
        var completedEstimated = progress.Topics.Values
            .SelectMany(t => t.Sessions)
            .Where(s => s.Date == date && s.Completed)
            .Sum(s => StudyPlanner.FallbackStageMinutes(s.Stage));
        return budget > completedEstimated ? new(Math.Max(completedEstimated, budget / 2), true) : null;
    }

    public void Decide(StudyProgress progress, DateOnly date, StudyTimeDecision decision, int? agreedMinutes = null)
    {
        if (progress.Settings is not { } settings) return;
        if (decision == StudyTimeDecision.Accept)
        {
            if (Suggest(progress, date) is not { } suggestion || suggestion.Minutes != agreedMinutes)
                throw new InvalidOperationException("پیشنهاد تغییر کرده است. مقدار تازه را بررسی کن.");
            settings.DailyMinutes = suggestion.Minutes;
        }
        if (decision == StudyTimeDecision.Disable) settings.Suggestions = false;
        progress.SuggestAfter = date.AddDays(decision == StudyTimeDecision.RemindLater ? 2 : cooldownDays);
    }

    static bool Stable(StudyWeek week) =>
        week.StudyDays >= 3 && week.StudyDays * 4 >= week.PlannedDays * 3 &&
        week.Completed * 4 >= week.Planned * 3 && week.Assessments > 0 &&
        week.Passed * 5 >= week.Assessments * 4 && week.HardDays == 0 && week.ComfortableDays > 0 &&
        week.Minutes * 2 >= week.Budget && week.Minutes <= week.Budget &&
        week.Interrupted * 3 <= week.Completed && week.Help <= week.Completed;
}
