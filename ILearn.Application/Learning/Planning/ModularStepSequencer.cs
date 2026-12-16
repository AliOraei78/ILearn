using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Computes modular chapter task sequences, durations, remedial ordering, and human-readable reasons.</summary>
internal static class ModularStepSequencer
{
    public static StudyTask Task(
        StudyTopic topic,
        StudyStage stage,
        double suggestedMaximumMultiplier,
        int lessonPosition = 0,
        string? labId = null,
        StudyProgress? progress = null)
    {
        if (stage == StudyStage.Lesson)
            lessonPosition = Math.Clamp(lessonPosition, 0, topic.Source.Sessions.Length - 1);

        var totalRemaining = 0;
        var minutes = stage switch
        {
            StudyStage.ChapterBriefing => topic.Source.JobReady?.BriefingEstimatedMinutes is > 0 and var bm ? bm : 7,
            StudyStage.PracticalLab => ResolveLabMinutes(topic, labId, progress, out totalRemaining),
            StudyStage.Lesson => topic.Source.IsModularV4 && topic.Source.Sessions[lessonPosition].EstimatedMinutes > 0
                ? topic.Source.Sessions[lessonPosition].EstimatedMinutes
                : Math.Clamp((topic.Source.Sessions[lessonPosition].Text.Length + 349) / 350, 3, 12),
            StudyStage.Practice or StudyStage.Recovery => 3,
            StudyStage.Assessment or StudyStage.Review when topic.Source.IsModularV4 =>
                topic.Source.JobReady?.InterviewEstimatedMinutes is > 0 and var im ? im : 20,
            StudyStage.Assessment or StudyStage.Review when topic.Source.JobReady?.Interview is not null => 8,
            _ => 2
        };
        return new(
            topic,
            stage,
            minutes,
            (int)Math.Ceiling(minutes * suggestedMaximumMultiplier),
            stage == StudyStage.Lesson ? lessonPosition : 0,
            stage == StudyStage.PracticalLab ? labId : null,
            IsPartialLabBlock: false,
            TotalRemainingMinutes: totalRemaining > 0 ? totalRemaining : minutes);
    }

    public static StudyTask MakePartialLabBlock(StudyTask fullLabTask, int blockMinutes, double suggestedMaximumMultiplier)
    {
        var clamped = Math.Clamp(blockMinutes, 1, fullLabTask.Minutes);
        return fullLabTask with
        {
            Minutes = clamped,
            SuggestedMaximum = (int)Math.Ceiling(clamped * suggestedMaximumMultiplier),
            IsPartialLabBlock = clamped < fullLabTask.Minutes,
            TotalRemainingMinutes = fullLabTask.Minutes
        };
    }

    public static bool HasMeaningfulLabProgress(StudyTopic topic, string? labId, StudyProgress progress)
    {
        if (string.IsNullOrWhiteSpace(labId) || !progress.LabProgress.TryGetValue(labId, out var lp))
            return false;
        if (lp.Status != LabProgressStatus.InProgress)
            return false;
        var lab = topic.Source.FindLab(labId);
        var baseline = lab?.EstimatedMinutes is > 0 and var m ? m : StudyScheduleSettings.FallbackStageMinutes(StudyStage.PracticalLab);
        return lp.RemainingEstimatedMinutes < baseline ||
               lp.SpentSeconds >= 30 ||
               lp.CompletedCheckpoints.Count > 0 ||
               !string.IsNullOrWhiteSpace(lp.PredictAnswer) ||
               !string.IsNullOrWhiteSpace(lp.ReadmeLogDraft);
    }

    public static int StageSortOrder(StudyTopic? topic, StudyStage stage, int lessonPosition, string? labId) => stage switch
    {
        StudyStage.ChapterBriefing => 0,
        StudyStage.Lesson => 100 + Math.Max(0, lessonPosition),
        StudyStage.PracticalLab => 1000 + (topic?.Source.GetLabSequenceNumber(labId) is > 0 and var seq ? seq : 999),
        StudyStage.Practice or StudyStage.Recovery => 2000,
        StudyStage.Assessment => 3000,
        StudyStage.Review => 4000,
        _ => 5000
    };

    public static StudyTask? Next(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        double suggestedMaximumMultiplier)
    {
        var state = progress.Topics.GetValueOrDefault(topic.Id);
        var availableAssessment = topic.CanAssess(state?.Attempts.Count ?? 0);
        if (!availableAssessment) return null;

        if (topic.Source.IsModularV4)
            return NextModularV4(topic, progress, state, date, suggestedMaximumMultiplier);

        if (state is { Skipped: true, WeakReviewPending: false }) return null;
        if (state is { WeakReviewPending: true, ReviewOn: { } weakDue })
            return weakDue <= date ? Task(topic, StudyStage.Review, suggestedMaximumMultiplier) : null;
        if (state?.Mastered == true)
            return state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review, suggestedMaximumMultiplier) : null;
        var stage = state?.Stage ?? StudyStage.Lesson;
        if (topic.Source.JobReady?.Interview is not null &&
            stage == StudyStage.Lesson &&
            CoursePlacementService.EffectiveMode(state) == TopicStudyMode.Review)
            stage = StudyStage.Assessment;
        if (stage == StudyStage.Assessment && !availableAssessment) return null;
        var position = state?.LessonResumeIndex is { } resumeIndex
            ? topic.Source.GetSessionPosition(resumeIndex)
            : state?.LessonPosition ?? 0;
        return Task(topic, stage, suggestedMaximumMultiplier, position);
    }

    public static StudyTask? NextPendingRemedialStep(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        double suggestedMaximumMultiplier)
    {
        for (var pos = 0; pos < topic.Source.Sessions.Length; pos++)
        {
            if (topic.Source.Sessions[pos].IsDeprecated) continue;
            var resumeIdx = topic.Source.GetSessionResumeIndex(pos);
            if (state.RemedialLessonResumeIndices.Contains(resumeIdx) &&
                !state.SkippedLessonResumeIndices.Contains(resumeIdx))
                return Task(topic, StudyStage.Lesson, suggestedMaximumMultiplier, pos);

            foreach (var lab in topic.Source.LabsAfterLesson(resumeIdx))
            {
                if (state.RemedialLabIds.Contains(lab.Id) &&
                    !ProgressMigrator.IsLabDone(progress, state, lab.Id))
                    return Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress);
            }
        }

        foreach (var lab in topic.Source.OrderedPracticalLabs())
        {
            if (state.RemedialLabIds.Contains(lab.Id) &&
                !ProgressMigrator.IsLabDone(progress, state, lab.Id))
                return Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress);
        }

        return null;
    }

    public static IEnumerable<StudyTask> RemainingModularSteps(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress? state,
        StudyTask? startAfter,
        double suggestedMaximumMultiplier)
    {
        var chapter = topic.Source;
        var steps = new List<StudyTask>();

        var anyCompletedOrCredited = state?.Sessions.Any(s => s.Completed || s.CreditedMinutes > 0) == true;
        var anyLabStarted = chapter.PracticalLabs.Any(l =>
            ProgressMigrator.IsLabDone(progress, state, l.Id) || HasMeaningfulLabProgress(topic, l.Id, progress));
        var briefingDone = state is { BriefingCompleted: true } or { SkippedBriefing: true } or { Mastered: true } or { EverMastered: true } or { Skipped: true }
                           || anyCompletedOrCredited
                           || anyLabStarted;

        if (!briefingDone)
            steps.Add(Task(topic, StudyStage.ChapterBriefing, suggestedMaximumMultiplier));

        var yieldedLabIds = new HashSet<string>(StringComparer.Ordinal);
        for (var pos = 0; pos < chapter.Sessions.Length; pos++)
        {
            var resumeIdx = chapter.GetSessionResumeIndex(pos);
            if (!IsModularLessonDone(topic, state, pos, resumeIdx))
                steps.Add(Task(topic, StudyStage.Lesson, suggestedMaximumMultiplier, pos));

            foreach (var lab in chapter.LabsAfterLesson(resumeIdx))
            {
                yieldedLabIds.Add(lab.Id);
                if (ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
                if (ProgressMigrator.IsLabSuggestedOptional(chapter, progress, lab.Id)) continue;
                steps.Add(Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress));
            }
        }

        foreach (var lab in chapter.OrderedPracticalLabs())
        {
            if (yieldedLabIds.Contains(lab.Id)) continue;
            if (ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
            if (ProgressMigrator.IsLabSuggestedOptional(chapter, progress, lab.Id)) continue;
            steps.Add(Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress));
        }

        if (topic.CanAssess(state?.Attempts.Count ?? 0))
        {
            steps.Add(Task(topic, state?.EverMastered == true || state?.WeakReviewPending == true
                ? StudyStage.Review
                : StudyStage.Assessment, suggestedMaximumMultiplier));
        }

        if (startAfter is null)
            return steps;

        // Remove only the step already emitted as firstTask so earlier incomplete steps (e.g., after peeking LAB-02) are never lost.
        return steps.Where(s => !SameStep(s, startAfter)).ToArray();
    }

    public static IEnumerable<StudyTask> RemainingRemedialSteps(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        StudyTask startAfter,
        double suggestedMaximumMultiplier)
    {
        var steps = new List<StudyTask>();
        var yieldedLabIds = new HashSet<string>(StringComparer.Ordinal);
        for (var pos = 0; pos < topic.Source.Sessions.Length; pos++)
        {
            if (topic.Source.Sessions[pos].IsDeprecated) continue;
            var resumeIdx = topic.Source.GetSessionResumeIndex(pos);
            if (state.RemedialLessonResumeIndices.Contains(resumeIdx) && !state.SkippedLessonResumeIndices.Contains(resumeIdx))
                steps.Add(Task(topic, StudyStage.Lesson, suggestedMaximumMultiplier, pos));

            foreach (var lab in topic.Source.LabsAfterLesson(resumeIdx))
            {
                yieldedLabIds.Add(lab.Id);
                if (!state.RemedialLabIds.Contains(lab.Id) || ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
                steps.Add(Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress));
            }
        }

        foreach (var lab in topic.Source.OrderedPracticalLabs())
        {
            if (yieldedLabIds.Contains(lab.Id)) continue;
            if (!state.RemedialLabIds.Contains(lab.Id) || ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
            steps.Add(Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, lab.Id, progress));
        }

        if (topic.CanAssess(state.Attempts.Count))
            steps.Add(Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment, suggestedMaximumMultiplier));

        return steps.Where(s => !SameStep(s, startAfter)).ToArray();
    }

    public static string ChainStepReason(StudyTask task) => task.Stage switch
    {
        StudyStage.ChapterBriefing => "نقشهٔ سریع فصل",
        StudyStage.Lesson => "بخش بعدی همین فصل",
        StudyStage.PracticalLab => "آزمایشگاه عملی هم‌تراز با درس",
        StudyStage.Assessment or StudyStage.Review => "مصاحبهٔ پایان فصل برای ثبت تسلط",
        _ => "گام بعدی فصل"
    };

    public static string PrimaryReason(StudyTask task, StudyProgress progress)
    {
        var state = progress.Topics.GetValueOrDefault(task.Topic.Id);
        if (task.IsPartialLabBlock)
            return $"ادامه آزمایش ({PersianDates.ToPersianDigits(task.Minutes)} از {PersianDates.ToPersianDigits(task.TotalRemainingMinutes)} دقیقه باقیمانده)";
        if (state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 })
            return "مرور هدفمند مبحث مرتبط با سوال ردشده";
        return state?.Open == true
            ? "ادامهٔ مطالعهٔ نیمه‌تمام"
            : state?.WeakReviewPending == true && task.Stage == StudyStage.Review
                ? "مرور تقویتی برای تثبیت مبحث"
                : task.Stage switch
                {
                    StudyStage.ChapterBriefing => "آشنایی سریع و نقشهٔ فصل",
                    StudyStage.PracticalLab => "آزمایشگاه عملی هم‌تراز با درس",
                    StudyStage.Review => "زمان مرور رسیده است",
                    StudyStage.Recovery => "تمرین مهارت نیازمند تقویت",
                    StudyStage.Lesson => "درس آماده در مسیر انتخابی",
                    _ => "قدم بعد برای تکمیل هدف"
                };
    }

    static StudyTask? NextModularV4(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress? state,
        DateOnly date,
        double suggestedMaximumMultiplier)
    {
        if (state is { Skipped: true, WeakReviewPending: false }) return null;

        if (state is { WeakReviewPending: true, ReviewOn: { } weakDue })
        {
            if (weakDue > date)
                return null;
            return NextPendingRemedialStep(topic, progress, state, suggestedMaximumMultiplier)
                   ?? Task(topic, StudyStage.Review, suggestedMaximumMultiplier);
        }

        if (state?.Mastered == true)
            return state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review, suggestedMaximumMultiplier) : null;

        if (state is { Open: true })
        {
            return state.Stage switch
            {
                StudyStage.ChapterBriefing => Task(topic, StudyStage.ChapterBriefing, suggestedMaximumMultiplier),
                StudyStage.PracticalLab when !string.IsNullOrWhiteSpace(state.ActiveLabId) =>
                    Task(topic, StudyStage.PracticalLab, suggestedMaximumMultiplier, 0, state.ActiveLabId, progress),
                StudyStage.Lesson => Task(topic, StudyStage.Lesson, suggestedMaximumMultiplier, state.LessonResumeIndex is { } r
                    ? topic.Source.GetSessionPosition(r)
                    : state.LessonPosition),
                StudyStage.Assessment or StudyStage.Review => Task(topic, state.Stage, suggestedMaximumMultiplier),
                _ => RemainingModularSteps(topic, progress, state, startAfter: null, suggestedMaximumMultiplier).FirstOrDefault()
            };
        }

        if (state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } or { RemedialReturnToInterview: true })
        {
            return NextPendingRemedialStep(topic, progress, state, suggestedMaximumMultiplier)
                   ?? Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment, suggestedMaximumMultiplier);
        }

        if (state is not null &&
            CoursePlacementService.EffectiveMode(state) == TopicStudyMode.Review &&
            !state.Mastered &&
            !state.Skipped &&
            topic.CanAssess(state.Attempts.Count))
        {
            return Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment, suggestedMaximumMultiplier);
        }

        return RemainingModularSteps(topic, progress, state, startAfter: null, suggestedMaximumMultiplier).FirstOrDefault();
    }

    static int ResolveLabMinutes(StudyTopic topic, string? labId, StudyProgress? progress, out int totalRemaining)
    {
        var lab = topic.Source.FindLab(labId) ?? topic.Source.OrderedPracticalLabs().FirstOrDefault();
        var baseline = lab?.EstimatedMinutes is > 0 and var m ? m : StudyScheduleSettings.FallbackStageMinutes(StudyStage.PracticalLab);
        if (progress is not null && lab is not null && progress.LabProgress.TryGetValue(lab.Id, out var lp) &&
            lp.Status == LabProgressStatus.InProgress && lp.RemainingEstimatedMinutes >= 0 &&
            (lp.RemainingEstimatedMinutes > 0 || lp.SpentSeconds > 0 || lp.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(lp.PredictAnswer) || !string.IsNullOrWhiteSpace(lp.ReadmeLogDraft) || lp.StartedAt is not null))
        {
            if (lp.RemainingEstimatedMinutes == 0)
            {
                totalRemaining = 1;
                return 1;
            }
            totalRemaining = Math.Min(baseline, lp.RemainingEstimatedMinutes);
            return totalRemaining;
        }
        totalRemaining = baseline;
        return baseline;
    }

    static bool SameStep(StudyTask a, StudyTask b) =>
        a.Topic.Id == b.Topic.Id &&
        a.Stage == b.Stage &&
        (a.Stage != StudyStage.Lesson || a.LessonPosition == b.LessonPosition) &&
        (a.Stage != StudyStage.PracticalLab || string.Equals(a.LabId, b.LabId, StringComparison.Ordinal));

    static bool IsModularLessonDone(StudyTopic topic, StudyTopicProgress? state, int pos, int resumeIdx)
    {
        if (topic.Source.Sessions[pos].IsDeprecated) return true;
        if (state is null) return false;
        if (state.SkippedLessonResumeIndices.Contains(resumeIdx)) return true;
        if (state.Mastered || state.EverMastered || state.Skipped) return true;
        return state.Sessions.Any(s => s.Completed && s.Stage == StudyStage.Lesson && PrerequisiteGraph.SessionPosition(topic, s) == pos);
    }
}
