using ILearn.Features.Study.Calendar;
using ILearn.Features.Study.Interview;
using Microsoft.Extensions.Logging;

namespace ILearn.Features.Study;

public partial class Study
{
    async Task<(bool Saved, string? Notice)> SavePaused()
    {
        if (activeTopic is not { } topic || Current?.ActiveSince is null) return (true, null);
        if (!await Update((data, now) =>
        {
            var state = data.Topics[topic.Id];
            StudySessionEngine.Draft(topic, state, answers);
            SaveGuidedDrafts(topic, state);
            StudySessionEngine.Pause(state, now);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return (false, null);
        guidedDrafts.Clear();
        activeTopic = null;
        coach = null;
        return (true, null);
    }

    Task Start(StudyTopic topic) =>
        Start(topic, new StudyStartOptions());

    Task StartFromReviewOrProgress(StudyTopic topic)
    {
        var outsidePaths = Data?.Settings?.Paths.Contains(topic.Path) != true;
        return Start(topic, new StudyStartOptions(AllowOutsideActivePaths: outsidePaths));
    }

    async Task Start(StudyTopic topic, StudyStartOptions options)
    {
        if (Content.Courses.FirstOrDefault(c => c.Id == topic.Path) is { } course &&
            Data is not null &&
            CoursePlacementService.NeedsCoursePlacement(course, Data))
        {
            placementCourseId = course.Id;
            notice = "برای شروع مسیر، تعیین سطح را انجام بده یا گزینهٔ «تازه‌کارم» را انتخاب کن.";
            SetView("placement");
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

        guidedDrafts.Clear();
        freeTopic = null;
        activeTopic = topic;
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

    async Task OpenFree(StudyTopic topic, StudyFreeMode mode)
    {
        var pause = await SavePaused();
        if (!pause.Saved) return;
        var currentRelative = "/" + Navigation.ToBaseRelativePath(Navigation.Uri);
        InitializeFree(topic, mode, currentRelative);
        focusSession = true;
    }

    void InitializeFree(StudyTopic topic, StudyFreeMode mode, string returnUrl)
    {
        error = null;
        notice = null;
        lastReview = null;
        budgetBlockedStart = null;
        continueTopic = null;
        activeTopic = null;
        freeTopic = topic;
        freeMode = mode;
        freeVariantIndex = 0;
        freeHintLevel = 0;
        freeCoach = null;
        freeReturnUrl = returnUrl;
        ResetFreeAnswers();
        view = "free";
    }

    void SelectFreeVariant(int index)
    {
        freeVariantIndex = index;
        freeHintLevel = 0;
        freeCoach = null;
        lastReview = null;
        notice = null;
        error = null;
        ResetFreeAnswers();
    }

    void ResetFreeAnswers()
    {
        freeAnswers = new string[FreeQuestions.Length];
        Array.Fill(freeAnswers, "");
        error = null;
    }

    void FreeHint()
    {
        if (freeMode != StudyFreeMode.Practice || freeTopic is null) return;
        var hints = StudyHintProvider.HintsFor(FreeQuestions);
        if (freeHintLevel < hints.Length) freeHintLevel++;
    }

    async Task AskFreeCoach()
    {
        if (freeTopic is not { } topic || freeMode != StudyFreeMode.Practice || busy) return;
        var skills = string.Join("، ", FreeQuestions.Select(q => q.Skill));
        var reply = await RequestModel(topic, $"دربارهٔ {skills} یک راهنمای مفهومی کوتاه بده. از نمونهٔ دیگری استفاده کن.",
            "مربی آنلاین فعلاً در دسترس نیست. راهنمای همین درس را می‌توانی باز کنی.");
        if (reply is not null) freeCoach = reply;
    }

    async Task SubmitFree()
    {
        if (freeTopic is not { } topic) return;
        error = null;
        notice = null;
        lastReview = null;
        var questions = FreeQuestions;
        try
        {
            var nowSnapshot = DateTimeOffset.UtcNow;
            var result = StudySessionEngine.GradeFree(topic, questions, freeAnswers, freeMode, today);
            var canAwardExtra = Data is not null && progress is not null &&
                                StudyTracker.CanAwardExtra(Data, Planner, today, nowSnapshot);
            StudyExtraRewardResult? bonus = null;
            if (result.Passed && canAwardExtra)
            {
                await Update((data, now) =>
                {
                    bonus = StudyTracker.RecordFreeExtra(data, Planner, today, now, topic, freeMode, freeVariantIndex);
                    StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
                });
            }
            lastReview = (result, questions);
            if (error is null)
            {
                notice = result.Passed
                    ? bonus is { Recorded: true }
                        ? $"پاسخ‌هایت کامل و درست بود. امتیاز {result.Score} از ۱۰۰ · {bonus.Message} (حالت آزاد بدون تغییر پیشرفت رسمی فصل)."
                        : bonus is { Recorded: false }
                            ? $"پاسخ‌هایت کامل و درست بود. امتیاز {result.Score} از ۱۰۰ (حالت آزاد بدون تغییر پیشرفت رسمی؛ امتیاز تشویقی این نمونه امروز قبلاً ثبت شده است)."
                            : Data?.Settings is not null
                                ? $"پاسخ‌هایت کامل و درست بود. امتیاز {result.Score} از ۱۰۰ (حالت آزاد بدون تغییر پیشرفت رسمی). پس از تکمیل برنامهٔ امروز، تمرین‌های آزاد هم امتیاز تشویقی مازاد می‌گیرند."
                                : $"پاسخ‌هایت کامل و درست بود. امتیاز {result.Score} از ۱۰۰ (حالت آزاد بدون تغییر پیشرفت رسمی)."
                    : $"امتیاز {result.Score} از ۱۰۰. مهارت نیازمند مرور: {string.Join("، ", result.WeakSkills)} (حالت آزاد بدون تغییر پیشرفت رسمی).";
            }
        }
        catch (Exception ex)
        {
            RecordError(ex);
        }
    }

    void CloseFree()
    {
        var returnTo = freeReturnUrl;
        var unitId = freeTopic?.Id;
        freeTopic = null;
        freeCoach = null;
        lastReview = null;
        notice = null;
        error = null;
        if (!string.IsNullOrWhiteSpace(returnTo) && !returnTo.Contains("section=practice", StringComparison.Ordinal) &&
            !returnTo.Contains("section=quiz", StringComparison.Ordinal))
        {
            Navigation.NavigateTo(returnTo);
            view = Section is "calendar" or "paths" or "mock" or "progress" or "settings" or "lesson" or "placement" ? Section : "today";
        }
        else if (!string.IsNullOrWhiteSpace(unitId))
        {
            Navigation.NavigateTo(StudyLinks.Chapter(unitId));
        }
        else
        {
            SetView("paths");
        }
    }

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
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;
        guidedDrafts.Clear();

        notice = result switch
        {
            null when Current?.Stage == StudyStage.Lesson => DailyPlan is { RemainingCount: > 0 }
                ? "این بخش ذخیره شد. بخش بعدی درس در برنامهٔ امروز آماده است."
                : "این بخش ذخیره شد و بخش بعدی برای ادامه یا تمرین مازاد آماده است.",
            null => "آموزش انجام شد. مرحلهٔ بعد تمرین است.",
            { Passed: true, Stage: StudyStage.Practice or StudyStage.Recovery } => topic.Source.JobReady?.Interview is not null
                ? "تمرین انجام شد. حالا می‌توانی سراغ شبیه‌ساز مصاحبه بروی."
                : "تمرین انجام شد. حالا می‌توانی سراغ آزمون مستقل بروی.",
            { Passed: true } => "تسلط تأیید شد. می‌توانی برای امروز تمام کنی یا به برنامه برگردی.",
            { Stage: StudyStage.Assessment or StudyStage.Review } => "مرحلهٔ بعد تمرین همین مهارت‌هاست.",
            _ => $"نیاز به تمرین بیشتر: {string.Join("، ", result.WeakSkills)}. این مهارت‌ها را در مثال تازه امتحان کن."
        };
        if (result is not null && !StudyHintProvider.AllowsHelp(result.Stage))
            notice += $" امتیاز {result.Score} از ۱۰۰.";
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
            coach = null;
            SetView("today");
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

    async Task SubmitCoursePlacement(Course course, int[] selectedAnswers)
    {
        CoursePlacementResult? placement = null;
        if (!await Update((data, now) =>
        {
            placement = Placements.RecordCoursePlacement(course, data, selectedAnswers, today);
            StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
        })) return;

        if (placement is { } res)
        {
            var unknownSuffix = res.UnknownCount > 0
                ? $" ({PersianDates.ToPersianDigits(res.UnknownCount)} مورد با «نمی‌دانم» روی یادگیری کامل قرار گرفت)"
                : "";
            notice = res.NeedsFoundationPrimer
                ? $"تعیین سطح با امتیاز {res.Score}٪ ثبت شد{unknownSuffix}. فصل «شروع از صفر» در ابتدای برنامه برایت فعال شد."
                : $"تعیین سطح با امتیاز {res.Score}٪ ثبت شد{unknownSuffix}! مقدمات به‌صورت خودکار رد شد و مستقیم وارد مباحث مصاحبه‌ای می‌شوی.";
        }
    }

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

    Task OpenPlacementForCourse(Course course)
    {
        placementCourseId = course.Id;
        SetView("placement");
        return Task.CompletedTask;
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

    async Task ToggleProjectChecklist(StudyTopic topic, int index)
    {
        var total = topic.Source.JobReady?.ProjectChecklist.Length ?? 0;
        if (total == 0) return;
        await Update((data, _) => InterviewSimulatorService.ToggleProjectChecklistItem(data, topic.Id, index, total));
    }

    async Task JumpToSimulator(StudyTopic topic)
    {
        if (Data is null) return;
        if (Data.Settings is null)
        {
            notice = "برای ثبت شبیه‌ساز مصاحبه و زمان‌بندی خودکار تقویم، ابتدا برنامهٔ یادگیری را بساز.";
            SetView("settings");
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

        guidedDrafts.Clear();
        freeTopic = null;
        activeTopic = topic;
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
            SetView("settings");
            return;
        }

        var wasCompletedBefore = StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted;
        var wasRestDay = StudyScheduleSettings.Budget(Data, today) == 0;
        InterviewSimulationRecord? record = null;
        StudyExtraRewardResult? extraReward = null;

        var isSessionReview = activeTopic?.Id == topic.Id && Current?.Stage == StudyStage.Review;
        var countAsOfficialReview = payload.CountAsOfficialReview && isSessionReview;
        var isOfficialAttempt = payload.ScenarioIndex == 0 || countAsOfficialReview;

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
                countAsOfficialReview);
            if (isOfficialAttempt)
            {
                if (record.Passed && (wasCompletedBefore || wasRestDay))
                    extraReward = StudyTracker.RecordOfficialExtra(data, Planner, today, now, topic, StudyStage.Assessment);
                StudyTracker.SyncDayCompletion(data, Planner, today, today, now);
            }
        })) return;

        if (record is null) return;

        var topicState = Data.Topics.GetValueOrDefault(topic.Id);
        if (!isOfficialAttempt)
        {
            notice = record.Passed
                ? $"سناریوی تکمیلی مصاحبه با امتیاز {record.Score} از ۱۰۰ ثبت شد ✓"
                : $"امتیاز سناریوی تکمیلی مصاحبه {record.Score} از ۱۰۰ شد؛ می‌توانی بدون تغییر وضعیت تسلط اصلی، دوباره تمرین کنی.";
        }
        else if (record.Passed)
        {
            notice = $"شبیه‌ساز مصاحبه با امتیاز {record.Score} از ۱۰۰ قبول شد ✓";
            if (extraReward is { Recorded: true } reward)
                notice += $" {reward.Message}";
            else if (!wasCompletedBefore && StudyTracker.DayStatus(Data, Planner, today, today, DateTimeOffset.UtcNow).IsCompleted)
                notice += " برنامهٔ امروزت تیک خورد ✓";
            if (Plan.FirstOrDefault() is { } nextStep && nextStep.Topic.Id != topic.Id)
                continueTopic = nextStep.Topic;
        }
        else if (topic.Source.JobReady?.IsFoundationPrimer == true && topicState?.Stage == StudyStage.Practice)
        {
            notice = $"امتیاز شبیه‌ساز مصاحبه {record.Score} از ۱۰۰ شد. تمرین مقدمات را مرور کن و در همین روز دوباره پاسخ بده.";
            continueTopic = topic;
            activeTopic = null;
            SetView("today");
        }
        else
        {
            var reviewLabel = topicState?.ReviewOn is { } rev ? StudyDates.DateLabel(rev) : "تقویم";
            notice = $"امتیاز شبیه‌ساز مصاحبه {record.Score} از ۱۰۰ شد؛ مرور تقویتی این مبحث به‌صورت خودکار برای {reviewLabel} روی تقویم زمان‌بندی شد.";
        }
    }

    async Task CompleteBlindMock(IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results)
    {
        if (Data is null || results.Count == 0) return;
        await Update((data, now) =>
        {
            foreach (var (topic, rec) in results)
                Interviews.RecordMockInterviewOutcome(topic, data, today, rec);
        });
        var failedCount = results.Count(r => !r.Record.Passed);
        notice = failedCount == 0
            ? $"مصاحبهٔ آزمایشی کور ({results.Count} سناریو) با موفقیت کامل ثبت شد ✓"
            : $"کارنامهٔ مصاحبهٔ آزمایشی ثبت شد؛ {failedCount} مبحث نیازمند تقویت برای مرور +۳ روزه در تقویم قرار گرفت.";
    }
}
