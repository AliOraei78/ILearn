namespace ILearn.Application.Learning;

/// <summary>Computes daily study streaks and unlocks consistency/extra-practice milestone badges.</summary>
internal static class StreakAndBadgeCalculator
{
    public static (int Current, int Longest) ComputeStreaks(DateOnly[] completedDates, HashSet<DateOnly> completedSet, DateOnly today)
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

    public static IReadOnlyList<StudyMilestoneBadge> BuildBadges(int totalExtra, int extraDays, int longestStreak) =>
    [
        new("first-extra", "فراتر از برنامه", "اولین تمرین مازاد روزانه را با موفقیت انجام دادی.", totalExtra >= 1, Math.Min(totalExtra, 1), 1),
        new("five-extra", "پرانرژی کارگاه", "۵ تمرین مازاد فراتر از برنامهٔ روزانه ثبت کردی.", totalExtra >= 5, Math.Min(totalExtra, 5), 5),
        new("three-extra-days", "پشتکار پیوسته", "در ۳ روز مختلف تمرین مازاد انجام دادی.", extraDays >= 3, Math.Min(extraDays, 3), 3),
        new("fifteen-extra", "پیشگام یادگیری", "۱۵ تمرین مازاد باکیفیت را پشت سر گذاشتی.", totalExtra >= 15, Math.Min(totalExtra, 15), 15),
        new("streak-7", "یک هفته استمرار", "۷ روز پیاپی برنامهٔ روزانه‌ات را تیک زدی.", longestStreak >= 7, Math.Min(longestStreak, 7), 7),
        new("thirty-extra", "استاد پشتکار", "۳۰ تمرین مازاد فراتر از برنامه ثبت کردی.", totalExtra >= 30, Math.Min(totalExtra, 30), 30)
    ];
}
