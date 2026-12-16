using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Manages learner schedule settings, daily/emergency time budgets, pass thresholds, and unknown-content pruning.</summary>
public static class StudyScheduleSettings
{
    public const int DefaultEmergencyMinutes = 10;
    public const int MinEmergencyMinutes = 1;
    public const int MaxEmergencyMinutes = 120;
    public const int MinPassThresholdPercent = 50;
    public const int MaxPassThresholdPercent = 100;
    public const double DefaultReviewMultiplier = 2.0;
    public const double MinReviewMultiplier = 1.3;
    public const double MaxReviewMultiplier = 3.0;
    public const int DefaultReviewMaxIntervalDays = 90;
    public const int MinReviewMaxIntervalDays = 14;
    public const int MaxReviewMaxIntervalDays = 180;

    public static int EffectivePassThreshold(StudySettings? settings) =>
        settings is { PassThresholdPercent: >= MinPassThresholdPercent and <= MaxPassThresholdPercent }
            ? settings.PassThresholdPercent
            : InterviewEvaluationResult.DefaultPassScore;

    public static double EffectiveReviewMultiplier(StudySettings? settings) =>
        settings is not null &&
        !double.IsNaN(settings.ReviewMultiplier) &&
        !double.IsInfinity(settings.ReviewMultiplier) &&
        settings.ReviewMultiplier is >= MinReviewMultiplier and <= MaxReviewMultiplier
            ? settings.ReviewMultiplier
            : DefaultReviewMultiplier;

    public static int EffectiveReviewMaxIntervalDays(StudySettings? settings) =>
        settings is { ReviewMaxIntervalDays: >= MinReviewMaxIntervalDays and <= MaxReviewMaxIntervalDays }
            ? settings.ReviewMaxIntervalDays
            : DefaultReviewMaxIntervalDays;

    public static ReviewScheduleOptions CreateReviewOptions(StudySettings? settings) =>
        new(
            InitialIntervalDays: 3,
            MinIntervalDays: 1,
            MaxIntervalDays: EffectiveReviewMaxIntervalDays(settings),
            Multiplier: EffectiveReviewMultiplier(settings));

    public static int EffectiveEmergencyMinutes(StudySettings? settings) =>
        settings is { EmergencyMinutes: >= MinEmergencyMinutes and <= MaxEmergencyMinutes }
            ? settings.EmergencyMinutes
            : DefaultEmergencyMinutes;

    public static bool IsEmergencyActive(StudyProgress progress, DateOnly date) =>
        progress.Days.GetValueOrDefault(date)?.EmergencyMode == true;

    public static int BaseBudget(StudySettings settings, DayOfWeek day) =>
        settings.WeekdayMinutes.GetValueOrDefault(day, settings.DailyMinutes);

    public static int Budget(StudyProgress progress, DateOnly date)
    {
        if (progress.Settings is not { } settings) return 0;
        if (progress.Days.TryGetValue(date, out var day) && day.EmergencyMode)
            return day.EmergencyMinutes is >= MinEmergencyMinutes and <= MaxEmergencyMinutes
                ? day.EmergencyMinutes.Value
                : EffectiveEmergencyMinutes(settings);
        return progress.Overrides.GetValueOrDefault(date, BaseBudget(settings, date.DayOfWeek));
    }

    public static int FallbackStageMinutes(StudyStage stage) => stage switch
    {
        StudyStage.ChapterBriefing => 7,
        StudyStage.Lesson => 4,
        StudyStage.PracticalLab => 15,
        StudyStage.Practice or StudyStage.Recovery => 3,
        _ => 2
    };

    public static void Configure(
        StudyProgress progress,
        StudySettings settings,
        IReadOnlyList<StudyTopic> catalog,
        int pathLimit = 4)
    {
        if (settings.Paths.Length == 0 || settings.Paths.Length > pathLimit ||
            settings.Paths.Distinct().Count() != settings.Paths.Length ||
            settings.Paths.Any(path => !catalog.Any(topic => topic.Path == path)))
            throw new ArgumentException("مسیرهای یادگیری معتبر را به‌ترتیب اولویت انتخاب کن.");
        ValidateMinutes(settings.DailyMinutes);
        if (settings.EmergencyMinutes == 0) settings.EmergencyMinutes = DefaultEmergencyMinutes;
        ValidateEmergencyMinutes(settings.EmergencyMinutes);
        if (settings.PassThresholdPercent == 0) settings.PassThresholdPercent = InterviewEvaluationResult.DefaultPassScore;
        if (settings.PassThresholdPercent is < MinPassThresholdPercent or > MaxPassThresholdPercent)
            throw new ArgumentException("حد نصاب قبولی باید بین ۵۰ تا ۱۰۰ درصد باشد.");
        if (settings.ReviewMultiplier == 0) settings.ReviewMultiplier = DefaultReviewMultiplier;
        if (double.IsNaN(settings.ReviewMultiplier) || double.IsInfinity(settings.ReviewMultiplier) ||
            settings.ReviewMultiplier is < MinReviewMultiplier or > MaxReviewMultiplier)
            throw new ArgumentException("ضریب فاصلهٔ مرور باید بین ۱٫۳ تا ۳ باشد.");
        if (settings.ReviewMaxIntervalDays == 0) settings.ReviewMaxIntervalDays = DefaultReviewMaxIntervalDays;
        if (settings.ReviewMaxIntervalDays is < MinReviewMaxIntervalDays or > MaxReviewMaxIntervalDays)
            throw new ArgumentException("سقف فاصلهٔ مرور باید بین ۱۴ تا ۱۸۰ روز باشد.");
        if (settings.GrowthLimit is { } limit) ValidateMinutes(limit);
        foreach (var minutes in settings.WeekdayMinutes.Values) ValidateMinutes(minutes);
        if (settings.Goal.Length > 250 || settings.LongTermGoal.Length > 250)
            throw new ArgumentException("برای هر هدف حداکثر ۲۵۰ نویسه بنویس.");
        progress.Settings = settings;
    }

    public static bool PruneUnknownContent(
        StudyProgress study,
        IReadOnlyList<string> validPaths,
        IReadOnlySet<string> validTopicIds)
    {
        if (study.Settings is not { } settings || validPaths.Count == 0)
            return false;

        var validPathSet = validPaths.ToHashSet(StringComparer.Ordinal);
        var keptPaths = settings.Paths.Where(validPathSet.Contains).Distinct(StringComparer.Ordinal).ToArray();
        var unknownTopics = study.Topics.Keys.Where(id => !validTopicIds.Contains(id)).ToArray();
        var unknownLabs = study.LabProgress
            .Where(kv => !kv.Value.CompletedOnce && !string.IsNullOrWhiteSpace(kv.Value.ChapterId) && !validTopicIds.Contains(kv.Value.ChapterId))
            .Select(kv => kv.Key)
            .ToArray();
        var removedAttempts = study.AssessmentAttempts.RemoveAll(a => !validTopicIds.Contains(a.ChapterId));

        if (keptPaths.Length == settings.Paths.Length && keptPaths.Length > 0 &&
            unknownTopics.Length == 0 && unknownLabs.Length == 0 && removedAttempts == 0)
            return false;

        if (keptPaths.Length != settings.Paths.Length || keptPaths.Length == 0)
            settings.Paths = keptPaths.Length > 0 ? keptPaths : [validPaths[0]];

        foreach (var topicId in unknownTopics)
            study.Topics.Remove(topicId);

        foreach (var labId in unknownLabs)
            study.LabProgress.Remove(labId);

        if (unknownTopics.Length > 0)
        {
            var validDates = study.Topics.Values
                .SelectMany(state => state.Sessions.Select(session => session.Date))
                .ToHashSet();
            foreach (var date in study.Days.Keys.Where(d => !validDates.Contains(d)).ToArray())
                study.Days.Remove(date);
            if (validDates.Count == 0)
                study.Overrides.Clear();
        }

        return true;
    }

    public static void ActivateEmergency(StudyProgress progress, DateOnly date, int? customMinutes = null)
    {
        if (progress.Settings is null)
            throw new InvalidOperationException("ابتدا برنامهٔ یادگیری را تنظیم کن.");
        if (customMinutes is { } custom)
        {
            ValidateEmergencyMinutes(custom);
            progress.Settings.EmergencyMinutes = custom;
        }
        var minutes = EffectiveEmergencyMinutes(progress.Settings);
        var day = Day(progress, date);
        day.EmergencyMode = true;
        day.EmergencyMinutes = minutes;
        progress.Overrides.Remove(date);
    }

    public static void DeactivateEmergency(StudyProgress progress, DateOnly date)
    {
        if (progress.Days.TryGetValue(date, out var day))
        {
            day.EmergencyMode = false;
            day.EmergencyMinutes = null;
            day.Completed = false;
        }
        progress.Overrides.Remove(date);
    }

    public static void SetEmergencyMinutes(StudyProgress progress, DateOnly date, int minutes)
    {
        ValidateEmergencyMinutes(minutes);
        if (progress.Settings is { } settings)
            settings.EmergencyMinutes = minutes;
        if (progress.Days.TryGetValue(date, out var day) && day.EmergencyMode)
        {
            day.EmergencyMinutes = minutes;
            day.Completed = false;
        }
    }

    public static void Override(StudyProgress progress, DateOnly date, int? minutes)
    {
        if (progress.Days.TryGetValue(date, out var day))
        {
            day.EmergencyMode = false;
            day.EmergencyMinutes = null;
            day.Completed = false;
        }
        if (minutes is null) progress.Overrides.Remove(date);
        else
        {
            ValidateMinutes(minutes.Value);
            progress.Overrides[date] = minutes.Value;
        }
    }

    public static StudyDay Day(StudyProgress progress, DateOnly date)
    {
        if (!progress.Days.TryGetValue(date, out var day)) progress.Days[date] = day = new();
        return day;
    }

    public static void ValidateMinutes(int minutes)
    {
        if (minutes is < 0 or > 24 * 60) throw new ArgumentException("بودجه باید بین صفر و ۱۴۴۰ دقیقه باشد.");
    }

    public static void ValidateEmergencyMinutes(int minutes)
    {
        if (minutes is < MinEmergencyMinutes or > MaxEmergencyMinutes)
            throw new ArgumentException("تایم اضطراری باید بین ۱ تا ۱۲۰ دقیقه باشد.");
    }
}
