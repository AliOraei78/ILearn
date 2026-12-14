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
    public void SpacedRepetitionSchedulerAdvancesIntervalsOnReviewAndResetsAfterWeakRecovery()
    {
        var (_, _, _, progress, topic) = CreateContext();
        var state = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            ReviewStep = 0
        };
        progress.Topics[topic.Id] = state;

        SpacedRepetitionScheduler.UpdateReviewSchedule(topic, state, Today, wasPreviouslyMastered: true, wasWeakRemedial: false);
        Assert.Equal(1, state.ReviewStep);
        Assert.Equal(Today.AddDays(10), state.ReviewOn);

        SpacedRepetitionScheduler.UpdateReviewSchedule(topic, state, Today.AddDays(10), wasPreviouslyMastered: true, wasWeakRemedial: false);
        Assert.Equal(2, state.ReviewStep);
        Assert.Equal(Today.AddDays(35), state.ReviewOn);

        SpacedRepetitionScheduler.UpdateReviewSchedule(topic, state, Today.AddDays(35), wasPreviouslyMastered: true, wasWeakRemedial: true);
        Assert.Equal(0, state.ReviewStep);
        Assert.Equal(Today.AddDays(38), state.ReviewOn);

        state.Mastered = false;
        SpacedRepetitionScheduler.UpdateReviewSchedule(topic, state, Today, wasPreviouslyMastered: false, wasWeakRemedial: false);
        Assert.Null(state.ReviewOn);
        Assert.Equal(0, state.ReviewStep);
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
