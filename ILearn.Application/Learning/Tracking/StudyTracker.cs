using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Facade aggregating daily progress summaries, streaks, extra rewards, and XP calculations.</summary>
public static class StudyTracker
{
    public const int OfficialExtraXp = 15;

    public static bool CanAwardExtra(StudyProgress progress, StudyPlanner planner, DateOnly today, DateTimeOffset now) =>
        progress.Settings is not null &&
        (StudyScheduleSettings.Budget(progress, today) <= 0 || DayStatus(progress, planner, today, today, now).IsCompleted);

    public static void SyncDayCompletion(StudyProgress progress, StudyPlanner planner, DateOnly date, DateOnly today, DateTimeOffset now)
    {
        if (progress.Settings is null) return;
        if (date == today)
        {
            planner.SyncDayPlan(progress, date);
            return;
        }
        StudyScheduleSettings.Day(progress, date).Completed = DayStatus(progress, planner, date, today, now).IsCompleted;
    }

    public static StudyDayStatus DayStatus(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly date,
        DateOnly today,
        DateTimeOffset now) =>
        DayStatusCalculator.Compute(progress, planner, date, today, now);

    public static StudyProgressSummary Summarize(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly today,
        DateTimeOffset now)
    {
        var candidateDates = progress.Days.Keys
            .Concat(progress.Topics.Values.SelectMany(t => t.Sessions.Select(s => s.Date)))
            .Append(today)
            .Where(date => date <= today)
            .Distinct()
            .Order()
            .ToArray();

        var statuses = candidateDates
            .ToDictionary(date => date, date => DayStatus(progress, planner, date, today, now));

        var completedDates = statuses.Values
            .Where(s => s.IsCompleted)
            .Select(s => s.Date)
            .Order()
            .ToArray();

        var completedSet = completedDates.ToHashSet();
        var (currentStreak, longestStreak) = StreakAndBadgeCalculator.ComputeStreaks(completedDates, completedSet, today);
        var recentCompletedDays = Enumerable.Range(0, 7).Count(offset => completedSet.Contains(today.AddDays(-offset)));

        var totalSteps = progress.Topics
            .SelectMany(pair =>
            {
                var topic = planner.Find(pair.Key);
                return pair.Value.Sessions
                    .Where(s => s.Completed || s.CreditedMinutes > 0)
                    .Select(s => (s.Date, Key: PrerequisiteGraph.SessionProgressKey(pair.Key, topic, s)));
            })
            .Distinct()
            .Count()
            + progress.Days.Values.Sum(d => d.ExtraPractices.Count(e => e.Kind == "free"));

        var todayStatus = statuses[today];
        var totalExtra = progress.Days.Values.Sum(d => d.ExtraPractices.Count);
        var extraDays = progress.Days.Values.Count(d => d.ExtraPractices.Count > 0);
        var totalBonusXp = TotalBonusXp(progress);

        var badges = StreakAndBadgeCalculator.BuildBadges(totalExtra, extraDays, longestStreak);
        var nextBadge = badges.FirstOrDefault(b => !b.Earned);

        return new(
            completedDates.Length,
            totalSteps,
            todayStatus.CompletedSteps,
            todayStatus.IsCompleted,
            todayStatus.ExtraCount,
            currentStreak,
            longestStreak,
            recentCompletedDays,
            totalExtra,
            extraDays,
            totalBonusXp,
            badges,
            nextBadge);
    }

    public static int TotalBonusXp(StudyProgress progress) =>
        ExperienceCalculator.TotalBonusXp(progress);

    public static int TotalStudyXp(StudyProgress progress, IAcademyCatalog? catalog = null) =>
        ExperienceCalculator.TotalStudyXp(progress, catalog);

    public static StudyExtraRewardResult RecordOfficialExtra(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly today,
        DateTimeOffset now,
        StudyTopic topic,
        StudyStage stage)
    {
        var completedTodayCount = progress.Topics.Values.Sum(t => t.Sessions.Count(s => s.Date == today && s.Completed));
        var key = $"official/{topic.Id}/{stage}/{Math.Max(1, completedTodayCount)}";
        return RecordExtra(progress, planner, today, now, new(key, "official", topic.Id, topic.Title, OfficialExtraXp));
    }

    static StudyExtraRewardResult RecordExtra(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly today,
        DateTimeOffset now,
        StudyExtraRecord record)
    {
        var day = StudyScheduleSettings.Day(progress, today);
        if (day.ExtraPractices.Any(existing => string.Equals(existing.Key, record.Key, StringComparison.Ordinal)))
            return new(false, 0, day.ExtraPractices.Count, null, "");

        var previouslyEarned = Summarize(progress, planner, today, now).Badges
            .Where(b => b.Earned)
            .Select(b => b.Id)
            .ToHashSet(StringComparer.Ordinal);

        day.ExtraPractices.Add(record);

        var after = Summarize(progress, planner, today, now);
        var unlocked = after.Badges.FirstOrDefault(b => b.Earned && !previouslyEarned.Contains(b.Id));
        var xpText = $"\u2066+{PersianDates.ToPersianDigits(record.Xp)}\u2069";
        var message = unlocked is null
            ? $"آفرین! امروز فراتر از برنامهٔ روزانه‌ات تلاش کردی ({xpText} امتیاز تشویقی · {PersianDates.ToPersianDigits(day.ExtraPractices.Count)} تمرین مازاد امروز)."
            : $"آفرین! فراتر از برنامه پیش رفتی ({xpText} امتیاز تشویقی) و نشان «{unlocked.Title}» باز شد!";

        return new(true, record.Xp, day.ExtraPractices.Count, unlocked, message);
    }
}
