namespace ILearn.Application.Academy;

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

public static class StudyTracker
{
    public const int OfficialExtraXp = 15;
    public const int FreeExtraXp = 10;

    public static bool CanAwardExtra(StudyProgress progress, StudyPlanner planner, DateOnly today, DateTimeOffset now) =>
        progress.Settings is not null &&
        (StudyPlanner.Budget(progress, today) <= 0 || DayStatus(progress, planner, today, today, now).IsCompleted);

    public static void SyncDayCompletion(StudyProgress progress, StudyPlanner planner, DateOnly date, DateOnly today, DateTimeOffset now)
    {
        if (progress.Settings is null) return;
        if (date == today)
        {
            planner.SyncDayPlan(progress, date);
            return;
        }
        StudyPlanner.Day(progress, date).Completed = DayStatus(progress, planner, date, today, now).IsCompleted;
    }

    public static StudyDayStatus DayStatus(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly date,
        DateOnly today,
        DateTimeOffset now)
    {
        var completedSessions = progress.Topics.Values.Sum(t => t.Sessions.Count(s => s.Date == date && s.Completed));
        var loggedSeconds = progress.Topics.Values.Sum(t =>
            t.Sessions.Where(s => s.Date == date).Sum(s => s.Seconds) +
            (date == today && t.ActiveOn == date ? StudySessionEngine.Elapsed(t, now) : 0));

        var day = progress.Days.GetValueOrDefault(date);
        var extraFreeCount = day?.ExtraPractices.Count(e => e.Kind == "free") ?? 0;
        var extraCount = day?.ExtraPractices.Count ?? 0;
        var extraXp = day?.ExtraPractices.Sum(e => e.Xp) ?? 0;
        var isEmergency = day?.EmergencyMode == true;

        int budget;
        int plannedSteps = 0;
        int completedPlannedSteps = 0;
        bool isCompleted;

        if (progress.Settings is null)
        {
            budget = 0;
            isCompleted = false;
        }
        else if (date == today)
        {
            var daily = planner.BuildDailyPlan(progress, date);
            budget = daily.BudgetMinutes;
            isEmergency = daily.IsEmergency;
            plannedSteps = daily.TotalPlannedCount;
            completedPlannedSteps = daily.CompletedPlannedCount;
            isCompleted = daily.IsRestDay
                ? completedSessions >= 1 || extraCount > 0 || (day?.Completed == true)
                : daily.IsCompleted;
        }
        else if (date < today)
        {
            budget = isEmergency
                ? (day!.EmergencyMinutes ?? StudyPlanner.EffectiveEmergencyMinutes(progress.Settings))
                : day is not null
                    ? day.PlannedMinutes
                    : StudyPlanner.Budget(progress, date);

            var completedKeys = progress.Topics
                .SelectMany(pair =>
                {
                    var topic = planner.Find(pair.Key);
                    return pair.Value.Sessions
                        .Where(s => s.Date == date && s.Completed)
                        .Select(s =>
                        {
                            var resume = s.Stage == StudyStage.Lesson
                                ? (s.LessonResumeIndex ?? (topic is not null
                                    ? topic.Source.GetSessionResumeIndex(Math.Clamp(s.LessonPosition, 0, topic.Source.Sessions.Length - 1))
                                    : s.LessonPosition))
                                : 0;
                            return StudyTask.ProgressKey(pair.Key, s.Stage, resume);
                        });
                })
                .ToHashSet(StringComparer.Ordinal);

            if (day is { Planned.Count: > 0 })
            {
                plannedSteps = day.Planned.Count;
                completedPlannedSteps = day.Planned.Count(completedKeys.Contains);
                var allPlannedDone = completedPlannedSteps == plannedSteps;
                isCompleted = budget <= 0
                    ? completedSessions >= 1 || extraCount > 0 || day.Completed
                    : day.Completed || (completedSessions >= 1 && allPlannedDone);
            }
            else if (day is not null)
            {
                isCompleted = budget <= 0
                    ? completedSessions >= 1 || extraCount > 0 || day.Completed
                    : isEmergency
                        ? day.Completed || completedSessions >= 1
                        : day.Completed;
            }
            else
            {
                isCompleted = completedSessions >= 1;
            }
        }
        else
        {
            budget = StudyPlanner.Budget(progress, date);
            isCompleted = false;
        }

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
        var (currentStreak, longestStreak) = ComputeStreaks(completedDates, completedSet, today);
        var recentCompletedDays = Enumerable.Range(0, 7).Count(offset => completedSet.Contains(today.AddDays(-offset)));

        var totalSteps = progress.Topics.Values.Sum(t => t.Sessions.Count(s => s.Completed))
            + progress.Days.Values.Sum(d => d.ExtraPractices.Count(e => e.Kind == "free"));

        var todayStatus = statuses[today];
        var totalExtra = progress.Days.Values.Sum(d => d.ExtraPractices.Count);
        var extraDays = progress.Days.Values.Count(d => d.ExtraPractices.Count > 0);
        var totalBonusXp = TotalBonusXp(progress);

        var badges = BuildBadges(totalExtra, extraDays, longestStreak);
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
        progress.Days.Values.Sum(day => day.ExtraPractices.Sum(e => e.Xp));

    public static int TotalStudyXp(StudyProgress progress)
    {
        var xp = 0;
        foreach (var state in progress.Topics.Values)
        {
            xp += state.GuidedResponses.Count(kv => kv.Value.Checked) * 5;
            if (state.Mastered) xp += 25;
            var passedScenarios = state.InterviewAttempts
                .Where(a => a.Passed)
                .Select(a => a.ScenarioIndex)
                .Distinct();
            foreach (var idx in passedScenarios)
                xp += idx == 0 ? 20 : 15;
        }
        return xp;
    }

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

    public static StudyExtraRewardResult RecordFreeExtra(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly today,
        DateTimeOffset now,
        StudyTopic topic,
        StudyFreeMode mode,
        int variantIndex)
    {
        if (!CanAwardExtra(progress, planner, today, now))
            return new(false, 0, progress.Days.GetValueOrDefault(today)?.ExtraPractices.Count ?? 0, null, "");

        var key = $"free/{topic.Id}/{mode}/{variantIndex}";
        return RecordExtra(progress, planner, today, now, new(key, "free", topic.Id, topic.Title, FreeExtraXp));
    }

    static StudyExtraRewardResult RecordExtra(
        StudyProgress progress,
        StudyPlanner planner,
        DateOnly today,
        DateTimeOffset now,
        StudyExtraRecord record)
    {
        var day = StudyPlanner.Day(progress, today);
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

    static (int Current, int Longest) ComputeStreaks(DateOnly[] completedDates, HashSet<DateOnly> completedSet, DateOnly today)
    {
        var current = 0;
        var cursor = completedSet.Contains(today) ? today : today.AddDays(-1);
        while (completedSet.Contains(cursor))
        {
            current++;
            cursor = cursor.AddDays(-1);
        }

        var longest = 0;
        var run = 0;
        DateOnly? prev = null;
        foreach (var date in completedDates)
        {
            run = prev is { } p && date == p.AddDays(1) ? run + 1 : 1;
            if (run > longest) longest = run;
            prev = date;
        }

        return (current, longest);
    }

    static IReadOnlyList<StudyMilestoneBadge> BuildBadges(int totalExtra, int extraDays, int longestStreak) =>
    [
        new("first-extra", "فراتر از برنامه", "اولین تمرین مازاد روزانه را با موفقیت انجام دادی.", totalExtra >= 1, Math.Min(totalExtra, 1), 1),
        new("five-extra", "پرانرژی کارگاه", "۵ تمرین مازاد فراتر از برنامهٔ روزانه ثبت کردی.", totalExtra >= 5, Math.Min(totalExtra, 5), 5),
        new("three-extra-days", "پشتکار پیوسته", "در ۳ روز مختلف تمرین مازاد انجام دادی.", extraDays >= 3, Math.Min(extraDays, 3), 3),
        new("fifteen-extra", "پیشگام یادگیری", "۱۵ تمرین مازاد باکیفیت را پشت سر گذاشتی.", totalExtra >= 15, Math.Min(totalExtra, 15), 15),
        new("streak-7", "یک هفته استمرار", "۷ روز پیاپی برنامهٔ روزانه‌ات را تیک زدی.", longestStreak >= 7, Math.Min(longestStreak, 7), 7),
        new("thirty-extra", "استاد پشتکار", "۳۰ تمرین مازاد فراتر از برنامه ثبت کردی.", totalExtra >= 30, Math.Min(totalExtra, 30), 30)
    ];
}
