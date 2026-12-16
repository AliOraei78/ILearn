using ILearn.Features.Study.Interview;
using ILearn.Features.Study.Session;
using Microsoft.Extensions.Logging;

namespace ILearn.Features.Study;

public partial class Study
{
    async Task<(bool Saved, string? Notice)> SavePaused()
    {
        if (activeTopic is not { } topic || Current?.ActiveSince is null)
        {
            ResetSessionUiState();
            return (true, null);
        }

        if (!await Update((data, now) => Workflow.PauseActiveSession(
            data, topic, today, now, ToWorkflowLabDraft(pendingLabDraft), answers, pendingInterviewDraft)))
            return (false, null);

        ResetSessionUiState();
        return (true, null);
    }

    Task Start(StudyTopic topic) =>
        Start(topic, new StudyStartOptions());

    Task StartTask(StudyTask task, bool allowOutsideBudget = false) =>
        Start(task.Topic, new StudyStartOptions(
            AllowOutsideBudget: allowOutsideBudget,
            AllowOutsideActivePaths: Data?.Settings?.Paths.Contains(task.Topic.Path) != true,
            LessonPosition: task.Stage == StudyStage.Lesson ? task.LessonPosition : null,
            LabId: task.Stage == StudyStage.PracticalLab ? task.LabId : null));

    Task StartFromReviewOrProgress(StudyTopic topic) =>
        Start(topic, new StudyStartOptions(AllowOutsideActivePaths: Data?.Settings?.Paths.Contains(topic.Path) != true));

    async Task Start(StudyTopic topic, StudyStartOptions options)
    {
        if (!options.TestOut && string.IsNullOrWhiteSpace(options.LabId) &&
            Content.Courses.FirstOrDefault(c => c.Id == topic.Path) is { } course &&
            Data is not null &&
            CoursePlacementService.NeedsCoursePlacement(course, Data))
        {
            placementCourseId = course.Id;
            notice = "برای شروع مسیر، تعیین سطح را انجام بده یا گزینهٔ «تازه‌کارم» را انتخاب کن.";
            await SetView("placement");
            return;
        }

        var wasBudgetBlocked = false;
        if (!await Update((data, now) =>
        {
            try
            {
                Sessions.Start(data, topic, today, now, options);
            }
            catch (StudyStartBlockedException) when (!options.AllowOutsideBudget)
            {
                wasBudgetBlocked = true;
                throw;
            }
        }))
        {
            if (wasBudgetBlocked)
                budgetBlockedStart = (topic, options);
            return;
        }

        pendingLabDraft = null;
        pendingInterviewDraft = null;
        lastReviewUpdate = null;
        activeTopic = topic;
        activeIsTestOut = options.TestOut;
        transientTestOutState = options.TestOut ? new StudyTopicProgress { Stage = StudyStage.Assessment } : null;
        interviewResultActive = false;
        ResetAnswers();
        coach = null;
        view = "session";
        focusSession = true;
    }

    Task RetryOutsideBudget() =>
        budgetBlockedStart is { } blocked
            ? Start(blocked.Topic, blocked.Options with { AllowOutsideBudget = true })
            : Task.CompletedTask;

    void ChangeLabDraft(PracticalLabView.LabCheckpointSaveRequest draft) => pendingLabDraft = draft;
    void ChangeInterviewDraft(string[]? draft) => pendingInterviewDraft = draft;

    void ResetAnswers() => answers = Enumerable.Range(0, Questions.Length)
        .Select(index => Current!.Draft.ElementAtOrDefault(index) ?? "")
        .ToArray();

    void ResetSessionUiState()
    {
        pendingLabDraft = null;
        pendingInterviewDraft = null;
        activeTopic = null;
        activeIsTestOut = false;
        transientTestOutState = null;
        interviewResultActive = false;
        lastReviewUpdate = null;
        coach = null;
    }

    static StudyLabDraftInput? ToWorkflowLabDraft(PracticalLabView.LabCheckpointSaveRequest? draft) =>
        draft is null
            ? null
            : new(draft.LabId, draft.CurrentStep, draft.PredictAnswer, draft.CompletedCheckpoints, draft.ReadmeLogDraft);

    async Task Submit()
    {
        if (activeTopic is not { } topic || Current is not { } currentBefore) return;
        var questions = Questions;
        var submittedStage = currentBefore.Stage;
        StudySubmitOutcome? outcome = null;

        if (!await Update((data, now) => outcome = Workflow.SubmitActiveStep(data, topic, today, now, answers)))
            return;
        if (outcome is null) return;

        notice = StudyNoticeFormatter.FormatStepSubmit(topic, submittedStage, outcome, DailyPlan);
        if (outcome.Attempt is { } result)
            lastReview = (result, questions);

        if (outcome.SessionStillOpen)
        {
            ResetAnswers();
            coach = null;
            focusSession = true;
            return;
        }

        if (Data?.Topics.GetValueOrDefault(topic.Id) is { Mastered: false })
            continueTopic = topic;
        ResetSessionUiState();
        await SetView("today");
    }

    async Task Hint()
    {
        if (activeTopic is not { } topic) return;
        await Update((data, _) =>
        {
            StudySessionEngine.Draft(topic, data.Topics[topic.Id], answers);
            StudySessionEngine.Help(topic, data.Topics[topic.Id]);
        });
    }

    async Task AskCoach()
    {
        if (activeTopic is not { } topic || Current is not { } current || !StudyHintProvider.AllowsHelp(current.Stage) || busy) return;
        var skills = string.Join("، ", Questions.Select(q => q.Skill));
        var reply = await RequestModel(topic, $"دربارهٔ {skills} یک راهنمای مفهومی کوتاه بده. از نمونهٔ دیگری استفاده کن.",
            "مربی آنلاین فعلاً در دسترس نیست. راهنمای همین درس را می‌توانی باز کنی.");
        if (reply is null) return;
        if (await Update((data, _) =>
        {
            StudySessionEngine.Draft(topic, data.Topics[topic.Id], answers);
            StudySessionEngine.Help(topic, data.Topics[topic.Id], model: true);
        })) coach = reply;
    }

    async Task<string?> RequestModel(StudyTopic topic, string request, string unavailable)
    {
        busy = true;
        askingCoach = true;
        error = null;
        try
        {
            return await Tutor.Reply(new(topic.Title, topic.Goal), request, [], lifetime.Token);
        }
        catch (Exception ex) when (ex is not OperationCanceledException || !lifetime.IsCancellationRequested)
        {
            Logger.LogWarning(ex, "Study coach unavailable.");
            error = unavailable;
        }
        catch (OperationCanceledException) { }
        finally
        {
            askingCoach = false;
            busy = false;
        }
        return null;
    }

    async Task SubmitSelfCheckPlacement(Course course, IReadOnlyDictionary<string, SelfCheckChoice> choices)
    {
        CoursePlacementResult? placement = null;
        if (!await Update((data, now) =>
        {
            placement = Placements.RecordSelfCheckPlacement(course, data, choices, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        if (placement is { } res)
            notice = $"مسیر شخصی ثبت شد: {PersianDates.ToPersianDigits(res.RecommendedReviewTopics.Length)} فصل Test-Out/Skip و {PersianDates.ToPersianDigits(res.RecommendedNewTopics.Length)} فصل آموزش کامل.";
    }

    Task SkipBriefingStep(StudyTopic topic, bool stayInPreview = false) =>
        ExecuteSkipAsync(topic, StudySkipTarget.Briefing, 0, null, stayInPreview);

    Task SkipLessonStep(StudyTopic topic, int lessonPosition, bool stayInPreview = false) =>
        ExecuteSkipAsync(topic, StudySkipTarget.Lesson, lessonPosition, null, stayInPreview);

    Task SkipLabStep(StudyTopic topic, string labId, bool stayInPreview = false) =>
        ExecuteSkipAsync(topic, StudySkipTarget.Lab, 0, labId, stayInPreview);

    async Task ExecuteSkipAsync(StudyTopic topic, StudySkipTarget target, int lessonPosition, string? labId, bool stayInPreview)
    {
        StudySkipOutcome? outcome = null;
        if (!await Update((data, now) =>
            outcome = Workflow.SkipAndAdvance(data, topic, today, now, target, lessonPosition, labId, autoContinue: !stayInPreview)))
            return;
        if (outcome is null) return;

        if (target == StudySkipTarget.Lab) pendingLabDraft = null;
        if (stayInPreview)
        {
            notice = StudyNoticeFormatter.FormatSkip(target, outcome, stayInPreview: true);
            return;
        }

        pendingLabDraft = null;
        interviewResultActive = false;
        lastReviewUpdate = null;
        coach = null;
        if (outcome.ContinuedInSession)
        {
            activeTopic = topic;
            focusSession = true;
            ResetAnswers();
        }
        else
        {
            activeIsTestOut = false;
            activeTopic = null;
            await SetView("today");
        }
        notice = StudyNoticeFormatter.FormatSkip(target, outcome, stayInPreview: false);
    }

    async Task SkipChapterStep(StudyTopic topic)
    {
        if (!await Update((data, now) =>
        {
            Sessions.SkipChapter(topic, data, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        ResetSessionUiState();
        await SetView("paths");
        notice = $"فصل «{topic.Title}» Skip شد و پیش‌نیازهای بعدی آن باز شدند ✓";
    }

    async Task StartTestOutStep(StudyTopic topic)
    {
        if (Data?.Settings is null)
        {
            notice = "برای ثبت نتیجهٔ Test-Out و چیدمان تقویم مرور، ابتدا برنامهٔ یادگیری را بساز.";
            await SetView("settings");
            return;
        }
        await Start(topic, new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true, TestOut: true));
    }

    async Task SaveLabCheckpointStep(StudyTopic topic, PracticalLabView.LabCheckpointSaveRequest req)
    {
        if (!await Update((data, now) =>
        {
            Sessions.SaveLabCheckpoint(topic, data, req.LabId, req.CurrentStep, req.PredictAnswer,
                req.CompletedCheckpoints, req.ReadmeLogDraft, req.MinutesWorkedToday, today, now, req.PauseForToday);
            if (req.PauseForToday)
                StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        pendingLabDraft = null;
        interviewResultActive = false;
        if (!req.PauseForToday)
        {
            activeTopic = topic;
            notice = "پیش‌نویس و چک‌پوینت‌های آزمایشگاه ذخیره شد ✓";
            return;
        }

        ResetSessionUiState();
        await SetView("today");
        notice = "پیشرفت آزمایشگاه ذخیره شد و بقیهٔ زمان روی برنامهٔ بعدی قرار گرفت ✓";
    }

    async Task CompleteLabStep(StudyTopic topic, PracticalLabView.LabCheckpointSaveRequest req)
    {
        StudyLabCompleteOutcome? outcome = null;
        if (!await Update((data, now) =>
            outcome = Workflow.CompletePracticalLab(data, topic, today, now, ToWorkflowLabDraft(req)!)))
            return;
        if (outcome is null) return;

        pendingLabDraft = null;
        pendingInterviewDraft = null;
        interviewResultActive = false;
        notice = StudyNoticeFormatter.FormatLabComplete(outcome);

        if (outcome.ContinuedInSession)
        {
            activeTopic = topic;
            focusSession = true;
            coach = null;
            ResetAnswers();
            return;
        }

        if (outcome.HasNextStepForTopic)
            continueTopic = topic;
        activeIsTestOut = false;
        activeTopic = null;
        coach = null;
        await SetView("today");
    }

    async Task SkipUnmetPrerequisitesAfterTestOut(StudyTopic topic)
    {
        var count = 0;
        if (!await Update((data, now) =>
        {
            count = Interviews.ApplyTestOutPrerequisiteSkip(topic, data, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;
        activeIsTestOut = false;
        interviewResultActive = false;
        notice = $"{PersianDates.ToPersianDigits(count)} پیش‌نیاز بازنشدهٔ این فصل با یک کلیک Skip شد ✓";
    }

    Task JumpToRemedialLesson(StudyTopic topic, int lessonPosition) =>
        Start(topic, new StudyStartOptions(TestOut: false, AllowOutsideBudget: true, AllowOutsideActivePaths: true, LessonPosition: lessonPosition));

    Task JumpToRemedialLab(StudyTopic topic, string labId) =>
        Start(topic, new StudyStartOptions(TestOut: false, AllowOutsideBudget: true, AllowOutsideActivePaths: true, LabId: labId));

    async Task SkipCoursePlacementAsBeginner(Course course)
    {
        if (!await Update((data, now) =>
        {
            Placements.RecordBeginnerPlacement(course, data, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        await Show("today");
        notice = "فصل «شروع از صفر» در برنامهٔ امروز آماده است. از اجرای اولین برنامه شروع کن.";
    }

    async Task OpenPlacementForCourse(Course course)
    {
        placementCourseId = course.Id;
        await SetView("placement");
    }

    async Task SetTopicStudyMode(StudyTopic topic, TopicStudyMode mode)
    {
        if (!await Update((data, _) =>
        {
            CoursePlacementService.SetTopicMode(data, topic, mode);
            if (data.Settings is not null)
                Planner.SyncDayPlan(data, today);
        })) return;
        notice = null;
    }

    async Task JumpToSimulator(StudyTopic topic)
    {
        if (Data is null) return;
        if (Data.Settings is null)
        {
            notice = "برای ثبت شبیه‌ساز مصاحبه و زمان‌بندی خودکار تقویم، ابتدا برنامهٔ یادگیری را بساز.";
            await SetView("settings");
            return;
        }
        if (Content.Courses.FirstOrDefault(c => c.Id == topic.Path) is { } course &&
            CoursePlacementService.NeedsCoursePlacement(course, Data))
        {
            await OpenPlacementForCourse(course);
            return;
        }
        if (!await Update((data, now) => Interviews.JumpToInterviewSimulator(topic, data, today, now))) return;

        pendingLabDraft = null;
        pendingInterviewDraft = null;
        lastReviewUpdate = null;
        activeTopic = topic;
        activeIsTestOut = false;
        interviewResultActive = false;
        ResetAnswers();
        coach = null;
        view = "session";
        focusSession = true;
    }

    async Task RecordInterviewSimulation(StudyTopic topic, InterviewSubmissionPayload payload)
    {
        if (Data?.Settings is null)
        {
            notice = "برای ثبت نتیجهٔ شبیه‌ساز مصاحبه در تقویم مرور، ابتدا برنامهٔ یادگیری را بساز.";
            await SetView("settings");
            return;
        }

        StudyInterviewOutcome? outcome = null;
        var isSessionReview = activeTopic?.Id == topic.Id && Current?.Stage == StudyStage.Review;
        var input = new StudyInterviewInput(
            payload.MainAnswer,
            payload.FollowUpAnswers,
            payload.Score,
            payload.EvaluationMode,
            payload.Summary,
            payload.MetCriteria,
            payload.MissedCriteria,
            payload.DetectedRedFlags,
            payload.NextHint,
            payload.ScenarioIndex,
            payload.ElapsedSeconds,
            payload.CountAsOfficialReview,
            activeIsTestOut,
            isSessionReview);

        if (!await Update((data, now) => outcome = Workflow.SubmitInterview(data, topic, today, now, input)))
            return;

        pendingInterviewDraft = null;
        if (outcome is null) return;

        var topicState = Data.Topics.GetValueOrDefault(topic.Id);
        lastReviewUpdate = outcome.IsOfficialAttempt ? outcome.ReviewUpdate : null;
        notice = StudyNoticeFormatter.FormatInterview(topic, topicState, outcome);

        if (!outcome.IsOfficialAttempt)
            return;

        if (outcome.Record.Passed)
        {
            interviewResultActive = (outcome.HasUnmetPrerequisites || outcome.ReviewUpdate is not null) && activeTopic?.Id == topic.Id && view == "session";
            activeIsTestOut = outcome.HasUnmetPrerequisites && activeTopic?.Id == topic.Id && view == "session";
            if (!activeIsTestOut) transientTestOutState = null;
            if (Plan.FirstOrDefault() is { } nextStep && nextStep.Topic.Id != topic.Id)
                continueTopic = nextStep.Topic;
        }
        else if (topic.Source.JobReady?.IsFoundationPrimer == true && topicState?.Stage == StudyStage.Practice)
        {
            interviewResultActive = false;
            activeIsTestOut = false;
            continueTopic = topic;
            activeTopic = null;
            await SetView("today");
        }
        else
        {
            interviewResultActive = activeTopic?.Id == topic.Id && view == "session";
        }
    }

    async Task<IReadOnlyDictionary<string, (int PreviousInterval, int NewInterval, DateOnly? NextReviewOn, bool WasWeak)>?> CompleteBlindMock(
        IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results)
    {
        if (Data is null || results.Count == 0) return null;
        var before = results
            .Select(r => r.Topic.Id)
            .Distinct(StringComparer.Ordinal)
            .ToDictionary(
                id => id,
                id =>
                {
                    var st = Data.Topics.GetValueOrDefault(id);
                    return (Interval: st?.ReviewIntervalDays ?? 0, ReviewOn: st?.ReviewOn, Weak: st?.WeakReviewPending ?? false);
                },
                StringComparer.Ordinal);
        var scheduledWeakCount = 0;
        var effectivePass = EffectivePassThreshold;
        var failedCount = results.Count(r =>
        {
            var flags = r.Record.DetectedRedFlags ?? [];
            var score = flags.Length > 0 ? Math.Min(Math.Clamp(r.Record.Score, 0, 100), Math.Max(0, effectivePass - 6)) : Math.Clamp(r.Record.Score, 0, 100);
            return !(r.Record.Passed && InterviewEvaluationResult.IsPassed(score, flags, effectivePass));
        });
        if (!await Update((data, now) => scheduledWeakCount = Interviews.RecordMockInterviewBatch(data, today, results, now: now)))
            return null;
        notice = StudyNoticeFormatter.FormatBlindMockResult(results.Count, failedCount, scheduledWeakCount);

        var summary = new Dictionary<string, (int PreviousInterval, int NewInterval, DateOnly? NextReviewOn, bool WasWeak)>(StringComparer.Ordinal);
        foreach (var (id, prev) in before)
        {
            var after = Data?.Topics.GetValueOrDefault(id);
            if (after is null) continue;
            if (after.ReviewOn != prev.ReviewOn || after.ReviewIntervalDays != prev.Interval || after.WeakReviewPending != prev.Weak)
                summary[id] = (prev.Interval, after.ReviewIntervalDays, after.ReviewOn, after.WeakReviewPending);
        }
        return summary;
    }
}
