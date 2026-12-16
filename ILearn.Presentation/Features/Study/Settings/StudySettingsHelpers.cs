using ILearn.Application.Curriculum;
using ILearn.Application.Learning;

namespace ILearn.Features.Study;

/// <summary>Pure helpers for formatting course readiness cards and cloning study settings.</summary>
static class StudySettingsHelpers
{
    public static StudySettings CloneSettings(StudySettings source) => new()
    {
        Paths = [.. source.Paths],
        DailyMinutes = source.DailyMinutes,
        WeekdayMinutes = new Dictionary<DayOfWeek, int>(source.WeekdayMinutes),
        GrowthLimit = source.GrowthLimit,
        Suggestions = source.Suggestions,
        EmergencyMinutes = source.EmergencyMinutes,
        PassThresholdPercent = source.PassThresholdPercent,
        ReviewMultiplier = source.ReviewMultiplier,
        ReviewMaxIntervalDays = source.ReviewMaxIntervalDays,
        Goal = source.Goal,
        LongTermGoal = source.LongTermGoal
    };

    public static string CourseStatusText(IAcademyCatalog content, CourseReadinessInfo? readiness, int total, int mastered)
    {
        var totalFa = PersianDates.ToPersianDigits(total);
        if (readiness is { AvailableChapters: 0, RequiredCourseIds.Count: > 0 } && mastered < total)
        {
            var req = string.Join(" و ", readiness.RequiredCourseIds.Select(content.CourseTitle));
            return $"{totalFa} فصل · نیازمند {req}";
        }
        if (mastered > 0 && mastered >= total) return $"{totalFa} فصل · کامل تسلط‌یافته ✓";
        if (mastered > 0) return $"{totalFa} فصل · {PersianDates.ToPersianDigits(mastered)} تسلط‌یافته";
        return $"{totalFa} فصل · آمادهٔ شروع";
    }

    public static IReadOnlyList<string> MissingPrerequisiteCourses(
        StudyPlanner? planner, StudyProgress? progress, string[] selectedPaths)
    {
        if (planner is null || progress is null || selectedPaths.Length == 0) return [];
        var infos = selectedPaths.Select(p => planner.CourseReadiness(p, progress)).ToArray();
        if (infos.Any(i => i.AvailableChapters > 0)) return [];
        return infos
            .SelectMany(i => i.RequiredCourseIds)
            .Distinct(StringComparer.Ordinal)
            .Where(req => !selectedPaths.Contains(req))
            .ToArray();
    }

    public static Course CourseInfo(IAcademyCatalog content, string id) =>
        content.Courses.FirstOrDefault(course => course.Id == id)
        ?? new(id, content.CourseTitle(id), content.CourseTitle(id), "");

    public static int LessonCount(IAcademyCatalog content, string pathId) =>
        content.Lessons.Count(lesson => lesson.Subject == pathId);

    public static int MasteredCount(IAcademyCatalog content, StudyProgress? progress, string pathId) =>
        progress is null
            ? 0
            : content.Lessons.Count(lesson =>
                lesson.Subject == pathId && progress.Topics.GetValueOrDefault(lesson.Id)?.Mastered == true);

    public static string FormatSummary(Course course, int count)
    {
        if (string.IsNullOrWhiteSpace(course.Summary)) return "";
        return course.Summary.StartsWith("واحد", StringComparison.Ordinal)
            ? $"{PersianDates.ToPersianDigits(count)} {course.Summary}"
            : course.Summary;
    }

    public static string CourseEmblem(Course course)
    {
        if (course.Id == Lesson.DevFoundationsSubject) return "DEV CORE";
        if (course.Id == Lesson.CSharpCoreSubject) return "C# CORE";
        if (course.Id == Lesson.RestApiCoreSubject) return "API CORE";
        return course.Title.Split(' ', StringSplitOptions.RemoveEmptyEntries).FirstOrDefault() ?? course.Id;
    }
}
