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
                "معارفهٔ فصل تمام شد. درس اول آماده است.",
            null when submittedStage == StudyStage.PracticalLab =>
                "آزمایشگاه عملی ثبت شد ✓",
            null when outcome.ResultingStage == StudyStage.PracticalLab =>
                "این درس ثبت شد. آزمایشگاه عملی هم‌تراز آن آماده است.",
            null when outcome.ResultingStage == StudyStage.Lesson => dailyPlan is { RemainingCount: > 0 }
                ? "این بخش ذخیره شد. بخش بعدی درس در برنامهٔ امروز آماده است."
                : "این بخش ذخیره شد و بخش بعدی برای ادامه یا تمرین مازاد آماده است.",
            null => "آموزش انجام شد. گام بعدی آماده است.",
            { Passed: true, Stage: StudyStage.Practice or StudyStage.Recovery } => topic.Source.JobReady?.Interview is not null
                ? "تمرین انجام شد. حالا می‌توانی سراغ شبیه‌ساز مصاحبه بروی."
                : "تمرین انجام شد. حالا می‌توانی سراغ آزمون مستقل بروی.",
            { Passed: true } => "تسلط تأیید شد. می‌توانی برای امروز تمام کنی یا به برنامه برگردی.",
            { Stage: StudyStage.Assessment or StudyStage.Review } => "مرحلهٔ بعد تمرین همین مهارت‌هاست.",
            _ => $"نیاز به تمرین بیشتر: {string.Join("، ", result.WeakSkills)}. این مهارت‌ها را در مثال تازه امتحان کن."
        };

        if (result is not null && !StudyHintProvider.AllowsHelp(result.Stage))
            text += $" امتیاز {PersianDates.ToPersianDigits(result.Score)} از ۱۰۰.";
        return AppendRewardOrCompletion(text, outcome.ExtraReward, outcome.TodayCompletedNow);
    }

    public static string FormatLabComplete(StudyLabCompleteOutcome outcome) =>
        AppendRewardOrCompletion("آزمایشگاه عملی با موفقیت ثبت شد ✓", outcome.ExtraReward, outcome.TodayCompletedNow);

    public static string FormatSkip(StudySkipTarget target, StudySkipOutcome outcome, bool stayInPreview) => (target, stayInPreview, outcome.ContinuedInSession) switch
    {
        (StudySkipTarget.Briefing, true, _) => "معارفهٔ فصل Skip شد و آموزش از بخش اول آماده است.",
        (StudySkipTarget.Briefing, false, true) => "معارفهٔ فصل Skip شد و وارد درس اول شدی.",
        (StudySkipTarget.Briefing, false, false) => "معارفهٔ فصل Skip شد.",
        (StudySkipTarget.Lesson, true, _) => "این درس Skip شد؛ آزمایشگاه عملی مرتبط با آن بدون تغییر فعال است.",
        (StudySkipTarget.Lesson, false, true) => outcome.ResultingStage == StudyStage.PracticalLab
            ? "این درس Skip شد؛ آزمایشگاه عملی مرتبط با آن برای تمرین فعال است."
            : "این درس Skip شد و به گام بعدی رفتی.",
        (StudySkipTarget.Lesson, false, false) => "درس Skip شد.",
        (StudySkipTarget.Lab, true, _) => "آزمایشگاه Skip شد و وضعیت فصل به‌روز گردید.",
        (StudySkipTarget.Lab, false, true) => "آزمایشگاه Skip شد و به گام بعدی رفتی.",
        (StudySkipTarget.Lab, false, false) => "آزمایشگاه Skip شد.",
        _ => ""
    };

    public static string FormatInterview(StudyTopic topic, StudyTopicProgress? topicState, StudyInterviewOutcome outcome)
    {
        var record = outcome.Record;
        var scoreText = PersianDates.ToPersianDigits(record.Score);
        if (!outcome.IsOfficialAttempt)
        {
            return record.Passed
                ? $"سناریوی تکمیلی مصاحبه با امتیاز {scoreText} از ۱۰۰ ثبت شد ✓"
                : $"امتیاز سناریوی تکمیلی مصاحبه {scoreText} از ۱۰۰ شد؛ می‌توانی بدون تغییر وضعیت تسلط اصلی، دوباره تمرین کنی.";
        }

        if (record.Passed)
            return AppendRewardOrCompletion($"شبیه‌ساز مصاحبه با امتیاز {scoreText} از ۱۰۰ قبول شد ✓", outcome.ExtraReward, outcome.TodayCompletedNow);

        if (topic.Source.JobReady?.IsFoundationPrimer == true && topicState?.Stage == StudyStage.Practice)
            return $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد. تمرین مقدمات را مرور کن و در همین روز دوباره پاسخ بده.";

        if (topicState is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } && !topicState.WeakReviewPending)
            return $"امتیاز {scoreText} از ۱۰۰ شد؛ سیستم فقط بخش‌ها و آزمایشگاه‌های مرتبط با معیارهای ردشده را برای مرور برایت انتخاب کرد.";

        return topicState?.ReviewOn is { } rev
            ? $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد؛ مرور تقویتی این مبحث به‌صورت خودکار برای {StudyDates.DateLabel(rev)} روی تقویم زمان‌بندی شد."
            : $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد و در کارنامه ثبت گردید.";
    }

    public static string FormatBlindMockResult(int resultCount, int failedCount, int scheduledWeakCount) => failedCount == 0
        ? $"مصاحبهٔ آزمایشی کور ({PersianDates.ToPersianDigits(resultCount)} سناریو) با موفقیت کامل ثبت شد ✓"
        : scheduledWeakCount > 0
            ? $"کارنامهٔ مصاحبهٔ آزمایشی ثبت شد؛ {PersianDates.ToPersianDigits(scheduledWeakCount)} مبحث نیازمند تقویت برای مرور +۳ روزه در تقویم قرار گرفت."
            : $"کارنامهٔ مصاحبهٔ آزمایشی ثبت شد؛ {PersianDates.ToPersianDigits(failedCount)} سناریو نیاز به مطالعه و تثبیت بیشتر دارد.";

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
