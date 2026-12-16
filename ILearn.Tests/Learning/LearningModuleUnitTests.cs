namespace ILearn.Tests;

public sealed class LearningModuleUnitTests
{
    sealed class FixedTimeProvider(DateTimeOffset utcNow) : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => utcNow;
    }

    static readonly CurriculumSnapshot Snapshot = CurriculumSnapshot.ReadPack(
        File.ReadAllBytes(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
    static readonly IReadOnlyList<StudyTopic> Catalog = StudyCatalog.FromCurriculum(Snapshot);
    static readonly DateOnly Today = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 9, 0, 0, TimeSpan.Zero);

    static (StudyPlanner Planner, StudySessionEngine Sessions, StudyWorkflowService Workflow, StudyProgress Progress, StudyTopic FirstTopic) CreateContext()
    {
        var time = new FixedTimeProvider(Now);
        var planner = new StudyPlanner(Catalog);
        var sessions = new StudySessionEngine(planner, timeProvider: time);
        var interviews = new InterviewSimulatorService(planner, timeProvider: time);
        var workflow = new StudyWorkflowService(Snapshot, planner, sessions, interviews, time);
        var progress = new StudyProgress();
        planner.Configure(progress, new StudySettings
        {
            Paths = [Lesson.CSharpCoreSubject],
            DailyMinutes = 120
        });
        var firstTopic = planner.Find("CSJ00")!;
        return (planner, sessions, workflow, progress, firstTopic);
    }

    [Fact]
    public void SpacedRepetitionSchedulerAdvancesAdaptiveIntervalsAndHalvesOnLapse()
    {
        var (_, _, _, progress, topic) = CreateContext();
        var state = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            ReviewStep = 0,
            ReviewIntervalDays = 3
        };
        progress.Topics[topic.Id] = state;

        // Due review: 3 -> 6
        var u1 = SpacedRepetitionScheduler.RecordPass(topic, state, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, progress: progress);
        Assert.Equal(ReviewScheduleChangeKind.Advanced, u1.Kind);
        Assert.Equal(1, state.ReviewStep);
        Assert.Equal(6, state.ReviewIntervalDays);
        Assert.Equal(Today.AddDays(6), state.ReviewOn);

        // Early review before ReviewOn -> unchanged
        var uEarly = SpacedRepetitionScheduler.RecordPass(topic, state, Today.AddDays(2), wasPreviouslyMastered: true, wasWeakRemedial: false, progress: progress);
        Assert.Equal(ReviewScheduleChangeKind.EarlyReviewIgnored, uEarly.Kind);
        Assert.Equal(6, state.ReviewIntervalDays);
        Assert.Equal(Today.AddDays(6), state.ReviewOn);

        // Overdue review (+4d late): effective = 6 + 4/2 = 8 -> 16
        var dLate = Today.AddDays(10);
        var u2 = SpacedRepetitionScheduler.RecordPass(topic, state, dLate, wasPreviouslyMastered: true, wasWeakRemedial: false, progress: progress);
        Assert.Equal(16, state.ReviewIntervalDays);
        Assert.Equal(dLate.AddDays(16), state.ReviewOn);

        // Lapse on dLate -> halves interval (16 -> 8), sets relearn (+1d)
        state.Mastered = false;
        var lapse1 = SpacedRepetitionScheduler.RecordLapse(state, dLate);
        Assert.Equal(ReviewScheduleChangeKind.RelearnScheduled, lapse1.Kind);
        Assert.Equal(8, state.ReviewIntervalDays);
        Assert.True(state.WeakReviewPending);
        Assert.Equal(1, state.WeakReviewStep);
        Assert.Equal(dLate.AddDays(1), state.ReviewOn);

        // Same-day repeat lapse -> does not shrink again
        var lapseDup = SpacedRepetitionScheduler.RecordLapse(state, dLate);
        Assert.Equal(ReviewScheduleChangeKind.SameDayLapseIgnored, lapseDup.Kind);
        Assert.Equal(8, state.ReviewIntervalDays);
        Assert.Equal(1, state.WeakReviewStep);

        // Same-day pass after lapse -> stays short relearn instead of jumping 8d immediately
        state.Mastered = true;
        state.WeakReviewPending = false;
        state.WeakReviewStep = 0;
        var sameDayRecover = SpacedRepetitionScheduler.RecordPass(topic, state, dLate, wasPreviouslyMastered: true, wasWeakRemedial: true, progress: progress);
        Assert.Equal(ReviewScheduleChangeKind.RestoredAfterLapse, sameDayRecover.Kind);
        Assert.Equal(8, state.ReviewIntervalDays);
        Assert.Equal(dLate.AddDays(1), state.ReviewOn);

        // Next-day pass after lapse -> restores halved interval (8d)
        var nextDay = dLate.AddDays(1);
        var recovered = SpacedRepetitionScheduler.RecordPass(topic, state, nextDay, wasPreviouslyMastered: true, wasWeakRemedial: true, progress: progress);
        Assert.Equal(8, state.ReviewIntervalDays);
        Assert.Equal(nextDay.AddDays(8), state.ReviewOn);

        // Rounding stickiness guard with k=1.4 at interval=1 -> grows to 2, and shrinks from 1 stays floored at 1
        var sticky = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 1, ReviewOn = Today };
        var stickyOpts = new ReviewScheduleOptions(Multiplier: 1.4, MaxIntervalDays: 90);
        SpacedRepetitionScheduler.RecordPass(topic, sticky, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, options: stickyOpts);
        Assert.Equal(2, sticky.ReviewIntervalDays);
        SpacedRepetitionScheduler.RecordLapse(sticky, Today, options: stickyOpts);
        Assert.Equal(1, sticky.ReviewIntervalDays);
        SpacedRepetitionScheduler.RecordLapse(sticky, Today.AddDays(1), options: stickyOpts);
        Assert.Equal(1, sticky.ReviewIntervalDays);

        // Deterministic clumping fuzz when >= 2 other topics are already scheduled on Today + 12
        var targetDate = Today.AddDays(12);
        progress.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, ReviewOn = targetDate };
        progress.Topics["CSJ02"] = new StudyTopicProgress { Mastered = true, ReviewOn = targetDate };
        var fuzzState = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 6, ReviewOn = Today };
        SpacedRepetitionScheduler.RecordPass(topic, fuzzState, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, progress: progress);
        Assert.NotEqual(targetDate, fuzzState.ReviewOn);
        Assert.InRange(fuzzState.ReviewOn!.Value.DayNumber - targetDate.DayNumber, -1, 1);

        // Unmastered reset
        state.Mastered = false;
        SpacedRepetitionScheduler.RecordPass(topic, state, Today, wasPreviouslyMastered: false, wasWeakRemedial: false);
        Assert.Null(state.ReviewOn);
        Assert.Equal(0, state.ReviewStep);
        Assert.Equal(0, state.ReviewIntervalDays);
    }

    [Fact]
    public void SpacedRepetitionSchedulerScalesAndDividesWithCustomMultiplierAndClampsToMaxInterval()
    {
        var (_, _, _, progress, topic) = CreateContext();
        var dense = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 10, ReviewOn = Today };
        var denseOpts = new ReviewScheduleOptions(InitialIntervalDays: 3, MinIntervalDays: 1, MaxIntervalDays: 20, Multiplier: 1.5);

        // 10 * 1.5 = 15
        var u1 = SpacedRepetitionScheduler.RecordPass(topic, dense, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, options: denseOpts, progress: progress);
        Assert.Equal(15, u1.NewIntervalDays);
        Assert.Equal(15, dense.ReviewIntervalDays);

        // 15 * 1.5 = 23 -> clamped at MaxIntervalDays = 20
        var d2 = dense.ReviewOn!.Value;
        var u2 = SpacedRepetitionScheduler.RecordPass(topic, dense, d2, wasPreviouslyMastered: true, wasWeakRemedial: false, options: denseOpts, progress: progress);
        Assert.Equal(20, u2.NewIntervalDays);
        Assert.Equal(20, dense.ReviewIntervalDays);

        // Lapse divides by the same 1.5 multiplier: Round(20 / 1.5) = 13
        dense.Mastered = false;
        var lapse = SpacedRepetitionScheduler.RecordLapse(dense, d2.AddDays(1), denseOpts);
        Assert.Equal(13, lapse.NewIntervalDays);
        Assert.Equal(13, dense.ReviewIntervalDays);
        Assert.True(dense.WeakReviewPending);

        // Symmetric step up & back down with Multiplier = 2.5: 6 -> 15 -> 6
        var light = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 6, ReviewOn = Today };
        var lightOpts = new ReviewScheduleOptions(InitialIntervalDays: 3, MinIntervalDays: 1, MaxIntervalDays: 60, Multiplier: 2.5);
        SpacedRepetitionScheduler.RecordPass(topic, light, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, options: lightOpts);
        Assert.Equal(15, light.ReviewIntervalDays);
        light.Mastered = false;
        SpacedRepetitionScheduler.RecordLapse(light, Today.AddDays(1), lightOpts);
        Assert.Equal(6, light.ReviewIntervalDays);
    }

    [Fact]
    public void CloneStudyProgressDeepCopiesSettingsTopicsDaysAndLabsWithoutSharedMutation()
    {
        var (_, _, _, progress, topic) = CreateContext();
        progress.Topics[topic.Id] = new StudyTopicProgress { Draft = ["a"], Mastered = true };
        progress.Days[Today] = new StudyDay { PlannedMinutes = 15, Completed = true };
        progress.LabProgress["CSJ00-LAB-01"] = new UserLabProgress
        {
            ChapterId = topic.Id,
            LabId = "CSJ00-LAB-01",
            CompletedCheckpoints = ["predict"]
        };

        var cloned = StudyWorkflowService.CloneStudyProgress(progress);
        cloned.Settings!.Paths = [Lesson.RestApiCoreSubject];
        cloned.Topics[topic.Id].Mastered = false;
        cloned.Topics[topic.Id].Draft[0] = "changed";
        cloned.Days[Today].PlannedMinutes = 99;
        cloned.LabProgress["CSJ00-LAB-01"].CompletedCheckpoints.Add("run");

        Assert.Equal([Lesson.CSharpCoreSubject], progress.Settings!.Paths);
        Assert.True(progress.Topics[topic.Id].Mastered);
        Assert.Equal(["a"], progress.Topics[topic.Id].Draft);
        Assert.Equal(15, progress.Days[Today].PlannedMinutes);
        Assert.Equal(["predict"], progress.LabProgress["CSJ00-LAB-01"].CompletedCheckpoints);
    }

    [Fact]
    public void SpacedRepetitionFuzzRespectsMaxIntervalAndSameDayReLapseDoesNotDoubleHalve()
    {
        var (_, _, _, progress, topic) = CreateContext();
        var options = new ReviewScheduleOptions(InitialIntervalDays: 3, MinIntervalDays: 1, MaxIntervalDays: 90, Multiplier: 2.0);
        var capDate = Today.AddDays(90);
        progress.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, ReviewOn = capDate };
        progress.Topics["CSJ02"] = new StudyTopicProgress { Mastered = true, ReviewOn = capDate };
        var capped = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 90, ReviewOn = Today };
        var capUpdate = SpacedRepetitionScheduler.RecordPass(topic, capped, Today, wasPreviouslyMastered: true, wasWeakRemedial: false, options: options, progress: progress);
        Assert.InRange(capUpdate.NextReviewOn!.Value.DayNumber, Today.AddDays(1).DayNumber, capDate.DayNumber);

        var state = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 12, ReviewOn = Today };
        var firstLapse = SpacedRepetitionScheduler.RecordLapse(state, Today, options);
        Assert.Equal(6, firstLapse.NewIntervalDays);
        Assert.Equal(1, state.WeakReviewStep);

        state.Mastered = true;
        state.WeakReviewPending = false;
        var rePass = SpacedRepetitionScheduler.RecordPass(topic, state, Today, wasPreviouslyMastered: true, wasWeakRemedial: true, options: options, progress: progress);
        Assert.True(rePass.SameDayRecovery);
        Assert.Equal(Today.AddDays(1), rePass.NextReviewOn);

        state.Mastered = false;
        var secondLapseSameDay = SpacedRepetitionScheduler.RecordLapse(state, Today, options);
        Assert.Equal(ReviewScheduleChangeKind.SameDayLapseIgnored, secondLapseSameDay.Kind);
        Assert.Equal(6, state.ReviewIntervalDays);
        Assert.True(state.WeakReviewPending);

        // Consecutive lapses across distinct days clamp WeakReviewStep at 3
        for (var d = 1; d <= 5; d++)
            SpacedRepetitionScheduler.RecordLapse(state, Today.AddDays(d), options);
        Assert.Equal(3, state.WeakReviewStep);
    }

    [Fact]
    public void EverMasteredChapterAfterLapseDoesNotRequeueBriefingOrLessonsAndOfficialCheckMatches()
    {
        var (planner, _, workflow, progress, _) = CreateContext();
        var csj02 = planner.Find("CSJ02")!;
        var state = new StudyTopicProgress
        {
            Mastered = false,
            EverMastered = true,
            WeakReviewPending = true,
            Stage = StudyStage.Review,
            ReviewIntervalDays = 6,
            ReviewOn = Today
        };
        progress.Topics[csj02.Id] = state;
        progress.Topics["CSJ00"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review };
        progress.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review };

        var next = planner.Next(csj02, progress, Today)!;
        Assert.Equal(StudyStage.Review, next.Stage);
        var plan = planner.BuildDailyPlan(progress, Today);
        var csj02Steps = plan.RemainingSteps.Where(s => s.Task.Topic.Id == "CSJ02").Select(s => s.Task.Stage).ToArray();
        Assert.DoesNotContain(StudyStage.ChapterBriefing, csj02Steps);
        Assert.DoesNotContain(StudyStage.Lesson, csj02Steps);

        // S2 parity: WeakReviewPending in Lesson stage with CountAsOfficialReview=true is official in both helper and workflow
        state.Stage = StudyStage.Lesson;
        Assert.True(InterviewSimulatorService.IsOfficialAttempt(state, scenarioIndex: 1, isTestOut: false, countAsOfficialReview: true));
        var outcome = workflow.SubmitInterview(progress, csj02, Today, Now, new StudyInterviewInput(
            "answer", ["follow1", "follow2"], 100, "offline-rubric", "ok", ["c1"], [], [], "", ScenarioIndex: 1, ElapsedSeconds: 60,
            CountAsOfficialReview: true, ActiveIsTestOut: false, IsActiveSessionReview: false));
        Assert.True(outcome.IsOfficialAttempt);
        Assert.NotNull(outcome.ReviewUpdate);
    }

    [Fact]
    public void StudyWorkflowServiceUsesInjectedTimeProviderAndOrchestratesPauseSkipAndSubmit()
    {
        var (_, sessions, workflow, progress, topic) = CreateContext();
        Assert.Equal(Now, workflow.UtcNow());

        sessions.Start(progress, topic, Today, Now);
        Assert.True(progress.Topics[topic.Id].Open);

        Assert.NotNull(progress.Topics[topic.Id].ActiveSince);

        workflow.PauseActiveSession(progress, topic, Today, Now.AddSeconds(5), labDraft: null, answers: [], interviewDraft: null);
        Assert.Null(progress.Topics[topic.Id].ActiveSince);

        var skipOutcome = workflow.SkipAndAdvance(progress, topic, Today, Now.AddMinutes(1), StudySkipTarget.Briefing);
        Assert.True(progress.Topics[topic.Id].SkippedBriefing);
        Assert.True(skipOutcome.ContinuedInSession);
        Assert.Equal(StudyStage.Lesson, skipOutcome.ResultingStage);

        var submitOutcome = workflow.SubmitActiveStep(progress, topic, Today, Now.AddMinutes(2), []);
        Assert.Null(submitOutcome.Attempt);
        Assert.True(submitOutcome.SessionStillOpen);
    }

    [Fact]
    public void PartialLabBlockClampsMinutesAndMarksFlagWhenSmallerThanRemaining()
    {
        var (_, _, _, progress, topic) = CreateContext();
        var lab = topic.Source.OrderedPracticalLabs().FirstOrDefault();
        if (lab is null) return;

        var full = ModularStepSequencer.Task(topic, StudyStage.PracticalLab, 1.5, labId: lab.Id, progress: progress);
        var partial = ModularStepSequencer.MakePartialLabBlock(full, Math.Max(1, full.Minutes - 2), 1.5);

        if (full.Minutes > 1)
        {
            Assert.True(partial.IsPartialLabBlock);
            Assert.Equal(full.Minutes - 2, partial.Minutes);
            Assert.Equal(full.Minutes, partial.TotalRemainingMinutes);
        }
    }
}
