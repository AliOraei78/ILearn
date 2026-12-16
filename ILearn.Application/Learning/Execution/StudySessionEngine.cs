using ILearn.Application.Assessment.Classic;
using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Executes active study sessions, pauses/logs elapsed time, and routes classic, lab, and briefing submissions.</summary>
public sealed class StudySessionEngine(
    StudyPlanner planner,
    int passScore = InterviewEvaluationResult.DefaultPassScore,
    TimeProvider? timeProvider = null)
{
    readonly TimeProvider timeProvider = timeProvider ?? TimeProvider.System;

    public int PassScore { get; } = passScore;

    public StudyTopicProgress Start(
        StudyProgress progress,
        StudyTopic topic,
        DateOnly date,
        DateTimeOffset now,
        StudyStartOptions? options = null)
    {
        options ??= new StudyStartOptions();

        var existingState = progress.Topics.GetValueOrDefault(topic.Id);
        var masteredAccess = existingState is { Mastered: true } or { EverMastered: true } ||
            (!string.IsNullOrWhiteSpace(options.LabId) && existingState is { Skipped: true } && planner.Unlocked(topic, progress));
        var remedialAccess = HasActiveRemedialAccess(progress, topic, options);
        if (!options.TestOut && !remedialAccess && !masteredAccess && !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این درس را کامل کن.");
        if (!options.TestOut && !remedialAccess && !masteredAccess && !options.AllowOutsideActivePaths && progress.Settings?.Paths.Contains(topic.Path) != true)
            throw new InvalidOperationException("ابتدا مسیر و پیش‌نیازهای این درس را کامل کن.");

        var task = ResolveStartTask(progress, topic, date, options);

        var daily = planner.BuildDailyPlan(progress, date);
        var plan = planner.Plan(progress, date, now, task);
        if (plan.Count == 0 && !options.AllowOutsideBudget && !options.TestOut)
        {
            throw daily.IsRestDay
                ? new StudyStartBlockedException(
                    StudyBlockedReason.RestDay,
                    "امروز روز آزاد تنظیم شده است؛ از تقویم می‌توانی زمان امروز را تغییر بدهی یا خارج از بودجهٔ امروز ادامه بدهی.")
                : new StudyStartBlockedException(
                    StudyBlockedReason.DailyBudgetComplete,
                    "بودجهٔ امروز برای این فعالیت کافی نیست. از تقویم می‌توانی زمان امروز را تغییر بدهی.");
        }

        if (options.TestOut && string.IsNullOrWhiteSpace(options.LabId) && options.LessonPosition is null)
        {
            foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null))
                Pause(other, now);
            return progress.Topics.GetValueOrDefault(topic.Id) ?? new StudyTopicProgress { Stage = StudyStage.Assessment };
        }

        if (!progress.Topics.TryGetValue(topic.Id, out var state)) progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            Pause(other, other.ActiveOn == date ? now : other.ActiveSince!.Value);
        if (state.ActiveOn != date && state.ActiveSince is not null)
            Pause(state, state.ActiveSince.Value);

        ApplyStartedTask(progress, topic, state, task, now);
        state.Open = true;
        DiscardOutdatedAnswers(topic, state);
        state.ActiveSince ??= now;
        state.ActiveOn = date;
        planner.SyncDayPlan(progress, date);
        return state;
    }

    public static StudyQuestion[] Questions(StudyTopic topic, StudyTopicProgress state) =>
        StudyQuestionSelector.ForStage(topic, state);

    public static void Help(StudyTopic topic, StudyTopicProgress state, bool model = false)
    {
        if (!state.Open || !StudyHintProvider.AllowsHelp(state.Stage) || state.ActiveSince is null)
            throw new InvalidOperationException("راهنما در تمرین در دسترس است.");
        if (!model && state.HintLevel >= StudyHintProvider.Hints(topic, state).Length) return;
        state.Help++;
        if (!model) state.HintLevel++;
    }

    public static void Draft(StudyTopic topic, StudyTopicProgress state, string[] answers)
    {
        var questions = Questions(topic, state);
        if (answers.Length != questions.Length || answers.Any(a => a.Length > 400))
            throw new ArgumentException("پاسخ معتبر نیست.");
        state.Draft = [.. answers];
        state.DraftQuestionVersions = questions.Select(question => question.ContentVersion).ToArray();
    }

    public static int Elapsed(StudyTopicProgress state, DateTimeOffset now) =>
        state.ActiveSince is { } start ? (int)Math.Clamp((now - start).TotalSeconds, 0, 24 * 60 * 60) : 0;

    public static void Pause(StudyTopicProgress state, DateTimeOffset now)
    {
        if (state.ActiveOn is { } date && state.ActiveSince is not null)
            Log(state, date, now, false);
        if (state.Mastered && !state.WeakReviewPending)
        {
            state.Open = false;
            state.Stage = StudyStage.Review;
            state.ActiveLabId = null;
        }
    }

    public UserLabProgress SaveLabCheckpoint(
        StudyTopic topic,
        StudyProgress progress,
        string labId,
        int currentStep = 0,
        string? predictAnswer = null,
        IReadOnlyList<string>? completedCheckpoints = null,
        string? readmeLogDraft = null,
        int minutesWorkedToday = 0,
        DateOnly? date = null,
        DateTimeOffset? now = null,
        bool pauseForToday = true)
    {
        var effectiveNow = now ?? timeProvider.GetUtcNow();
        var effectiveDate = date ?? DateOnly.FromDateTime(effectiveNow.LocalDateTime);
        return PracticalLabProgressService.SaveCheckpoint(
            planner, topic, progress, labId, currentStep, predictAnswer, completedCheckpoints, readmeLogDraft,
            minutesWorkedToday, effectiveDate, effectiveNow, pauseForToday);
    }

    public void SkipBriefing(StudyTopic topic, StudyProgress progress, DateOnly date) =>
        ChapterSkipService.SkipBriefing(planner, topic, progress, date);

    public void SkipLesson(StudyTopic topic, StudyProgress progress, int lessonPosition, DateOnly date) =>
        ChapterSkipService.SkipLesson(planner, topic, progress, lessonPosition, date);

    public void SkipLab(StudyTopic topic, StudyProgress progress, string labId, DateOnly date) =>
        PracticalLabProgressService.SkipLab(planner, topic, progress, labId, date, timeProvider.GetUtcNow());

    public void SkipChapter(StudyTopic topic, StudyProgress progress, DateOnly date) =>
        ChapterSkipService.SkipChapter(planner, topic, progress, date);

    public void AdvanceModularStateCursor(StudyTopic topic, StudyProgress progress, StudyTopicProgress state, DateOnly date) =>
        ChapterSkipService.AdvanceModularStateCursor(planner, topic, progress, state, date);

    public StudyAttempt? Submit(StudyTopic topic, StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        var currentState = progress.Topics.GetValueOrDefault(topic.Id);
        var currentLessonResume = topic.Source.Sessions.Length > 0 && currentState is not null
            ? topic.Source.GetSessionResumeIndex(Math.Clamp(currentState.LessonPosition, 0, topic.Source.Sessions.Length - 1))
            : -1;
        var hasRemedialAccess = currentState is not null &&
            (currentState.Mastered ||
             currentState.Stage == StudyStage.Assessment ||
             currentState.WeakReviewPending ||
             currentState.RemedialReturnToInterview ||
             (currentState.Stage == StudyStage.Lesson && currentState.RemedialLessonResumeIndices.Contains(currentLessonResume)) ||
             (currentState.Stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(currentState.ActiveLabId) && currentState.RemedialLabIds.Contains(currentState.ActiveLabId)));

        if ((!planner.Unlocked(topic, progress) && !hasRemedialAccess) ||
            !progress.Topics.TryGetValue(topic.Id, out var state) ||
            !state.Open || state.ActiveSince is null)
            throw new InvalidOperationException("این فعالیت را از برنامهٔ امروز شروع کن.");

        if (state.Stage == StudyStage.ChapterBriefing)
        {
            state.BriefingCompleted = true;
            var briefingMinutes = planner.Task(topic, StudyStage.ChapterBriefing).Minutes;
            Finish(state, date, now, StudyStage.Lesson, creditedMinutes: briefingMinutes);
            AdvanceModularStateCursor(topic, progress, state, date);
            if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            return null;
        }

        if (state.Stage == StudyStage.PracticalLab)
        {
            PracticalLabProgressService.CompleteLab(planner, topic, progress, state, date, now);
            return null;
        }

        if (state.Stage == StudyStage.Lesson)
        {
            SubmitLessonStage(topic, progress, state, date, now);
            return null;
        }

        return SubmitQuestionStage(topic, progress, state, date, now);
    }

    internal static UserLabProgress ReopenLabProgress(StudyTopic topic, string labId, UserLabProgress existing, DateTimeOffset now) =>
        PracticalLabProgressService.Reopen(topic, labId, existing, now);

    internal static void UpdateReviewSchedule(
        StudyTopic topic,
        StudyTopicProgress state,
        DateOnly date,
        bool wasPreviouslyMastered = false,
        bool wasWeakRemedial = false,
        StudyProgress? progress = null) =>
        SpacedRepetitionScheduler.RecordPass(
            topic,
            state,
            date,
            wasPreviouslyMastered,
            wasWeakRemedial,
            StudyScheduleSettings.CreateReviewOptions(progress?.Settings),
            progress);

    internal static void Finish(
        StudyTopicProgress state,
        DateOnly date,
        DateTimeOffset now,
        StudyStage next,
        string? labId = null,
        int creditedMinutes = 0,
        bool completeSession = true,
        bool countsTowardDailyBudget = true)
    {
        Log(state, state.ActiveOn ?? date, now, completeSession, labId, creditedMinutes, countsTowardDailyBudget);
        state.Stage = next;
        state.Open = false;
        if (next != StudyStage.PracticalLab)
            state.ActiveLabId = null;
        state.Draft = [];
        state.DraftQuestionVersions = [];
        state.HintLevel = 0;
        state.PracticeTries = 0;
        state.AlternateGuidedPractice = false;
    }

    StudyTask ResolveStartTask(StudyProgress progress, StudyTopic topic, DateOnly date, StudyStartOptions options)
    {
        if (!string.IsNullOrWhiteSpace(options.LabId))
        {
            if (topic.Source.FindLab(options.LabId) is null)
                throw new InvalidOperationException("آزمایشگاه انتخاب‌شده در این فصل وجود ندارد.");
            return planner.Task(topic, StudyStage.PracticalLab, 0, options.LabId, progress);
        }

        if (options.LessonPosition is { } requestedPos &&
            (topic.Source.JobReady?.IsFoundationPrimer != true || topic.Source.IsModularV4))
        {
            if (requestedPos < 0 || requestedPos >= topic.Source.Sessions.Length || topic.Source.Sessions[requestedPos].IsDeprecated)
                throw new ArgumentOutOfRangeException(nameof(options.LessonPosition));
            return planner.Task(topic, StudyStage.Lesson, requestedPos);
        }

        if (options.TestOut)
        {
            var attemptCount = progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0;
            if (!topic.CanAssess(attemptCount))
                throw new InvalidOperationException("این فصل آزمون یا مصاحبهٔ فعال ندارد.");
            return planner.Task(topic, StudyStage.Assessment);
        }

        var task = planner.Next(topic, progress, date);
        if (task is null && progress.Topics.GetValueOrDefault(topic.Id) is { WeakReviewPending: true })
            task = planner.Task(topic, StudyStage.Review);

        return task ?? throw new InvalidOperationException("این درس فعلاً نیاز به فعالیت ندارد.");
    }

    static void ApplyStartedTask(StudyProgress progress, StudyTopic topic, StudyTopicProgress state, StudyTask task, DateTimeOffset now)
    {
        state.Stage = task.Stage;
        if (state.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = task.LessonPosition;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(state.LessonPosition);
            state.ActiveLabId = null;
            return;
        }

        if (state.Stage == StudyStage.PracticalLab)
        {
            var labId = task.LabId ?? topic.Source.OrderedPracticalLabs().FirstOrDefault()?.Id;
            state.ActiveLabId = labId;
            if (!string.IsNullOrWhiteSpace(labId))
            {
                state.SkippedLabIds.Remove(labId);
                if (progress.LabProgress.TryGetValue(labId, out var existingLab) &&
                    existingLab.Status is LabProgressStatus.Skipped or LabProgressStatus.Completed)
                {
                    if (existingLab.Status == LabProgressStatus.Skipped || state.RemedialLabIds.Contains(labId))
                        progress.LabProgress[labId] = ReopenLabProgress(topic, labId, existingLab, now);
                    else
                        existingLab.CompletedOnce = true;
                }
            }
            return;
        }

        state.ActiveLabId = null;
    }

    void SubmitLessonStage(StudyTopic topic, StudyProgress progress, StudyTopicProgress state, DateOnly date, DateTimeOffset now)
    {
        var lessonMinutes = planner.Task(topic, StudyStage.Lesson, state.LessonPosition).Minutes;
        if (topic.Source.IsModularV4)
        {
            var currentResumeIdx = topic.Source.GetSessionResumeIndex(state.LessonPosition);
            state.RemedialLessonResumeIndices.Remove(currentResumeIdx);
            Finish(state, date, now, StudyStage.Lesson, creditedMinutes: lessonMinutes);
            AdvanceModularStateCursor(topic, progress, state, date);
            if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            return;
        }

        var nextPos = topic.Source.NextActiveSessionPosition(state.LessonPosition);
        Finish(state, date, now, nextPos is not null ? StudyStage.Lesson : StudyStage.Practice, creditedMinutes: lessonMinutes);
        if (nextPos is { } np)
        {
            state.LessonPosition = np;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(np);
        }
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    StudyAttempt SubmitQuestionStage(StudyTopic topic, StudyProgress progress, StudyTopicProgress state, DateOnly date, DateTimeOffset now)
    {
        var effectivePass = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : PassScore;
        var questions = Questions(topic, state);
        var result = AssessmentGrader.Grade(topic, state, questions, date, StudyHintProvider.AllowsHelp(state.Stage) ? null : effectivePass);

        if (StudyHintProvider.AllowsHelp(state.Stage))
        {
            if (result.Passed)
            {
                Finish(state, date, now, StudyStage.Assessment);
                if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            }
            else
            {
                state.PracticeTries++;
                state.Draft = [];
                state.DraftQuestionVersions = [];
                state.AlternateGuidedPractice = !state.AlternateGuidedPractice;
                state.HintLevel = 0;
            }
            return result;
        }

        var wasPreviouslyMastered = state.EverMastered || state.Mastered;
        var wasWeakRemedial = state.WeakReviewPending;
        result = result with { Rubric = AssessmentGrader.BuildRubric(topic, questions) };
        state.Attempts.Add(result);
        state.WeakSkills = result.WeakSkills;
        var passedNow = result.Score >= effectivePass && result.Passed;
        if (wasPreviouslyMastered)
            state.EverMastered = true;
        state.Mastered = passedNow;
        var reviewOptions = StudyScheduleSettings.CreateReviewOptions(progress.Settings);
        if (state.Mastered)
        {
            state.EverMastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            SpacedRepetitionScheduler.RecordPass(topic, state, date, wasPreviouslyMastered, wasWeakRemedial, reviewOptions, progress);
        }
        else if (wasPreviouslyMastered)
        {
            SpacedRepetitionScheduler.RecordLapse(state, date, reviewOptions, scheduleRelearn: false);
        }
        else
        {
            SpacedRepetitionScheduler.Reset(state);
        }
        Finish(state, date, now, state.Mastered ? StudyStage.Review : StudyStage.Recovery,
            creditedMinutes: planner.Task(topic, state.Stage).Minutes);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
        return result;
    }

    static void DiscardOutdatedAnswers(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.Draft.Length == 0) return;
        if (topic.Source.IsModularV4 && state.Stage is StudyStage.Assessment or StudyStage.Review)
            return;
        var versions = Questions(topic, state).Select(question => question.ContentVersion).ToArray();
        if (state.Draft.Length == versions.Length)
        {
            for (int index = 0; index < versions.Length; index++)
            {
                if (versions[index] == state.DraftQuestionVersions.ElementAtOrDefault(index)) continue;
                state.Draft[index] = "";
                state.HintLevel = 0;
            }
        }
        else
        {
            state.Draft = [];
            state.HintLevel = 0;
        }
        state.DraftQuestionVersions = versions;
    }

    static bool HasActiveRemedialAccess(StudyProgress progress, StudyTopic topic, StudyStartOptions options)
    {
        if (progress.Topics.GetValueOrDefault(topic.Id) is not { } st) return false;
        if (options.LabId is { } labId) return st.RemedialLabIds.Contains(labId);
        if (options.LessonPosition is { } pos && pos >= 0 && pos < topic.Source.Sessions.Length)
            return st.RemedialLessonResumeIndices.Contains(topic.Source.GetSessionResumeIndex(pos));
        return st.WeakReviewPending || st.RemedialLessonResumeIndices.Count > 0 || st.RemedialLabIds.Count > 0 || st.RemedialReturnToInterview;
    }

    static void Log(
        StudyTopicProgress state,
        DateOnly date,
        DateTimeOffset now,
        bool complete,
        string? labId = null,
        int creditedMinutes = 0,
        bool countsTowardDailyBudget = true)
    {
        state.Sessions.Add(new(state.Stage, date, complete, Elapsed(state, now), state.Help,
            state.Stage == StudyStage.Lesson ? state.LessonPosition : 0,
            state.Stage == StudyStage.Lesson ? state.LessonResumeIndex : null,
            CreditedMinutes: creditedMinutes,
            LabId: labId ?? state.ActiveLabId,
            CountsTowardDailyBudget: countsTowardDailyBudget));
        state.Help = 0;
        state.ActiveSince = null;
        state.ActiveOn = null;
    }
}
