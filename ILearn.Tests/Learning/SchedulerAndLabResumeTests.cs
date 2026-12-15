namespace ILearn.Tests;

public sealed class SchedulerAndLabResumeTests
{
    static readonly CurriculumSnapshot Pack = CurriculumSnapshot.ReadPack(
        File.ReadAllBytes(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Pack));
    static readonly StudySessionEngine Sessions = new(Planner);
    static readonly DateOnly Date = new(2026, 12, 6);
    static readonly DateTimeOffset Now = new(2026, 12, 6, 9, 0, 0, TimeSpan.Zero);

    static StudyProgress UnlockUpToCsj17(int dailyMinutes = 30)
    {
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = dailyMinutes });
        for (var i = 0; i <= 17; i++)
        {
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress
            {
                Mastered = true,
                EverMastered = true,
                Stage = StudyStage.Review,
                ReviewOn = Date.AddDays(30)
            };
        }
        return progress;
    }

    [Fact]
    public void ModularChapterFollowsBriefingLessonLabInterviewOrder()
    {
        var progress = UnlockUpToCsj17(dailyMinutes: 120);
        var csj18 = Planner.Find("CSJ18")!;

        // 1. ChapterBriefing (7m)
        var t1 = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.ChapterBriefing, t1.Stage);
        Assert.Equal(7, t1.Minutes);
        Sessions.Start(progress, csj18, Date, Now);
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(7));

        // 2. Lesson 0 (14m)
        var t2 = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.Lesson, t2.Stage);
        Assert.Equal(0, t2.LessonPosition);
        Assert.Equal(14, t2.Minutes);
        Sessions.Start(progress, csj18, Date, Now.AddMinutes(8));
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(22));

        // 3. CSJ18-LAB-01 immediately after Lesson 0 (15m)
        var t3 = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.PracticalLab, t3.Stage);
        Assert.Equal("CSJ18-LAB-01", t3.LabId);
        Assert.Equal(15, t3.Minutes);
        Sessions.Start(progress, csj18, Date, Now.AddMinutes(23));
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(38));

        // 4. Lesson 1 (16m)
        var t4 = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.Lesson, t4.Stage);
        Assert.Equal(1, t4.LessonPosition);
        Assert.Equal(16, t4.Minutes);
    }

    [Fact]
    public void Budget30MinSplits45MinCrisisLabIntoPartialBlockAndResumesNextDay()
    {
        var progress = UnlockUpToCsj17(dailyMinutes: 30);
        var csj18 = Planner.Find("CSJ18")!;
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Stage = StudyStage.PracticalLab,
            LessonPosition = 1,
            LessonResumeIndex = 1,
            ActiveLabId = "CSJ18-LAB-02",
            Sessions =
            [
                new(StudyStage.Lesson, Date.AddDays(-2), true, 600, 0, 0, 0),
                new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 1, 1)
            ]
        };
        progress.LabProgress["CSJ18-LAB-01"] = new UserLabProgress
        {
            ChapterId = "CSJ18",
            LabId = "CSJ18-LAB-01",
            Status = LabProgressStatus.Completed
        };

        // Day 1: Budget = 30m, CrisisLab = 45m -> Scheduler produces 30m PartialLabBlock
        var daily1 = Planner.BuildDailyPlan(progress, Date);
        var step = Assert.Single(daily1.RemainingSteps);
        Assert.True(step.Task.IsPartialLabBlock);
        Assert.Equal(30, step.Task.Minutes);
        Assert.Equal(45, step.Task.TotalRemainingMinutes);

        // Start & checkpoint 30m worked today
        Sessions.Start(progress, csj18, Date, Now);
        var lp = Sessions.SaveLabCheckpoint(
            csj18, progress, "CSJ18-LAB-02",
            currentStep: 2,
            predictAnswer: "سه بار اجرا و خطای SingleOrDefault",
            completedCheckpoints: ["predict", "run"],
            readmeLogDraft: "Benchmark draft",
            minutesWorkedToday: 30,
            date: Date,
            now: Now.AddMinutes(30));

        Assert.Equal(LabProgressStatus.InProgress, lp.Status);
        Assert.Equal(15, lp.RemainingEstimatedMinutes);

        // Day 1 is completed and NOT flagged as Interrupted in StudyTime weekly telemetry
        var status1 = StudyTracker.DayStatus(progress, Planner, Date, Date, Now.AddMinutes(30));
        var week1 = StudyTime.Week(progress, Date, Date.AddDays(1));
        Assert.True(status1.IsCompleted);
        Assert.Equal(0, week1.Interrupted);
        Assert.Equal(1, week1.Completed);

        // Day 2: remaining 15m of CSJ18-LAB-02 fits cleanly in 30m budget followed by 20m Interview (Wait: 15+20=35>30, so only Lab fits on Day 2)
        var day2 = Date.AddDays(1);
        var next2 = Planner.Next(csj18, progress, day2)!;
        Assert.Equal(StudyStage.PracticalLab, next2.Stage);
        Assert.False(next2.IsPartialLabBlock);
        Assert.Equal(15, next2.Minutes);

        Sessions.Start(progress, csj18, day2, Now.AddDays(1));
        Sessions.Submit(csj18, progress, day2, Now.AddDays(1).AddMinutes(15));
        Assert.Equal(LabProgressStatus.Completed, progress.LabProgress["CSJ18-LAB-02"].Status);

        // Next atomic lab in CSJ18 is CSJ18-LAB-03 (AsSplitQuery + RepeatableRead), then Assessment
        var nextLab3 = Planner.Next(csj18, progress, day2)!;
        Assert.Equal(StudyStage.PracticalLab, nextLab3.Stage);
        Assert.Equal("CSJ18-LAB-03", nextLab3.LabId);
        Sessions.Start(progress, csj18, day2, Now.AddDays(1).AddMinutes(20));
        Sessions.Submit(csj18, progress, day2, Now.AddDays(1).AddMinutes(30));
        Assert.Equal(LabProgressStatus.Completed, progress.LabProgress["CSJ18-LAB-03"].Status);
        Assert.Equal(StudyStage.Assessment, Planner.Next(csj18, progress, day2)!.Stage);
    }

    [Fact]
    public void SkippingLessonDoesNotSkipPairedPracticalLabAndSkippingChapterUnblocksNext()
    {
        var progress = UnlockUpToCsj17(dailyMinutes: 60);
        progress.Topics["CSJ18"] = new StudyTopicProgress { BriefingCompleted = true };
        var csj18 = Planner.Find("CSJ18")!;

        Sessions.SkipLesson(csj18, progress, lessonPosition: 0, Date);
        Assert.Contains(0, progress.Topics["CSJ18"].SkippedLessonResumeIndices);
        Assert.DoesNotContain("CSJ18-LAB-01", progress.Topics["CSJ18"].SkippedLabIds);

        var nextAfterSkipLesson = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.PracticalLab, nextAfterSkipLesson.Stage);
        Assert.Equal("CSJ18-LAB-01", nextAfterSkipLesson.LabId);

        // Skipping whole CSJ18 unlocks CSJ19 directly in PrerequisiteGraph
        Sessions.SkipChapter(csj18, progress, Date);
        Assert.True(progress.Topics["CSJ18"].Skipped);
        Assert.Null(Planner.Next(csj18, progress, Date));
        Assert.True(Planner.Unlocked(Planner.Find("CSJ19")!, progress));
    }

    [Fact]
    public void LabZeroMinuteDraftSavePreservesOpenAndZeroRemainingPastDayCountsInTracker()
    {
        var progress = UnlockUpToCsj17(dailyMinutes: 45);
        var csj18 = Planner.Find("CSJ18")!;
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions = [new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0)]
        };
        progress.LabProgress["CSJ18-LAB-01"] = new UserLabProgress
        {
            ChapterId = "CSJ18",
            LabId = "CSJ18-LAB-01",
            Status = LabProgressStatus.Completed
        };
        progress.Topics["CSJ18"].Sessions.Add(new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 1, 1));

        // Start 45m CrisisLab CSJ18-LAB-02
        Sessions.Start(progress, csj18, Date, Now);

        // Saving draft with 0m worked after 45s (pauseForToday: false) must NOT fabricate 1m session or drain remaining minutes
        var draftSave = Sessions.SaveLabCheckpoint(
            csj18, progress, "CSJ18-LAB-02",
            currentStep: 1,
            predictAnswer: "فرضیه اولیه",
            completedCheckpoints: ["predict"],
            minutesWorkedToday: 0,
            date: Date,
            now: Now.AddSeconds(45),
            pauseForToday: false);
        Assert.Equal(45, draftSave.RemainingEstimatedMinutes);
        Assert.True(progress.Topics["CSJ18"].Open);
        Assert.DoesNotContain(progress.Topics["CSJ18"].Sessions, s => s.Stage == StudyStage.PracticalLab);

        // Recording full 45m reduces remaining cleanly to 0 without 1m trap, and ResolveLabMinutes yields 1m wrap-up (not 45m)
        var doneAllMinutes = Sessions.SaveLabCheckpoint(
            csj18, progress, "CSJ18-LAB-02",
            currentStep: 4,
            predictAnswer: "فرضیه اولیه",
            completedCheckpoints: ["predict", "run", "investigate", "modify", "make"],
            readmeLogDraft: "bench",
            minutesWorkedToday: 45,
            date: Date,
            now: Now.AddMinutes(45));
        Assert.Equal(0, doneAllMinutes.RemainingEstimatedMinutes);
        Assert.Equal(LabProgressStatus.InProgress, doneAllMinutes.Status);
        Assert.Equal(1, Planner.Task(csj18, StudyStage.PracticalLab, 0, "CSJ18-LAB-02", progress).Minutes);

        // Next day (date < today): yesterday's partial lab session still counts in DayStatus + Summarize
        var nextDay = Date.AddDays(1);
        var yesterdayStatus = StudyTracker.DayStatus(progress, Planner, Date, nextDay, Now.AddDays(1));
        Assert.True(yesterdayStatus.IsCompleted);
        var summary = StudyTracker.Summarize(progress, Planner, nextDay, Now.AddDays(1));
        Assert.Equal(3, summary.CompletedSteps); // 2 lessons + 1 partial lab session
    }

    [Fact]
    public void TightMultiPathBudgetDoesNotStarveFirstCandidateAndPlacementAvoidsPollution()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = UnlockUpToCsj17(dailyMinutes: 10);
        Planner.Configure(progress, new()
        {
            Paths = [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject],
            DailyMinutes = 10
        });
        progress.Topics["CSJ18"] = new StudyTopicProgress { BriefingCompleted = true };

        // CSJ18 Lesson 0 is 14m (> 10m budget) while RAJ00 is 2-4m. Must NOT starve CSJ18 by jumping to RAJ00.
        var plan = Planner.BuildDailyPlan(progress, Date);
        Assert.NotEmpty(plan.RemainingSteps);
        Assert.Equal("CSJ18", plan.RemainingSteps[0].Task.Topic.Id);

        // Self-check placement: zero-MCQ course still requires placement; Learn does not pollute Topics; Mastered survives
        var csharpCourse = Pack.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var customCourse = csharpCourse with { Id = "custom-no-mcq" };
        var cleanProgress = new StudyProgress();
        Assert.True(CoursePlacementService.NeedsCoursePlacement(customCourse, cleanProgress));

        var placements = new CoursePlacementService(Planner);
        cleanProgress.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        var res = placements.RecordSelfCheckPlacement(csharpCourse, cleanProgress, new Dictionary<string, SelfCheckChoice>
        {
            ["CSJ00"] = SelfCheckChoice.Skip,
            ["CSJ01"] = SelfCheckChoice.Learn,
            ["CSJ02"] = SelfCheckChoice.TestOut,
            ["CSJ03"] = SelfCheckChoice.Skip
        }, Date);

        Assert.False(res.NeedsFoundationPrimer);
        Assert.True(cleanProgress.Topics["CSJ01"].Mastered); // preserved even if choice defaulted/Learn
        Assert.True(cleanProgress.Topics["CSJ00"].Skipped);
        Assert.Equal(TopicStudyMode.Review, cleanProgress.Topics["CSJ02"].PreferredMode);
        Assert.False(cleanProgress.Topics.ContainsKey("CSJ04")); // Learn on untouched chapter does not pollute Topics

        // Switching CSJ03 back from Skip to Learn removes empty entry cleanly
        placements.RecordSelfCheckPlacement(csharpCourse, cleanProgress, new Dictionary<string, SelfCheckChoice>
        {
            ["CSJ00"] = SelfCheckChoice.Skip,
            ["CSJ03"] = SelfCheckChoice.Learn
        }, Date);
        Assert.False(cleanProgress.Topics.ContainsKey("CSJ03"));

        // Switching to Beginner placement clears prior Skipped/Review flags on unmastered chapters while keeping Mastered intact
        placements.RecordBeginnerPlacement(csharpCourse, cleanProgress, Date);
        Assert.False(cleanProgress.Topics.ContainsKey("CSJ00"));
        Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(cleanProgress.Topics.GetValueOrDefault("CSJ00")));
        Assert.False(cleanProgress.Topics.ContainsKey("CSJ02"));
        Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(cleanProgress.Topics.GetValueOrDefault("CSJ02")));
        Assert.True(cleanProgress.Topics["CSJ01"].Mastered);
    }

    [Fact]
    public void PartialLabStopDoesNotFalseCompletePastDayAndTestOutPeekAndV3SkipStaySafe()
    {
        // 1. Stopping early on a 45m lab (5m credited of 30m budget) must NOT false-complete past day after midnight
        var progress = UnlockUpToCsj17(dailyMinutes: 30);
        var csj18 = Planner.Find("CSJ18")!;
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions = [new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0), new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 1, 1)]
        };
        progress.LabProgress["CSJ18-LAB-01"] = new UserLabProgress { ChapterId = "CSJ18", LabId = "CSJ18-LAB-01", Status = LabProgressStatus.Completed };
        Sessions.Start(progress, csj18, Date, Now);
        Sessions.SaveLabCheckpoint(csj18, progress, "CSJ18-LAB-02", currentStep: 1, predictAnswer: "فرضیه برای توقف زودهنگام",
            completedCheckpoints: ["predict"], minutesWorkedToday: 5, date: Date, now: Now.AddMinutes(5), pauseForToday: true);

        Assert.False(StudyTracker.DayStatus(progress, Planner, Date, Date.AddDays(1), Now.AddDays(1)).IsCompleted);

        // 2. Unsubmitted Test-Out peek does NOT hijack modular Next() or open state in Topics
        var peekProg = UnlockUpToCsj17(dailyMinutes: 30);
        Sessions.Start(peekProg, csj18, Date, Now, new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true, TestOut: true));
        Assert.False(peekProg.Topics.ContainsKey("CSJ18"));
        Assert.Equal(StudyStage.ChapterBriefing, Planner.Next(csj18, peekProg, Date)!.Stage);

        // 3. Skipping lessons paired with CSJ00-LAB-01 ([0, 1]) advances to PracticalLab CSJ00-LAB-01, while v3 skips cleanly to lesson 1
        var csj00 = Planner.Find("CSJ00")!;
        var modSkipProg = new StudyProgress();
        Planner.Configure(modSkipProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        Sessions.SkipBriefing(csj00, modSkipProg, Date);
        Sessions.SkipLesson(csj00, modSkipProg, lessonPosition: 0, Date);
        Assert.Equal(StudyStage.Lesson, Planner.Next(csj00, modSkipProg, Date)!.Stage);
        Sessions.SkipLesson(csj00, modSkipProg, lessonPosition: 1, Date);
        var nextAfterSkip01 = Planner.Next(csj00, modSkipProg, Date);
        Assert.NotNull(nextAfterSkip01);
        Assert.Equal(StudyStage.PracticalLab, nextAfterSkip01.Stage);
        Assert.Equal("CSJ00-LAB-01", nextAfterSkip01.LabId);

        var v3Snap = CurriculumTestBuilder.Build();
        var v3Planner = new StudyPlanner(StudyCatalog.FromCurriculum(v3Snap));
        var v3Sessions = new StudySessionEngine(v3Planner);
        var v3Csj00 = v3Planner.Find("CSJ00")!;
        var v3Prog = new StudyProgress();
        v3Planner.Configure(v3Prog, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        v3Sessions.SkipLesson(v3Csj00, v3Prog, lessonPosition: 0, Date);
        Assert.Equal(1, v3Prog.Topics["CSJ00"].LessonPosition);
        Assert.Equal(1, v3Planner.Next(v3Csj00, v3Prog, Date)!.LessonPosition);

        // 4. Mastered primer via InterviewAttempts survives subsequent SelfCheck placement Learn choice
        var core = Pack.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var placements = new CoursePlacementService(Planner);
        var pWithPrimer = new StudyProgress();
        pWithPrimer.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            EverMastered = true,
            InterviewAttempts = [new(Date, "m", ["f"], 95, true, "offline-rubric", "ok", ["c"], [], [], "h")]
        };
        placements.RecordSelfCheckPlacement(core, pWithPrimer, new Dictionary<string, SelfCheckChoice> { ["CSJ00"] = SelfCheckChoice.Learn }, Date);
        Assert.True(pWithPrimer.Topics["CSJ00"].Mastered);
    }

    [Fact]
    public void OptionalLabLeaveOrPauseOnMasteredPreservesReviewStageAndCatalogAwardsLabXp()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var interviews = new InterviewSimulatorService(Planner);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        var challenge = csj18.Source.JobReady!.Interview!;

        // Master CSJ18 via Test-Out WITHOUT skipping unmet prerequisites
        interviews.JumpToInterviewSimulator(csj18, progress, Date, Now, testOut: true);
        interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(2),
            challenge.ModelAnswer, ["اول", "دوم"],
            score: 95, "offline-rubric", "عالی",
            challenge.Rubric.Select(r => r.Criterion).ToArray(),
            [], [], "تکمیل", isTestOut: true);

        var baselineXp = StudyTracker.TotalStudyXp(progress, Pack);
        Assert.Equal(45, baselineXp); // +25 mastery +20 scenario 0
        var state = progress.Topics["CSJ18"];
        Assert.Equal(StudyStage.Review, state.Stage);
        var dueDate = state.ReviewOn!.Value;

        // Open Optional Lab CSJ18-LAB-01 (MicroLab) and pause/leave -> must stay Review & keep Mastered
        Sessions.Start(progress, csj18, Date, Now.AddMinutes(3), new(AllowOutsideBudget: true, LabId: "CSJ18-LAB-01"));
        Assert.Equal(StudyStage.PracticalLab, state.Stage);
        Sessions.SaveLabCheckpoint(csj18, progress, "CSJ18-LAB-01", predictAnswer: "پیش‌بینی", minutesWorkedToday: 0, date: Date, now: Now.AddMinutes(4), pauseForToday: true);
        Assert.True(state.Mastered);
        Assert.False(state.Open);
        Assert.Equal(StudyStage.Review, state.Stage);
        Assert.Null(state.ActiveLabId);

        // Also verify StudySessionEngine.Pause on Optional Lab preserves Review stage
        Sessions.Start(progress, csj18, Date, Now.AddMinutes(5), new(AllowOutsideBudget: true, LabId: "CSJ18-LAB-01"));
        StudySessionEngine.Pause(state, Now.AddMinutes(6));
        Assert.False(state.Open);
        Assert.Equal(StudyStage.Review, state.Stage);
        Assert.Null(state.ActiveLabId);

        // Complete Optional Labs CSJ18-LAB-01 (MicroLab +15) & CSJ18-LAB-02 (CrisisLab +25) even with unmet prereqs
        Sessions.Start(progress, csj18, Date, Now.AddMinutes(7), new(AllowOutsideBudget: true, LabId: "CSJ18-LAB-01"));
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(22));
        Assert.Equal(StudyStage.Review, state.Stage);

        Sessions.Start(progress, csj18, Date, Now.AddMinutes(23), new(AllowOutsideBudget: true, LabId: "CSJ18-LAB-02"));
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(68));
        Assert.Equal(StudyStage.Review, state.Stage);

        Assert.Equal(baselineXp + 40, StudyTracker.TotalStudyXp(progress, Pack));

        // On scheduled ReviewOn, official Review must advance ReviewStep from 0 to 1
        var revPass = interviews.SubmitInterviewSimulation(
            csj18, progress, dueDate, Now.AddDays(3),
            challenge.ModelAnswer, ["اول", "دوم"],
            score: 95, "offline-rubric", "مرور موفق",
            challenge.Rubric.Select(r => r.Criterion).ToArray(),
            [], [], "تکمیل", countAsOfficialReview: true);
        Assert.True(revPass.Passed);
        Assert.Equal(1, state.ReviewStep);
    }

    [Fact]
    public void Wave1Regressions_Sub10mLabResumeSkippedOptionalExcludesBudgetAndVoluntaryReopenPreservesXp()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = UnlockUpToCsj17(dailyMinutes: 12);
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions =
            [
                new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0),
                new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 1, 1)
            ]
        };
        progress.LabProgress["CSJ18-LAB-01"] = new UserLabProgress
        {
            ChapterId = "CSJ18",
            LabId = "CSJ18-LAB-01",
            Status = LabProgressStatus.Completed,
            CompletedOnce = true
        };

        // 1. Tight 12m budget with 3m logged on 45m CrisisLab (leaving 9m < 10m) MUST keep lab in RemainingSteps & NOT mark Today complete!
        Sessions.Start(progress, csj18, Date, Now);
        Sessions.SaveLabCheckpoint(csj18, progress, "CSJ18-LAB-02", currentStep: 1, predictAnswer: "فرضیه",
            completedCheckpoints: ["predict"], minutesWorkedToday: 3, date: Date, now: Now.AddMinutes(3), pauseForToday: true);

        var tightPlan = Planner.BuildDailyPlan(progress, Date);
        Assert.Contains(tightPlan.RemainingSteps, s => s.Task.Stage == StudyStage.PracticalLab && s.Task.LabId == "CSJ18-LAB-02" && s.Task.Minutes == 9);
        Assert.False(tightPlan.IsCompleted);
        Assert.False(StudyTracker.CanAwardExtra(progress, Planner, Date, Now.AddMinutes(3)));

        // 2. Skipped chapter MUST NOT appear as optional "قبلاً پاس‌شده" lab
        var skipProg = new StudyProgress();
        Planner.Configure(skipProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        skipProg.Topics["CSJ01"] = new StudyTopicProgress { Skipped = true };
        Assert.False(ProgressMigrator.IsLabSuggestedOptional(Planner.Find("CSJ01")!.Source, skipProg, "CSJ01-LAB-01"));

        // 3. Voluntary "مرور دوبارهٔ آزمایش" on completed lab preserves XP & optional lab does not steal Today's required budget
        var masterProg = UnlockUpToCsj17(dailyMinutes: 15);
        masterProg.Topics["CSJ00"].Mastered = true;
        masterProg.Topics["CSJ00"].EverMastered = true;
        masterProg.LabProgress["CSJ00-LAB-01"] = new UserLabProgress
        {
            ChapterId = "CSJ00",
            LabId = "CSJ00-LAB-01",
            Status = LabProgressStatus.Completed,
            CompletedOnce = true,
            PredictAnswer = "پاسخ معتبر و طولانی"
        };
        var xpBeforeReopen = StudyTracker.TotalStudyXp(masterProg, Pack);

        Sessions.Start(masterProg, Planner.Find("CSJ00")!, Date, Now, new(AllowOutsideBudget: true, LabId: "CSJ00-LAB-01"));
        Assert.Equal(xpBeforeReopen, StudyTracker.TotalStudyXp(masterProg, Pack));
        Sessions.SaveLabCheckpoint(Planner.Find("CSJ00")!, masterProg, "CSJ00-LAB-01", predictAnswer: "پاسخ معتبر و طولانی", minutesWorkedToday: 5, date: Date, now: Now.AddMinutes(5), pauseForToday: true);
        Assert.Equal(LabProgressStatus.Completed, masterProg.LabProgress["CSJ00-LAB-01"].Status);
        Assert.Equal(xpBeforeReopen, StudyTracker.TotalStudyXp(masterProg, Pack));

        // Optional non-completed lab on Mastered CSJ00 does not consume Today's required 15m budget for CSJ18
        Assert.True(ProgressMigrator.IsLabSuggestedOptional(Planner.Find("CSJ00")!.Source, masterProg, "CSJ00-LAB-02"));
        Sessions.Start(masterProg, Planner.Find("CSJ00")!, Date, Now.AddMinutes(6), new(AllowOutsideBudget: true, LabId: "CSJ00-LAB-02"));
        Sessions.Submit(Planner.Find("CSJ00")!, masterProg, Date, Now.AddMinutes(21));
        var dailyAfterOpt = Planner.BuildDailyPlan(masterProg, Date);
        Assert.Contains(dailyAfterOpt.RemainingSteps, s => s.Task.Topic.Id == "CSJ18");
        Assert.False(dailyAfterOpt.IsCompleted);

        // 4. Review Mode & SkipLesson(pos > 0) must not mark ChapterBriefing done falsely
        var reviewSwitchProg = new StudyProgress();
        Planner.Configure(reviewSwitchProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        var csj01 = Planner.Find("CSJ01")!;
        Sessions.SkipLesson(csj01, reviewSwitchProg, lessonPosition: 1, Date);
        Assert.Equal(StudyStage.ChapterBriefing, Planner.Next(csj01, reviewSwitchProg, Date)!.Stage);

        reviewSwitchProg.Topics["CSJ01"].BriefingCompleted = true;
        CoursePlacementService.SetTopicMode(reviewSwitchProg, csj01, TopicStudyMode.Review);
        Assert.Equal(StudyStage.Assessment, Planner.Next(csj01, reviewSwitchProg, Date)!.Stage);

        // 5. ProgressMigrator handles "" LabId & PassThreshold == 0 -> 70
        var broken = new Progress();
        broken.Study.LabProgress["CSJ01-LAB-01"] = new UserLabProgress { ChapterId = "CSJ01", LabId = "" };
        broken.Study.AssessmentAttempts.Add(new UserAssessmentAttempt(
            Guid.NewGuid(), "CSJ01", 0, AssessmentAttemptMode.Official, "offline-rubric", "a", [], [], [], 65, 0, false, [], [], [], Now));
        ProgressMigrator.NormalizeOnLoad(broken);
        Assert.Equal("CSJ01-LAB-01", broken.Study.LabProgress["CSJ01-LAB-01"].LabId);
        Assert.Equal(InterviewEvaluationResult.DefaultPassScore, broken.Study.AssessmentAttempts[0].PassThreshold);
    }

    [Fact]
    public void Wave3Regressions_StarterRepoGuideAndPersianDigitsAreClean()
    {
        var modalPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../ILearn.Presentation/Shared/StarterRepoGuideModal.razor"));
        var templatesPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../ILearn.Presentation/Shared/StarterRepoTemplates.cs"));
        var modalSource = File.ReadAllText(modalPath) + "\n" + File.ReadAllText(templatesPath);
        Assert.Contains("--migrate", modalSource);
        Assert.Contains("CanConnectAsync()", modalSource);
        Assert.Contains("Microsoft.AspNetCore.OpenApi", modalSource);
        Assert.Contains("Scalar.AspNetCore", modalSource);
        Assert.Contains("Microsoft.Extensions.Caching.Hybrid", modalSource);
        Assert.Contains("Microsoft.AspNetCore.Mvc.Testing", modalSource);
        Assert.Contains("Npgsql.EntityFrameworkCore.PostgreSQL", modalSource);
        Assert.DoesNotContain("Testcontainers.PostgreSql", modalSource);
        Assert.DoesNotContain("# mkdir -p", modalSource);

        var partialProg = UnlockUpToCsj17(dailyMinutes: 10);
        var csj18 = Planner.Find("CSJ18")!;
        Sessions.SkipBriefing(csj18, partialProg, Date);
        Sessions.SkipLesson(csj18, partialProg, 0, Date);
        var nextLabTask = Planner.Next(csj18, partialProg, Date)!;
        partialProg.LabProgress[nextLabTask.LabId!] = new UserLabProgress
        {
            ChapterId = "CSJ18",
            LabId = nextLabTask.LabId!,
            Status = LabProgressStatus.InProgress,
            RemainingEstimatedMinutes = 12
        };
        var partialStep = Assert.Single(Planner.BuildDailyPlan(partialProg, Date).RemainingSteps);
        Assert.Contains("۱۰", partialStep.Reason);
        Assert.Contains("۱۲", partialStep.Reason);
        Assert.DoesNotMatch("[0-9]", partialStep.Reason);

        var csj00 = Planner.Find("CSJ00")!;

        var iv = csj00.Source.JobReady!.Interview!;
        var interviewEval = InterviewSimulatorService.GradeOfflineRubric(
            iv,
            new bool[iv.Rubric.Length],
            new bool[iv.Rubric.Length]);
        Assert.DoesNotMatch("[0-9]", interviewEval.Summary);
    }

    [Fact]
    public void PracticalLabViewTestPathsStripSourceFileNameWithoutNestingCsFolder()
    {
        var target = ILearn.Features.Study.Session.PracticalLabView.TargetTestPath(
            "src/ShopCore.Api/Features/Orders/Syntax/DiscountGuard.cs",
            "CSJ08Lab01Tests");
        var initial = ILearn.Features.Study.Session.PracticalLabView.InitialTestPath(
            "src/ShopCore.Api/Features/Orders/Syntax/DiscountGuard.cs",
            "CSJ08Lab01Tests");

        Assert.Equal("tests/ShopCore.Tests/Features/Orders/Syntax/CSJ08Lab01Tests.cs", target);
        Assert.Equal("tests/ShopCore.Tests/Features/Orders/Syntax/CSJ08Lab01InitialTests.cs", initial);
    }

    [Fact]
    public void OrderedCandidatesPrioritizesActivePathOrderBeforeLaterPathLab()
    {
        var progress = new StudyProgress();
        Planner.Configure(progress, new()
        {
            Paths = [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject],
            DailyMinutes = 30
        });
        progress.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            EverMastered = true,
            Stage = StudyStage.Review,
            ReviewOn = Date.AddDays(30)
        };
        progress.Topics["CSJ01"] = new StudyTopicProgress { BriefingCompleted = true };
        progress.Topics["RAJ00"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions = [new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0)]
        };

        var plan = Planner.BuildDailyPlan(progress, Date);
        Assert.NotEmpty(plan.RemainingSteps);
        Assert.Equal(Lesson.CSharpCoreSubject, plan.RemainingSteps[0].Task.Topic.Path);
        Assert.Equal("CSJ01", plan.RemainingSteps[0].Task.Topic.Id);
    }

    [Fact]
    public void All53ChaptersHaveMonotonicLabOrderingAndZeroRubricLabMismatches()
    {
        Assert.Equal(53, Pack.Lessons.Count);
        foreach (var lesson in Pack.Lessons)
        {
            var ordered = lesson.OrderedPracticalLabs();
            Assert.Equal(lesson.PracticalLabs.Length, ordered.Length);
            Assert.Equal(
                ordered.Select(l => l.SortOrder).ToArray(),
                ordered.Select(l => l.SortOrder).Order().ToArray());

            var prevAnchor = -1;
            for (var i = 0; i < ordered.Length; i++)
            {
                var lab = ordered[i];
                Assert.Equal(i + 1, lesson.GetLabSequenceNumber(lab.Id));
                var anchor = lab.LinkedLessonResumeIndices.Max(lesson.GetSessionPosition);
                Assert.True(anchor >= prevAnchor, $"{lesson.Id}/{lab.Id} anchor {anchor} < {prevAnchor}");
                prevAnchor = anchor;
            }

            if (lesson.JobReady is { } jr)
            {
                var labsById = lesson.PracticalLabs.ToDictionary(l => l.Id, StringComparer.Ordinal);
                foreach (var sc in jr.AllInterviews)
                {
                    foreach (var rb in sc.Rubric)
                    {
                        if (rb.LinkedLessonResumeIndex is { } rLes && !string.IsNullOrWhiteSpace(rb.LinkedLabId))
                        {
                            Assert.Contains(rLes, labsById[rb.LinkedLabId].LinkedLessonResumeIndices);
                        }
                    }
                }
            }
        }
    }

    [Theory]
    [InlineData("CSJ05")]
    [InlineData("CSJ07")]
    [InlineData("CSJ10")]
    [InlineData("CSJ11")]
    [InlineData("CSJ13")]
    [InlineData("CSJ20")]
    [InlineData("CSJ21")]
    [InlineData("RAJ10")]
    [InlineData("RAJ16")]
    [InlineData("RAJ23")]
    [InlineData("RAJ24")]
    public void FixedChaptersScheduleLabsInCanonicalOrderWithoutInversion(string chapterId)
    {
        var topic = Planner.Find(chapterId)!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [topic.Path], DailyMinutes = 240 });
        foreach (var prereq in Planner.Graph.AllUnmetPrerequisites(topic, progress))
            progress.Topics[prereq.Id] = new StudyTopicProgress { Mastered = true, EverMastered = true, ReviewOn = Date.AddDays(30) };
        foreach (var other in Planner.Catalog.Where(t => t.Path == topic.Path && t.Id != chapterId))
        {
            if (!progress.Topics.ContainsKey(other.Id))
                progress.Topics[other.Id] = new StudyTopicProgress { Mastered = true, EverMastered = true, ReviewOn = Date.AddDays(30) };
        }

        var daily = Planner.BuildDailyPlan(progress, Date);
        var labIds = daily.RemainingSteps
            .Where(s => s.Task.Topic.Id == chapterId && s.Task.Stage == StudyStage.PracticalLab)
            .Select(s => s.Task.LabId!)
            .ToArray();
        var expectedLabIds = topic.Source.OrderedPracticalLabs().Select(l => l.Id).ToArray();
        Assert.Equal(expectedLabIds, labIds);
    }

    [Fact]
    public void LeftoverBudgetUnder10MinDoesNotLeakSiblingChapterBriefingOrSecondPath()
    {
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject], DailyMinutes = 28 });
        for (var i = 0; i <= 6; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true, ReviewOn = Date.AddDays(30) };

        // CSJ07, CSJ08, CSJ09 are all unlocked concurrently; CSJ07 briefing(6) + lesson0(14) = 20m leaves 8m (< 10m for LAB-02).
        // Must NOT sneak CSJ08/CSJ09/RAJ00 6m ChapterBriefing into Today!
        var daily = Planner.BuildDailyPlan(progress, Date);
        Assert.NotEmpty(daily.RemainingSteps);
        Assert.All(daily.RemainingSteps, s => Assert.Equal("CSJ07", s.Task.Topic.Id));
        Assert.Equal(2, daily.RemainingSteps.Count);
    }

    [Fact]
    public void PeekingLaterLabPreservesEarlierIncompleteStepsAndZeroProgressStopDoesNotCreateFakePartialBlock()
    {
        var csj05 = Planner.Find("CSJ05")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 120 });
        for (var i = 0; i <= 4; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true, ReviewOn = Date.AddDays(30) };
        progress.Topics["CSJ05"] = new StudyTopicProgress { BriefingCompleted = true };

        var orderedLabs = csj05.Source.OrderedPracticalLabs();
        var lab1 = orderedLabs[0];
        var lab2 = orderedLabs[1];

        // 1. Simulate Open=true on lab2 (e.g. opened from Chapter Hub): earlier Lesson 0 and lab1 MUST still remain in daily plan!
        Sessions.Start(progress, csj05, Date, Now, new(LabId: lab2.Id, AllowOutsideBudget: true));
        var dailyWhileLab2Open = Planner.BuildDailyPlan(progress, Date);
        var keys = dailyWhileLab2Open.RemainingSteps.Select(s => s.Task.Key).ToArray();
        Assert.Equal(StudyTask.ProgressKey("CSJ05", StudyStage.PracticalLab, 0, lab2.Id), keys[0]);
        Assert.Contains(StudyTask.ProgressKey("CSJ05", StudyStage.Lesson, 0), keys);
        Assert.Contains(StudyTask.ProgressKey("CSJ05", StudyStage.PracticalLab, 0, lab1.Id), keys);

        // 2. Stopping lab2 under 30s with 0 progress must NOT persist InProgress or create a fake 1-9m block on a tight budget.
        var emptyStop = Sessions.SaveLabCheckpoint(csj05, progress, lab2.Id, minutesWorkedToday: 0, date: Date, now: Now.AddSeconds(10), pauseForToday: true);
        Assert.Equal(LabProgressStatus.NotStarted, emptyStop.Status);
        Assert.False(progress.LabProgress.ContainsKey(lab2.Id));
        Assert.Equal(StudyStage.Lesson, Planner.Next(csj05, progress, Date)!.Stage);
    }

    [Fact]
    public void SameDayPartialLabPauseAndCompletionAggregateIntoSingleCompletedStepAndMatchTracker()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = UnlockUpToCsj17(dailyMinutes: 60);
        progress.Topics["CSJ18"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions =
            [
                new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0),
                new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 1, 1)
            ]
        };
        progress.LabProgress["CSJ18-LAB-01"] = new UserLabProgress { ChapterId = "CSJ18", LabId = "CSJ18-LAB-01", Status = LabProgressStatus.Completed, CompletedOnce = true };

        Sessions.Start(progress, csj18, Date, Now);
        Sessions.SaveLabCheckpoint(csj18, progress, "CSJ18-LAB-02", currentStep: 1, predictAnswer: "پیش‌بینی معتبر",
            completedCheckpoints: ["predict"], minutesWorkedToday: 15, date: Date, now: Now.AddMinutes(15), pauseForToday: true);

        Sessions.Start(progress, csj18, Date, Now.AddMinutes(20));
        Sessions.Submit(csj18, progress, Date, Now.AddMinutes(50));

        var daily = Planner.BuildDailyPlan(progress, Date);
        var lab2Rows = daily.CompletedSteps.Where(s => s.LabId == "CSJ18-LAB-02").ToArray();
        Assert.Single(lab2Rows);
        Assert.False(lab2Rows[0].IsPartial);
        Assert.Equal(45, lab2Rows[0].EstimatedMinutes);
        Assert.Equal(daily.CompletedPlannedCount, StudyTracker.DayStatus(progress, Planner, Date, Date.AddDays(1), Now.AddDays(1)).CompletedPlannedSteps);
        var summary = StudyTracker.Summarize(progress, Planner, Date, Now.AddMinutes(50));
        Assert.Equal(3, summary.CompletedSteps); // 2 lessons yesterday + 1 aggregated lab today
    }

    [Fact]
    public void EmergencyModeEmitsEmergencyReasonAndWithinPathDoesNotLetLaterLabLeapActiveChapter()
    {
        // 1. Emergency budget (2m) smaller than first task (6m briefing) surfaces exact emergency reason
        var emProg = new StudyProgress();
        Planner.Configure(emProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30, EmergencyMinutes = 2 });
        StudyScheduleSettings.ActivateEmergency(emProg, Date);
        var emStep = Assert.Single(Planner.BuildDailyPlan(emProg, Date).RemainingSteps);
        Assert.Equal("گام اضطراری برای حفظ استمرار امروز", emStep.Reason);

        // 2. Within same path: CSJ07 (in progress at Lesson 1) MUST precede CSJ08 (in progress at PracticalLab)
        var orderProg = new StudyProgress();
        Planner.Configure(orderProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 60 });
        for (var i = 0; i <= 6; i++)
            orderProg.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true, ReviewOn = Date.AddDays(30) };
        orderProg.Topics["CSJ07"] = new StudyTopicProgress { SkippedBriefing = true };
        orderProg.Topics["CSJ08"] = new StudyTopicProgress
        {
            BriefingCompleted = true,
            Sessions = [new(StudyStage.Lesson, Date.AddDays(-1), true, 600, 0, 0, 0)]
        };
        var orderedDaily = Planner.BuildDailyPlan(orderProg, Date);
        Assert.Equal("CSJ07", orderedDaily.RemainingSteps[0].Task.Topic.Id);
    }

    [Fact]
    public void LightenTodayOnlySuggestsWhenWorkloadActuallyShrinks()
    {
        var singleBigProg = UnlockUpToCsj17(dailyMinutes: 10);
        // CSJ18 starts with 6m briefing, wait — skip briefing so Lesson 0 (14m) is forced as 1 minimum step.
        Sessions.SkipBriefing(Planner.Find("CSJ18")!, singleBigProg, Date);
        Assert.Null(StudyTime.LightenToday(singleBigProg, Planner, Date));
    }
}
