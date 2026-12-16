using ILearn.Features.Study.Calendar;

namespace ILearn.Features.Study;

/// <summary>Formats concise Persian feedback notices for study actions, interviews, and daily feelings.</summary>
internal static class StudyNoticeFormatter
{
    public static string FormatStepSubmit(
        StudyTopic topic,
        StudyStage submittedStage,
        StudySubmitOutcome outcome,
        StudyDailyPlan? dailyPlan)
    {
        var result = outcome.Attempt;
        var text = result switch
        {
            null when submittedStage == StudyStage.ChapterBriefing =>
                "معارفهٔ فصل تمام شد.",
            null when submittedStage == StudyStage.PracticalLab =>
                "آزمایشگاه ثبت شد ✓",
            null when outcome.ResultingStage == StudyStage.PracticalLab =>
                "درس ثبت شد.",
            null when outcome.ResultingStage == StudyStage.Lesson => "بخش ذخیره شد.",
            null => "آموزش ثبت شد.",
            { Passed: true, Stage: StudyStage.Practice or StudyStage.Recovery } => "تمرین ثبت شد ✓",
            { Passed: true } => "تسلط تأیید شد ✓",
            { Stage: StudyStage.Assessment or StudyStage.Review } => "مرحلهٔ بعد: تمرین مهارت‌های نیازمند مرور.",
            _ => $"نیاز به تمرین: {string.Join("، ", result.WeakSkills)}."
        };

        if (result is not null && !StudyHintProvider.AllowsHelp(result.Stage))
            text += $" امتیاز {PersianDates.ToPersianDigits(result.Score)} از ۱۰۰.";
        return AppendRewardOrCompletion(text, outcome.ExtraReward, outcome.TodayCompletedNow);
    }

    public static string FormatLabComplete(StudyLabCompleteOutcome outcome) =>
        AppendRewardOrCompletion("آزمایشگاه ثبت شد ✓", outcome.ExtraReward, outcome.TodayCompletedNow);

    public static string FormatSkip(StudySkipTarget target, StudySkipOutcome outcome, bool stayInPreview) => (target, stayInPreview, outcome.ContinuedInSession) switch
    {
        (StudySkipTarget.Briefing, _, _) => "معارفه Skip شد.",
        (StudySkipTarget.Lesson, _, _) => "درس Skip شد.",
        (StudySkipTarget.Lab, _, _) => "آزمایشگاه Skip شد.",
        _ => ""
    };

    public static string FormatInterview(StudyTopic topic, StudyTopicProgress? topicState, StudyInterviewOutcome outcome)
    {
        var record = outcome.Record;
        var scoreText = PersianDates.ToPersianDigits(record.Score);
        if (!outcome.IsOfficialAttempt)
            return $"سناریوی تکمیلی ثبت شد ({scoreText} از ۱۰۰){(record.Passed ? " ✓" : "")}";

        if (record.Passed)
        {
            var reviewSuffix = FormatPassScheduleSuffix(outcome.ReviewUpdate);
            return AppendRewardOrCompletion($"قبول ({scoreText} از ۱۰۰) ✓{reviewSuffix}", outcome.ExtraReward, outcome.TodayCompletedNow);
        }

        if (topic.Source.JobReady?.IsFoundationPrimer == true && topicState?.Stage == StudyStage.Practice)
            return $"امتیاز {scoreText} از ۱۰۰؛ تمرین مقدمات را مرور کن.";

        if (topicState is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } && !topicState.WeakReviewPending)
            return $"امتیاز {scoreText} از ۱۰۰؛ بخش‌های نیازمند تقویت مشخص شدند.";

        if (outcome.ReviewUpdate?.Kind == ReviewScheduleChangeKind.SameDayLapseIgnored && topicState?.ReviewOn is { } sameDayRev)
            return $"امتیاز {scoreText} از ۱۰۰؛ بازه تغییر نکرد (مرور تقویتی: {StudyDates.DateLabel(sameDayRev)}).";

        if (topicState?.ReviewOn is { } rev)
        {
            var intervalSuffix = outcome.ReviewUpdate is { NewIntervalDays: > 0 } upd && upd.PreviousIntervalDays > 0 && upd.PreviousIntervalDays != upd.NewIntervalDays
                ? $" (بازه: {StudyDates.FormatInterval(upd.PreviousIntervalDays)} ← {StudyDates.FormatInterval(upd.NewIntervalDays)})"
                : topicState.ReviewIntervalDays > 0
                    ? $" (بازه: {StudyDates.FormatInterval(topicState.ReviewIntervalDays)})"
                    : "";
            return $"امتیاز {scoreText} از ۱۰۰؛ مرور تقویتی: {StudyDates.DateLabel(rev)}{intervalSuffix}";
        }
        return $"امتیاز {scoreText} از ۱۰۰ ثبت شد.";
    }

    static string FormatPassScheduleSuffix(ReviewScheduleUpdate? update)
    {
        if (update is null) return "";
        if (update.Kind == ReviewScheduleChangeKind.EarlyReviewIgnored && update.NextReviewOn is { } kept)
            return $" · مرور زودهنگام (موعد رسمی: {StudyDates.DateLabel(kept)})";
        if (update.NextReviewOn is not { } next) return "";
        if (update.Kind == ReviewScheduleChangeKind.RestoredAfterLapse)
        {
            if (update.SameDayRecovery)
                return $" · تأیید کوتاه: {StudyDates.DateLabel(next)} (سپس بازهٔ {StudyDates.FormatInterval(update.NewIntervalDays)})";
            return $" · بازه بازیابی شد: {StudyDates.FormatInterval(update.NewIntervalDays)} · مرور بعدی: {StudyDates.DateLabel(next)}{(update.FuzzShifted ? " (تعدیل‌شده برای تعادل تقویم)" : "")}";
        }
        var fuzzNote = update.FuzzShifted ? " (تعدیل‌شده)" : "";
        if (update.PreviousIntervalDays > 0 && update.NewIntervalDays != update.PreviousIntervalDays)
            return $" · مرور بعدی: {StudyDates.DateLabel(next)}{fuzzNote} ({StudyDates.FormatInterval(update.PreviousIntervalDays)} ← {StudyDates.FormatInterval(update.NewIntervalDays)})";
        return $" · مرور بعدی: {StudyDates.DateLabel(next)}{fuzzNote} (بازه: {StudyDates.FormatInterval(update.NewIntervalDays)})";
    }

    public static string FormatBlindMockResult(int resultCount, int failedCount, int scheduledWeakCount) => failedCount == 0
        ? $"مصاحبهٔ آزمایشی ({PersianDates.ToPersianDigits(resultCount)} سناریو) ثبت شد ✓"
        : scheduledWeakCount > 0
            ? $"کارنامه ثبت شد؛ {PersianDates.ToPersianDigits(scheduledWeakCount)} مبحث برای مرور تقویتی زمان‌بندی شد."
            : $"کارنامه ثبت شد؛ {PersianDates.ToPersianDigits(failedCount)} سناریو نیازمند مرور.";

    public static string FeelingLabel(StudyFeeling feeling) => feeling switch
    {
        StudyFeeling.Easy => "آسان بود",
        StudyFeeling.Good => "مناسب بود",
        StudyFeeling.Hard => "کمی سخت بود",
        _ => "خیلی خسته‌کننده بود"
    };

    static string AppendRewardOrCompletion(string baseText, StudyExtraRewardResult? reward, bool todayCompletedNow)
    {
        if (reward is { Recorded: true } recorded)
            return $"{baseText} {recorded.Message}";
        return todayCompletedNow ? $"{baseText} برنامهٔ امروزت تیک خورد ✓" : baseText;
    }
}
