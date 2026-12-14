using ILearn.Features.Study.Calendar;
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
            activeTopic = null;
            activeIsTestOut = false;
            interviewResultActive = false;
            coach = null;
            return (true, null);
        }
        if (!await Update((data, now) =>
        {
            var state = data.Topics[topic.Id];
            if (state.Stage == StudyStage.PracticalLab &&
                pendingLabDraft is { } labDraft &&
                string.Equals(labDraft.LabId, state.ActiveLabId, StringComparison.Ordinal))
            {
                Sessions.SaveLabCheckpoint(
                    topic,
                    data,
                    labDraft.LabId,
                    labDraft.CurrentStep,
                    labDraft.PredictAnswer,
                    labDraft.CompletedCheckpoints,
                    labDraft.ReadmeLogDraft,
                    minutesWorkedToday: 0,
                    date: today,
                    now: now,
                    pauseForToday: false);
            }
            StudySessionEngine.Draft(topic, state, answers);
            if (topic.Source.IsModularV4 &&
                state.Stage is StudyStage.Assessment or StudyStage.Review &&
                pendingInterviewDraft is { Length: >= 2 } interviewDraft)
            {
                state.Draft = [.. interviewDraft];
            }
            SaveGuidedDrafts(topic, state);
            var elapsedBeforePause = StudySessionEngine.Elapsed(state, now);
            var hadMeaningfulWork = elapsedBeforePause >= 30 ||
                                    (state.Stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(state.ActiveLabId) &&
                                     StudyPlanner.HasMeaningfulLabProgress(topic, state.ActiveLabId, data)) ||
                                    (state.Stage is StudyStage.Assessment or StudyStage.Review &&
                                     (pendingInterviewDraft?.Any(s => !string.IsNullOrWhiteSpace(s)) == true ||
                                      state.Draft.Any(s => !string.IsNullOrWhiteSpace(s)))) ||
                                    guidedDrafts.Count > 0;
            var activeStage = state.Stage;
            var activePos = state.LessonPosition;
            var activeLab = state.ActiveLabId;

            StudySessionEngine.Pause(state, now);
            if (!hadMeaningfulWork && topic.Source.IsModularV4 && !state.Mastered)
            {
                var savedOpen = state.Open;
                var savedLabId = state.ActiveLabId;
                state.Open = false;
                state.ActiveLabId = null;
                var canonicalNext = Planner.Next(topic, data, today);
                var isCanonicalStep = canonicalNext is not null &&
                    canonicalNext.Stage == activeStage &&
                    (activeStage != StudyStage.Lesson || canonicalNext.LessonPosition == activePos) &&
                    (activeStage != StudyStage.PracticalLab || string.Equals(canonicalNext.LabId, activeLab, StringComparison.Ordinal));
                if (isCanonicalStep)
                {
                    state.Open = savedOpen;
                    state.ActiveLabId = savedLabId;
                }
                else
                {
                    Sessions.AdvanceModularStateCursor(topic, data, state, today);
                }
            }
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return (false, null);
        pendingLabDraft = null;
        pendingInterviewDraft = null;
        guidedDrafts.Clear();
        activeTopic = null;
        activeIsTestOut = false;
        transientTestOutState = null;
        interviewResultActive = false;
        coach = null;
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

    Task StartFromReviewOrProgress(StudyTopic topic)
    {
        var outsidePaths = Data?.Settings?.Paths.Contains(topic.Path) != true;
        return Start(topic, new StudyStartOptions(AllowOutsideActivePaths: outsidePaths));
    }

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
        guidedDrafts.Clear();
        activeTopic = topic;
        activeIsTestOut = options.TestOut;
        transientTestOutState = options.TestOut ? new StudyTopicProgress { Stage = StudyStage.Assessment } : null;
        interviewResultActive = false;
        ResetAnswers();
        coach = null;
        view = "session";
        focusSession = true;
    }

    Task RetryOutsideBudget()
    {
        if (budgetBlockedStart is not { } blocked) return Task.CompletedTask;
        return Start(blocked.Topic, blocked.Options with { AllowOutsideBudget = true });
    }

    void ChangeLabDraft(PracticalLabView.LabCheckpointSaveRequest draft) => pendingLabDraft = draft;

    void ChangeInterviewDraft(string[]? draft) => pendingInterviewDraft = draft;

    void ChangeGuidedResponse(string id, StudyGuidedResponse response) => guidedDrafts[id] = response;

    async Task<bool> SaveGuidedResponse(string id, StudyGuidedResponse response)
    {
        if (activeTopic is not { } topic) return false;
        var saving = Update((data, _) => GuidedResponseValidator.Record(topic, data.Topics[topic.Id], id, response));
        StateHasChanged();
        var saved = await saving;
        if (saved) guidedDrafts.Remove(id);
        StateHasChanged();
        return saved;
    }

    void SaveGuidedDrafts(StudyTopic topic, StudyTopicProgress state)
    {
        foreach (var (id, response) in guidedDrafts)
            GuidedResponseValidator.Record(topic, state, id, response);
    }

    void ResetAnswers() => answers = Enumerable.Range(0, Questions.Length)
        .Select(index => Current!.Draft.ElementAtOrDefault(index) ?? "")
        .ToArray();

    async Task Submit()
    {
        if (activeTopic is not { } topic || Current is not { } currentBefore) return;
        var questions = Questions;
        var submittedStage = currentBefore.Stage;
        var wasCompletedBefore = Data is not null && StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted;
        var wasRestDay = Data is { Settings: not null } && StudyScheduleSettings.Budget(Data, today) == 0;
        StudyAttempt? result = null;
        StudyExtraRewardResult? extraReward = null;
        if (!await Update((data, now) =>
        {
            var state = data.Topics[topic.Id];
            StudySessionEngine.Draft(topic, state, answers);
            SaveGuidedDrafts(topic, state);
            result = Sessions.Submit(topic, data, today, now);
            var succeededStep = result is null || result.Passed;
            if (succeededStep && (wasCompletedBefore || wasRestDay))
                extraReward = StudyTracker.RecordOfficialExtra(data, Planner, today, now, topic, submittedStage);
            if (result is null && topic.Source.IsModularV4 && submittedStage is StudyStage.ChapterBriefing or StudyStage.Lesson)
            {
                var freshDaily = Planner.BuildDailyPlan(data, today);
                var stAfter = data.Topics.GetValueOrDefault(topic.Id);
                var isLockedOrRemedial = stAfter is not null &&
                    (!Planner.Unlocked(topic, data) || stAfter.RemedialLessonResumeIndices.Count > 0 || stAfter.RemedialLabIds.Count > 0 || stAfter.RemedialReturnToInterview);
                var isOutsideActivePath = data.Settings?.Paths.Contains(topic.Path) != true;
                if (Planner.Next(topic, data, today) is { } nextStep &&
                    nextStep.Topic.Id == topic.Id &&
                    (isLockedOrRemedial ||
                     (isOutsideActivePath
                         ? !freshDaily.IsRestDay && nextStep.Minutes <= freshDaily.RemainingBudgetMinutes
                         : freshDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextStep.Key))))
                {
                    Sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true));
                }
            }
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;
        guidedDrafts.Clear();

        notice = result switch
        {
            null when submittedStage == StudyStage.ChapterBriefing =>
                "معارفهٔ فصل تمام شد. درس اول آماده است.",
            null when submittedStage == StudyStage.PracticalLab =>
                "آزمایشگاه عملی ثبت شد ✓",
            null when Current?.Stage == StudyStage.PracticalLab =>
                "این درس ثبت شد. آزمایشگاه عملی هم‌تراز آن آماده است.",
            null when Current?.Stage == StudyStage.Lesson => DailyPlan is { RemainingCount: > 0 }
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
            notice += $" امتیاز {PersianDates.ToPersianDigits(result.Score)} از ۱۰۰.";
        if (extraReward is { Recorded: true } reward)
            notice += $" {reward.Message}";
        else if (!wasCompletedBefore && Data is not null &&
                 StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted)
            notice += " برنامهٔ امروزت تیک خورد ✓";
        if (result is not null) lastReview = (result, questions);
        if (Current?.Open == true)
        {
            ResetAnswers();
            coach = null;
            focusSession = true;
        }
        else
        {
            if (Data?.Topics.GetValueOrDefault(topic.Id) is { Mastered: false })
                continueTopic = topic;
            activeTopic = null;
            activeIsTestOut = false;
            interviewResultActive = false;
            coach = null;
            await SetView("today");
        }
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
        {
            notice = $"مسیر شخصی ثبت شد: {PersianDates.ToPersianDigits(res.RecommendedReviewTopics.Length)} فصل Test-Out/Skip و {PersianDates.ToPersianDigits(res.RecommendedNewTopics.Length)} فصل آموزش کامل.";
        }
    }

    async Task SkipBriefingStep(StudyTopic topic, bool stayInPreview = false)
    {
        var continued = false;
        if (!await Update((data, now) =>
        {
            Sessions.SkipBriefing(topic, data, today);
            var nextAfterSkip = Planner.Next(topic, data, today);
            var skipDaily = Planner.BuildDailyPlan(data, today);
            if (!stayInPreview && nextAfterSkip is not null &&
                !skipDaily.IsRestDay &&
                skipDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextAfterSkip.Key))
            {
                Sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: false, AllowOutsideActivePaths: true));
                continued = true;
            }
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        if (stayInPreview)
        {
            notice = "معارفهٔ فصل Skip شد و آموزش از بخش اول آماده است.";
            return;
        }

        if (continued)
        {
            pendingLabDraft = null;
            interviewResultActive = false;
            activeTopic = topic;
            focusSession = true;
            coach = null;
            ResetAnswers();
            notice = "معارفهٔ فصل Skip شد و وارد درس اول شدی.";
        }
        else
        {
            pendingLabDraft = null;
            interviewResultActive = false;
            activeIsTestOut = false;
            activeTopic = null;
            coach = null;
            await SetView("today");
            notice = "معارفهٔ فصل Skip شد.";
        }
    }

    async Task SkipLessonStep(StudyTopic topic, int lessonPosition, bool stayInPreview = false)
    {
        var continued = false;
        if (!await Update((data, now) =>
        {
            Sessions.SkipLesson(topic, data, lessonPosition, today);
            var nextAfterSkip = Planner.Next(topic, data, today);
            var skipDaily = Planner.BuildDailyPlan(data, today);
            if (!stayInPreview && nextAfterSkip is not null &&
                !skipDaily.IsRestDay &&
                skipDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextAfterSkip.Key))
            {
                Sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: false, AllowOutsideActivePaths: true));
                continued = true;
            }
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        if (stayInPreview)
        {
            notice = "این درس Skip شد؛ آزمایشگاه عملی مرتبط با آن بدون تغییر فعال است.";
            return;
        }

        if (continued)
        {
            pendingLabDraft = null;
            interviewResultActive = false;
            activeTopic = topic;
            focusSession = true;
            coach = null;
            ResetAnswers();
            notice = Current?.Stage == StudyStage.PracticalLab
                ? "این درس Skip شد؛ آزمایشگاه عملی مرتبط با آن برای تمرین فعال است."
                : "این درس Skip شد و به گام بعدی رفتی.";
        }
        else
        {
            pendingLabDraft = null;
            interviewResultActive = false;
            activeIsTestOut = false;
            activeTopic = null;
            coach = null;
            await SetView("today");
            notice = "درس Skip شد.";
        }
    }

    async Task SkipLabStep(StudyTopic topic, string labId, bool stayInPreview = false)
    {
        var continued = false;
        if (!await Update((data, now) =>
        {
            Sessions.SkipLab(topic, data, labId, today);
            var nextAfterSkip = Planner.Next(topic, data, today);
            var skipDaily = Planner.BuildDailyPlan(data, today);
            if (!stayInPreview && nextAfterSkip is not null &&
                !skipDaily.IsRestDay &&
                skipDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextAfterSkip.Key))
            {
                Sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: false, AllowOutsideActivePaths: true));
                continued = true;
            }
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        pendingLabDraft = null;
        if (stayInPreview)
        {
            notice = "آزمایشگاه Skip شد و وضعیت فصل به‌روز گردید.";
            return;
        }

        if (continued)
        {
            interviewResultActive = false;
            activeTopic = topic;
            focusSession = true;
            coach = null;
            ResetAnswers();
            notice = "آزمایشگاه Skip شد و به گام بعدی رفتی.";
        }
        else
        {
            interviewResultActive = false;
            activeIsTestOut = false;
            activeTopic = null;
            coach = null;
            await SetView("today");
            notice = "آزمایشگاه Skip شد.";
        }
    }

    async Task SkipChapterStep(StudyTopic topic)
    {
        if (!await Update((data, now) =>
        {
            Sessions.SkipChapter(topic, data, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        activeTopic = null;
        activeIsTestOut = false;
        transientTestOutState = null;
        interviewResultActive = false;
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

        activeTopic = null;
        activeIsTestOut = false;
        transientTestOutState = null;
        interviewResultActive = false;
        coach = null;
        await SetView("today");
        notice = "پیشرفت آزمایشگاه ذخیره شد و بقیهٔ زمان روی برنامهٔ بعدی قرار گرفت ✓";
    }

    async Task CompleteLabStep(StudyTopic topic, PracticalLabView.LabCheckpointSaveRequest req)
    {
        var wasCompletedBefore = Data is not null && StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted;
        var wasRestDay = Data is { Settings: not null } && StudyScheduleSettings.Budget(Data, today) == 0;
        StudyExtraRewardResult? extraReward = null;
        var continued = false;

        if (!await Update((data, now) =>
        {
            if (data.LabProgress.TryGetValue(req.LabId, out var existing))
            {
                existing.CurrentStep = req.CurrentStep;
                existing.PredictAnswer = req.PredictAnswer;
                existing.CompletedCheckpoints = [.. req.CompletedCheckpoints];
                existing.ReadmeLogDraft = req.ReadmeLogDraft;
            }
            else
            {
                var lab = topic.Source.FindLab(req.LabId);
                data.LabProgress[req.LabId] = new UserLabProgress
                {
                    ChapterId = topic.Id,
                    LabId = req.LabId,
                    Status = LabProgressStatus.InProgress,
                    CurrentStep = req.CurrentStep,
                    PredictAnswer = req.PredictAnswer,
                    CompletedCheckpoints = [.. req.CompletedCheckpoints],
                    ReadmeLogDraft = req.ReadmeLogDraft,
                    RemainingEstimatedMinutes = lab?.EstimatedMinutes ?? 15,
                    StartedAt = now,
                    UpdatedAt = now
                };
            }

            Sessions.Submit(topic, data, today, now);
            if (wasCompletedBefore || wasRestDay)
                extraReward = StudyTracker.RecordOfficialExtra(data, Planner, today, now, topic, StudyStage.PracticalLab);

            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
            var freshDaily = Planner.BuildDailyPlan(data, today);
            var stAfter = data.Topics.GetValueOrDefault(topic.Id);
            var isLockedOrRemedial = stAfter is not null &&
                (!Planner.Unlocked(topic, data) || stAfter.RemedialLessonResumeIndices.Count > 0 || stAfter.RemedialLabIds.Count > 0 || stAfter.RemedialReturnToInterview);
            var isOutsideActivePath = data.Settings?.Paths.Contains(topic.Path) != true;
            if (Planner.Next(topic, data, today) is { } nextStep &&
                nextStep.Topic.Id == topic.Id &&
                (isLockedOrRemedial ||
                 (isOutsideActivePath
                     ? !freshDaily.IsRestDay && nextStep.Minutes <= freshDaily.RemainingBudgetMinutes
                     : freshDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextStep.Key))))
            {
                Sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true));
                StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
                continued = true;
            }
        })) return;

        pendingLabDraft = null;
        pendingInterviewDraft = null;
        interviewResultActive = false;
        notice = "آزمایشگاه عملی با موفقیت ثبت شد ✓";
        if (extraReward is { Recorded: true } reward)
            notice += $" {reward.Message}";

        if (continued)
        {
            activeTopic = topic;
            focusSession = true;
            coach = null;
            ResetAnswers();
        }
        else
        {
            if (Data is not null && Planner.Next(topic, Data, today) is not null)
                continueTopic = topic;
            activeIsTestOut = false;
            activeTopic = null;
            coach = null;
            await SetView("today");
        }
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
        notice = mode == TopicStudyMode.Review
            ? "حالت مرور سریع فعال شد: مستقیم به نکات عمیق، Red Flagها و شبیه‌ساز مصاحبه هدایت شدی."
            : "حالت مبحث جدید فعال شد: Big Picture، پیش‌نیازها و آموزش کامل گام‌به‌گام نمایش داده می‌شود.";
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
        if (!await Update((data, now) =>
        {
            Interviews.JumpToInterviewSimulator(topic, data, today, now);
        })) return;

        pendingLabDraft = null;
        pendingInterviewDraft = null;
        guidedDrafts.Clear();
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

        var wasCompletedBefore = StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted;
        var wasRestDay = StudyScheduleSettings.Budget(Data, today) == 0;
        InterviewSimulationRecord? record = null;
        StudyExtraRewardResult? extraReward = null;

        var topicStateBefore = Data.Topics.GetValueOrDefault(topic.Id);
        var isTestOutAttempt = (activeIsTestOut && topicStateBefore is not { EverMastered: true }) ||
            (!Planner.Unlocked(topic, Data) &&
             topicStateBefore is not { EverMastered: true } &&
             (topicStateBefore is { RemedialReturnToInterview: true } or { WeakReviewPending: true }));
        var isSessionReview = activeTopic?.Id == topic.Id && Current?.Stage == StudyStage.Review;
        var countAsOfficialReview = payload.CountAsOfficialReview && isSessionReview;
        var isOfficialAttempt = payload.ScenarioIndex == 0 || isTestOutAttempt || countAsOfficialReview;

        if (!await Update((data, now) =>
        {
            record = Interviews.SubmitInterviewSimulation(
                topic,
                data,
                today,
                now,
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
                countAsOfficialReview,
                isTestOutAttempt);
            if (data.Topics.TryGetValue(topic.Id, out var topicStateAfterSubmit))
            {
                topicStateAfterSubmit.Draft = [];
                topicStateAfterSubmit.DraftQuestionVersions = [];
            }
            if (isOfficialAttempt)
            {
                if (record.Passed && (wasCompletedBefore || wasRestDay))
                    extraReward = StudyTracker.RecordOfficialExtra(data, Planner, today, now, topic, StudyStage.Assessment);
                StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
            }
        })) return;

        pendingInterviewDraft = null;

        if (record is null) return;

        var topicState = Data.Topics.GetValueOrDefault(topic.Id);
        var scoreText = PersianDates.ToPersianDigits(record.Score);
        if (!isOfficialAttempt)
        {
            notice = record.Passed
                ? $"سناریوی تکمیلی مصاحبه با امتیاز {scoreText} از ۱۰۰ ثبت شد ✓"
                : $"امتیاز سناریوی تکمیلی مصاحبه {scoreText} از ۱۰۰ شد؛ می‌توانی بدون تغییر وضعیت تسلط اصلی، دوباره تمرین کنی.";
        }
        else if (record.Passed)
        {
            var hasUnmetPrereqs = isTestOutAttempt && Interviews.UnmetPrerequisitesForTestOut(topic, Data).Count > 0;
            interviewResultActive = hasUnmetPrereqs && activeTopic?.Id == topic.Id && view == "session";
            activeIsTestOut = interviewResultActive;
            if (!activeIsTestOut) transientTestOutState = null;

            notice = $"شبیه‌ساز مصاحبه با امتیاز {scoreText} از ۱۰۰ قبول شد ✓";
            if (extraReward is { Recorded: true } reward)
                notice += $" {reward.Message}";
            else if (!wasCompletedBefore && StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted)
                notice += " برنامهٔ امروزت تیک خورد ✓";
            if (Plan.FirstOrDefault() is { } nextStep && nextStep.Topic.Id != topic.Id)
                continueTopic = nextStep.Topic;
        }
        else if (topic.Source.JobReady?.IsFoundationPrimer == true && topicState?.Stage == StudyStage.Practice)
        {
            interviewResultActive = false;
            activeIsTestOut = false;
            notice = $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد. تمرین مقدمات را مرور کن و در همین روز دوباره پاسخ بده.";
            continueTopic = topic;
            activeTopic = null;
            await SetView("today");
        }
        else if (topicState is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } && !topicState.WeakReviewPending)
        {
            interviewResultActive = activeTopic?.Id == topic.Id && view == "session";
            notice = $"امتیاز {scoreText} از ۱۰۰ شد؛ سیستم فقط بخش‌ها و آزمایشگاه‌های مرتبط با معیارهای ردشده را برای مرور برایت انتخاب کرد.";
        }
        else
        {
            interviewResultActive = activeTopic?.Id == topic.Id && view == "session";
            notice = topicState?.ReviewOn is { } rev
                ? $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد؛ مرور تقویتی این مبحث به‌صورت خودکار برای {StudyDates.DateLabel(rev)} روی تقویم زمان‌بندی شد."
                : $"امتیاز شبیه‌ساز مصاحبه {scoreText} از ۱۰۰ شد و در کارنامه ثبت گردید.";
        }
    }

    async Task CompleteBlindMock(IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results)
    {
        if (Data is null || results.Count == 0) return;
        var scheduledWeakCount = 0;
        if (!await Update((data, now) =>
        {
            scheduledWeakCount = Interviews.RecordMockInterviewBatch(data, today, results, now: now);
        })) return;
        var failedCount = results.Count(r => !r.Record.Passed);
        notice = failedCount == 0
            ? $"مصاحبهٔ آزمایشی کور ({PersianDates.ToPersianDigits(results.Count)} سناریو) با موفقیت کامل ثبت شد ✓"
            : scheduledWeakCount > 0
                ? $"کارنامهٔ مصاحبهٔ آزمایشی ثبت شد؛ {PersianDates.ToPersianDigits(scheduledWeakCount)} مبحث نیازمند تقویت برای مرور +۳ روزه در تقویم قرار گرفت."
                : $"کارنامهٔ مصاحبهٔ آزمایشی ثبت شد؛ {PersianDates.ToPersianDigits(failedCount)} سناریو نیاز به مطالعه و تثبیت بیشتر دارد.";
    }
}
