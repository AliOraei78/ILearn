namespace ILearn.Application.Academy;

public enum StudyBlockedReason { DailyBudgetComplete, RestDay }

public sealed class StudyStartBlockedException(StudyBlockedReason reason, string message) : InvalidOperationException(message)
{
    public StudyBlockedReason Reason { get; } = reason;
}

public sealed record StudyStartOptions(
    bool AllowOutsideBudget = false,
    bool AllowOutsideActivePaths = false,
    int? LessonPosition = null,
    string? LabId = null,
    bool TestOut = false);

public sealed class StudySessionEngine(StudyPlanner planner, int passScore = InterviewEvaluationResult.DefaultPassScore)
{
    public int PassScore { get; } = passScore;

    public StudyTopicProgress Start(StudyProgress progress, StudyTopic topic, DateOnly date, DateTimeOffset now,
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

        StudyTask? task;
        if (!string.IsNullOrWhiteSpace(options.LabId))
        {
            if (topic.Source.FindLab(options.LabId) is null)
                throw new InvalidOperationException("آزمایشگاه انتخاب‌شده در این فصل وجود ندارد.");
            task = planner.Task(topic, StudyStage.PracticalLab, 0, options.LabId, progress);
        }
        else if (options.LessonPosition is { } requestedPos &&
                 (topic.Source.JobReady?.IsFoundationPrimer != true || topic.Source.IsModularV4))
        {
            if (requestedPos < 0 || requestedPos >= topic.Source.Sessions.Length || topic.Source.Sessions[requestedPos].IsDeprecated)
                throw new ArgumentOutOfRangeException(nameof(options.LessonPosition));
            task = planner.Task(topic, StudyStage.Lesson, requestedPos);
        }
        else if (options.TestOut)
        {
            var attemptCount = progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0;
            if (!topic.CanAssess(attemptCount))
                throw new InvalidOperationException("این فصل آزمون یا مصاحبهٔ فعال ندارد.");
            task = planner.Task(topic, StudyStage.Assessment);
        }
        else
        {
            task = planner.Next(topic, progress, date);
            if (task is null && progress.Topics.GetValueOrDefault(topic.Id) is { WeakReviewPending: true })
                task = planner.Task(topic, StudyStage.Review);

            if (task is null)
                throw new InvalidOperationException("این درس فعلاً نیاز به فعالیت ندارد.");
        }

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
        state.Stage = task.Stage;
        if (state.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = task.LessonPosition;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(state.LessonPosition);
            state.ActiveLabId = null;
        }
        else if (state.Stage == StudyStage.PracticalLab)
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
        }
        else
        {
            state.ActiveLabId = null;
        }
        state.Open = true;
        DiscardOutdatedAnswers(topic, state);
        state.ActiveSince ??= now;
        state.ActiveOn = date;
        planner.SyncDayPlan(progress, date);
        return state;
    }

    public static StudyQuestion[] Questions(StudyTopic topic, StudyTopicProgress state) => state.Stage switch
    {
        StudyStage.Lesson or StudyStage.ChapterBriefing or StudyStage.PracticalLab => [],
        StudyStage.Practice => topic.Questions(state.AlternateGuidedPractice ? 1 : 0),
        StudyStage.Recovery => topic.Questions(state.AlternateGuidedPractice ? 0 : 1)
            .Where(question => state.WeakSkills.Contains(question.Skill)).ToArray(),
        _ => topic.Questions(8 * state.Attempts.Count + 3)
    };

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

    internal static UserLabProgress ReopenLabProgress(StudyTopic topic, string labId, UserLabProgress existing, DateTimeOffset now)
    {
        var baseline = topic.Source.FindLab(labId)?.EstimatedMinutes is > 0 and var m ? m : 15;
        var reopenMinutes = existing.Status == LabProgressStatus.Skipped && existing.RemainingEstimatedMinutes > 0
            ? Math.Min(baseline, existing.RemainingEstimatedMinutes)
            : baseline;
        return new UserLabProgress
        {
            ChapterId = existing.ChapterId,
            LabId = existing.LabId,
            Status = LabProgressStatus.InProgress,
            CurrentStep = existing.CurrentStep,
            PredictAnswer = existing.PredictAnswer,
            CompletedCheckpoints = [.. existing.CompletedCheckpoints],
            SpentSeconds = existing.SpentSeconds,
            RemainingEstimatedMinutes = reopenMinutes,
            ReadmeLogDraft = existing.ReadmeLogDraft,
            StartedAt = existing.StartedAt,
            CompletedAt = existing.CompletedAt,
            UpdatedAt = now,
            CompletedOnce = existing.CompletedOnce || existing.Status == LabProgressStatus.Completed
        };
    }

    static bool HasActiveRemedialAccess(StudyProgress progress, StudyTopic topic, StudyStartOptions options)
    {
        if (progress.Topics.GetValueOrDefault(topic.Id) is not { } st) return false;
        if (options.LabId is { } labId) return st.RemedialLabIds.Contains(labId);
        if (options.LessonPosition is { } pos && pos >= 0 && pos < topic.Source.Sessions.Length)
            return st.RemedialLessonResumeIndices.Contains(topic.Source.GetSessionResumeIndex(pos));
        return st.WeakReviewPending || st.RemedialLessonResumeIndices.Count > 0 || st.RemedialLabIds.Count > 0 || st.RemedialReturnToInterview;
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
        var lab = topic.Source.FindLab(labId)
            ?? throw new InvalidOperationException("آزمایشگاه انتخاب‌شده یافت نشد.");

        var effectiveNow = now ?? DateTimeOffset.UtcNow;
        var effectiveDate = date ?? DateOnly.FromDateTime(effectiveNow.LocalDateTime);

        progress.LabProgress.TryGetValue(labId, out var existing);
        var baselineMinutes = lab.EstimatedMinutes > 0 ? lab.EstimatedMinutes : 15;
        var currentRemaining = existing is not null &&
                               existing.Status == LabProgressStatus.InProgress &&
                               existing.RemainingEstimatedMinutes >= 0 &&
                               (existing.RemainingEstimatedMinutes > 0 || existing.SpentSeconds > 0 || existing.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(existing.PredictAnswer) || !string.IsNullOrWhiteSpace(existing.ReadmeLogDraft) || existing.StartedAt is not null)
            ? Math.Min(baselineMinutes, existing.RemainingEstimatedMinutes)
            : baselineMinutes;

        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new() { Stage = StudyStage.PracticalLab, ActiveLabId = labId };

        var elapsedSec = pauseForToday && state.ActiveSince is not null ? Elapsed(state, effectiveNow) : 0;
        var hasMeaningfulTime = pauseForToday && (minutesWorkedToday > 0 || elapsedSec >= 30);
        if (pauseForToday && minutesWorkedToday <= 0 && elapsedSec >= 30)
            minutesWorkedToday = Math.Max(1, (int)Math.Round(elapsedSec / 60.0));

        var credited = hasMeaningfulTime && currentRemaining > 0
            ? Math.Clamp(minutesWorkedToday, 1, currentRemaining)
            : 0;
        var newRemaining = Math.Max(0, currentRemaining - credited);

        var preserveCompleted = existing?.Status == LabProgressStatus.Completed && !state.RemedialLabIds.Contains(labId);
        var completedOnce = preserveCompleted || existing?.CompletedOnce == true;
        var cleanPredict = predictAnswer ?? existing?.PredictAnswer ?? "";
        var cleanCheckpoints = completedCheckpoints is not null
            ? completedCheckpoints.ToList()
            : [.. (existing?.CompletedCheckpoints ?? [])];
        var cleanReadme = readmeLogDraft ?? existing?.ReadmeLogDraft ?? "";
        var totalSpent = (existing?.SpentSeconds ?? 0) + (pauseForToday ? elapsedSec : 0);
        var hasAnyProgress = preserveCompleted ||
                             existing?.Status == LabProgressStatus.InProgress ||
                             credited > 0 ||
                             totalSpent >= 30 ||
                             !string.IsNullOrWhiteSpace(cleanPredict) ||
                             cleanCheckpoints.Count > 0 ||
                             !string.IsNullOrWhiteSpace(cleanReadme);

        var updated = new UserLabProgress
        {
            ChapterId = topic.Id,
            LabId = labId,
            Status = preserveCompleted
                ? LabProgressStatus.Completed
                : hasAnyProgress ? LabProgressStatus.InProgress : LabProgressStatus.NotStarted,
            CurrentStep = Math.Max(0, currentStep),
            PredictAnswer = cleanPredict,
            CompletedCheckpoints = cleanCheckpoints,
            SpentSeconds = totalSpent,
            RemainingEstimatedMinutes = preserveCompleted ? 0 : newRemaining,
            ReadmeLogDraft = cleanReadme,
            StartedAt = hasAnyProgress ? (existing?.StartedAt ?? effectiveNow) : existing?.StartedAt,
            CompletedAt = preserveCompleted ? (existing!.CompletedAt ?? effectiveNow) : existing?.CompletedAt,
            UpdatedAt = effectiveNow,
            CompletedOnce = completedOnce
        };

        if (hasAnyProgress)
            progress.LabProgress[labId] = updated;

        var countsTowardDailyBudget = !state.RemedialLabIds.Contains(labId) &&
            !ProgressMigrator.IsLabSuggestedOptional(topic.Source, progress, labId)
            ? true
            : state.RemedialLabIds.Contains(labId);

        if (pauseForToday && state.Open && state.Stage == StudyStage.PracticalLab && state.ActiveLabId == labId)
        {
            if (credited > 0 && !preserveCompleted)
            {
                state.Sessions.Add(new StudySession(
                    StudyStage.PracticalLab,
                    state.ActiveOn ?? effectiveDate,
                    Completed: false,
                    elapsedSec,
                    state.Help,
                    0,
                    null,
                    LabId: labId,
                    CreditedMinutes: credited,
                    CountsTowardDailyBudget: countsTowardDailyBudget));
            }
            state.Help = 0;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.Open = false;
            if (state.Mastered && !state.WeakReviewPending)
            {
                state.Stage = StudyStage.Review;
                state.ActiveLabId = null;
            }
            else if (!hasAnyProgress && topic.Source.IsModularV4)
            {
                AdvanceModularStateCursor(topic, progress, state, effectiveDate);
            }
        }

        if (pauseForToday && progress.Settings is not null)
            planner.SyncDayPlan(progress, effectiveDate);

        return updated;
    }

    public void SkipBriefing(StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.SkippedBriefing = true;
        CloseOpenWithoutCompletion(state);
        AdvanceModularStateCursor(topic, progress, state, date);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public void SkipLesson(StudyTopic topic, StudyProgress progress, int lessonPosition, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var clamped = Math.Clamp(lessonPosition, 0, Math.Max(0, topic.Source.Sessions.Length - 1));
        var resumeIndex = topic.Source.GetSessionResumeIndex(clamped);
        if (!state.SkippedLessonResumeIndices.Contains(resumeIndex))
            state.SkippedLessonResumeIndices.Add(resumeIndex);
        state.RemedialLessonResumeIndices.Remove(resumeIndex);

        if (clamped >= state.LessonPosition)
            state.LessonPosition = clamped;

        CloseOpenWithoutCompletion(state);
        if (!topic.Source.IsModularV4)
        {
            var nextPos = topic.Source.NextActiveSessionPosition(clamped);
            if (nextPos is { } np)
            {
                state.Stage = StudyStage.Lesson;
                state.LessonPosition = np;
                state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(np);
            }
            else
            {
                state.Stage = StudyStage.Practice;
                state.LessonPosition = clamped;
                state.LessonResumeIndex = resumeIndex;
            }
            state.ActiveLabId = null;
        }
        else
        {
            // Never skip PracticalLab paired with this Lesson: planner.Next advances straight to the paired lab.
            AdvanceModularStateCursor(topic, progress, state, date);
        }
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public void SkipLab(StudyTopic topic, StudyProgress progress, string labId, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.SkippedLabIds.Add(labId);
        state.RemedialLabIds.Remove(labId);

        progress.LabProgress.TryGetValue(labId, out var existing);
        var now = DateTimeOffset.UtcNow;
        progress.LabProgress[labId] = new UserLabProgress
        {
            ChapterId = topic.Id,
            LabId = labId,
            Status = LabProgressStatus.Skipped,
            CurrentStep = existing?.CurrentStep ?? 0,
            PredictAnswer = existing?.PredictAnswer ?? "",
            CompletedCheckpoints = [.. (existing?.CompletedCheckpoints ?? [])],
            SpentSeconds = existing?.SpentSeconds ?? 0,
            RemainingEstimatedMinutes = 0,
            ReadmeLogDraft = existing?.ReadmeLogDraft ?? "",
            StartedAt = existing?.StartedAt ?? now,
            CompletedAt = now,
            UpdatedAt = now,
            CompletedOnce = existing?.CompletedOnce == true
        };

        CloseOpenWithoutCompletion(state);
        AdvanceModularStateCursor(topic, progress, state, date);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public void SkipChapter(StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.Skipped = true;
        state.WeakReviewPending = false;
        state.WeakReviewStep = 0;
        state.ReviewOn = null;
        state.RemedialLessonResumeIndices.Clear();
        state.RemedialLabIds.Clear();
        state.RemedialReturnToInterview = false;
        CloseOpenWithoutCompletion(state);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    static void CloseOpenWithoutCompletion(StudyTopicProgress state)
    {
        state.Open = false;
        state.Help = 0;
        state.ActiveSince = null;
        state.ActiveOn = null;
        state.ActiveLabId = null;
    }

    public void AdvanceModularStateCursor(StudyTopic topic, StudyProgress progress, StudyTopicProgress state, DateOnly date)
    {
        var nextTask = planner.Next(topic, progress, date);
        if (nextTask is null && state.WeakReviewPending)
            nextTask = planner.NextPendingRemedialStep(topic, progress, state);
        if (nextTask is null)
        {
            state.Stage = state.Mastered || state.EverMastered || state.WeakReviewPending
                ? StudyStage.Review
                : StudyStage.Assessment;
            state.ActiveLabId = null;
            return;
        }

        state.Stage = nextTask.Stage;
        if (nextTask.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = nextTask.LessonPosition;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(nextTask.LessonPosition);
            state.ActiveLabId = null;
        }
        else if (nextTask.Stage == StudyStage.PracticalLab)
        {
            state.ActiveLabId = nextTask.LabId;
        }
        else
        {
            state.ActiveLabId = null;
        }
    }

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
            var labId = state.ActiveLabId ?? topic.Source.OrderedPracticalLabs().FirstOrDefault()?.Id;
            var isOptionalSuggestedLab = !string.IsNullOrWhiteSpace(labId) &&
                !state.RemedialLabIds.Contains(labId) &&
                ProgressMigrator.IsLabSuggestedOptional(topic.Source, progress, labId);
            var creditedMinutes = 0;
            if (!string.IsNullOrWhiteSpace(labId))
            {
                var lab = topic.Source.FindLab(labId);
                progress.LabProgress.TryGetValue(labId, out var existing);
                var hadSavedProgress = existing is { Status: LabProgressStatus.InProgress, RemainingEstimatedMinutes: 0 } &&
                    (existing.SpentSeconds > 0 || existing.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(existing.PredictAnswer) || !string.IsNullOrWhiteSpace(existing.ReadmeLogDraft) || existing.StartedAt is not null);
                creditedMinutes = existing?.RemainingEstimatedMinutes > 0
                    ? existing.RemainingEstimatedMinutes
                    : hadSavedProgress
                        ? 1
                        : lab?.EstimatedMinutes > 0 ? lab.EstimatedMinutes : 15;

                progress.LabProgress[labId] = new UserLabProgress
                {
                    ChapterId = topic.Id,
                    LabId = labId,
                    Status = LabProgressStatus.Completed,
                    CurrentStep = existing?.CurrentStep ?? 0,
                    PredictAnswer = existing?.PredictAnswer ?? "",
                    CompletedCheckpoints = existing?.CompletedCheckpoints is { Count: > 0 } cp
                        ? [.. cp]
                        : ["predict", "run", "investigate", "modify", "make"],
                    SpentSeconds = (existing?.SpentSeconds ?? 0) + Elapsed(state, now),
                    RemainingEstimatedMinutes = 0,
                    ReadmeLogDraft = existing?.ReadmeLogDraft ?? "",
                    StartedAt = existing?.StartedAt ?? now,
                    CompletedAt = existing?.CompletedAt ?? now,
                    UpdatedAt = now,
                    CompletedOnce = true
                };

                state.RemedialLabIds.Remove(labId);
            }

            Finish(state, date, now, state.Mastered ? StudyStage.Review : StudyStage.PracticalLab, labId, creditedMinutes, countsTowardDailyBudget: !isOptionalSuggestedLab);
            if (!state.Mastered)
                AdvanceModularStateCursor(topic, progress, state, date);
            if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            return null;
        }

        if (state.Stage == StudyStage.Lesson)
        {
            var lessonMinutes = planner.Task(topic, StudyStage.Lesson, state.LessonPosition).Minutes;
            if (topic.Source.IsModularV4)
            {
                var currentResumeIdx = topic.Source.GetSessionResumeIndex(state.LessonPosition);
                state.RemedialLessonResumeIndices.Remove(currentResumeIdx);
                Finish(state, date, now, StudyStage.Lesson, creditedMinutes: lessonMinutes);
                AdvanceModularStateCursor(topic, progress, state, date);
                if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
                return null;
            }

            var nextPos = topic.Source.NextActiveSessionPosition(state.LessonPosition);
            Finish(state, date, now, nextPos is not null ? StudyStage.Lesson : StudyStage.Practice, creditedMinutes: lessonMinutes);
            if (nextPos is { } np)
            {
                state.LessonPosition = np;
                state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(np);
            }
            if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            return null;
        }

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
        if (state.Mastered)
        {
            state.EverMastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
        }
        else if (wasPreviouslyMastered)
        {
            state.WeakReviewPending = true;
        }
        UpdateReviewSchedule(topic, state, date, wasPreviouslyMastered, wasWeakRemedial);
        Finish(state, date, now, state.Mastered ? StudyStage.Review : StudyStage.Recovery,
            creditedMinutes: planner.Task(topic, state.Stage).Minutes);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
        return result;
    }

    static readonly int[] ReviewIntervalDays = [3, 10, 25, 60];

    internal static void UpdateReviewSchedule(
        StudyTopic topic,
        StudyTopicProgress state,
        DateOnly date,
        bool wasPreviouslyMastered = false,
        bool wasWeakRemedial = false)
    {
        if (!state.Mastered)
        {
            state.ReviewOn = null;
            state.ReviewStep = 0;
            return;
        }

        if (!topic.CanAssess(state.Attempts.Count))
        {
            state.ReviewOn = null;
            return;
        }

        if (wasPreviouslyMastered && !wasWeakRemedial && state.Stage == StudyStage.Review &&
            state.ReviewOn is { } scheduledOn && date < scheduledOn)
        {
            return;
        }

        // First-time mastery OR recovery from a WeakReview lapse restarts at Step 0 (+3d);
        // only scheduled periodic reviews advance through +3/+10/+25/+60d.
        var advanceScheduledReview = wasPreviouslyMastered && !wasWeakRemedial && state.Stage == StudyStage.Review;
        state.ReviewStep = advanceScheduledReview
            ? Math.Min(state.ReviewStep + 1, ReviewIntervalDays.Length - 1)
            : 0;

        state.ReviewOn = date.AddDays(ReviewIntervalDays[Math.Clamp(state.ReviewStep, 0, ReviewIntervalDays.Length - 1)]);
    }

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
