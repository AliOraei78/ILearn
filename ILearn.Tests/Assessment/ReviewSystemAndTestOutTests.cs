namespace ILearn.Tests;

public sealed class ReviewSystemAndTestOutTests
{
    static readonly CurriculumSnapshot Pack = CurriculumSnapshot.ReadPack(
        File.ReadAllBytes(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Pack));
    static readonly InterviewSimulatorService Interviews = new(Planner);
    static readonly DateOnly Date = new(2026, 12, 6);
    static readonly DateTimeOffset Now = new(2026, 12, 6, 10, 0, 0, TimeSpan.Zero);

    [Fact]
    public void DefaultPassThreshold70AndCriticalRedFlagCapAt64()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var challenge = csj18.Source.JobReady!.Interview!;

        // 30 + 30 + 20 = 80 passes (>= 70), no red flags
        var gradePass = InterviewSimulatorService.GradeOfflineRubric(
            challenge,
            [true, true, true, false],
            new bool[challenge.Rubric.Length]);
        Assert.True(gradePass.Score >= 70);
        Assert.True(InterviewEvaluationResult.IsPassed(gradePass.Score, gradePass.TriggeredRedFlags));

        // 30 + 20 + 20 = 70 boundary passes at default threshold 70
        var grade70 = InterviewSimulatorService.GradeOfflineRubric(
            challenge,
            [true, true, false, true],
            new bool[challenge.Rubric.Length]);
        Assert.Equal(70, grade70.Score);
        Assert.True(InterviewEvaluationResult.IsPassed(70, []));

        // All criteria checked, Red Flag triggered -> capped at PassThreshold - 6 = 64 -> fails
        var allTrue = Enumerable.Repeat(true, challenge.Rubric.Length).ToArray();
        var redFlagMask = new bool[challenge.Rubric.Length];
        redFlagMask[0] = true;
        var redFlagGrade = InterviewSimulatorService.GradeOfflineRubric(challenge, allTrue, redFlagMask);
        Assert.Equal(64, redFlagGrade.Score);
        Assert.False(InterviewEvaluationResult.IsPassed(redFlagGrade.Score, redFlagGrade.TriggeredRedFlags));

        // Custom threshold 85 caps Red Flag at 79
        var customGrade = InterviewSimulatorService.GradeOfflineRubric(challenge, allTrue, redFlagMask, passScore: 85);
        Assert.Equal(79, customGrade.Score);
        Assert.False(InterviewEvaluationResult.IsPassed(customGrade.Score, customGrade.TriggeredRedFlags, 85));
    }

    [Fact]
    public void DirectTestOutWorksOnLockedChapterRoutesFailureOnlyToMissedModulesAndOffersPrereqSkipOnPass()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });

        // CSJ18 is locked initially
        Assert.False(Planner.Unlocked(csj18, progress));

        // Jump straight into Test-Out interview
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now, testOut: true);
        Assert.Equal(StudyStage.Assessment, progress.Topics["CSJ18"].Stage);

        // Fail ONLY Criterion 0 (linked to Lesson 0 & CSJ18-LAB-01)
        var challenge = csj18.Source.JobReady!.Interview!;
        var missedFirstCriterion = challenge.Rubric[0].Criterion;
        var failRecord = Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(3),
            "پاسخ ناقص به بخش Multiple Enumeration.", ["پاسخ ناقص اول", "پاسخ ناقص دوم"],
            score: 60, "offline-rubric", "نیاز به مرور",
            [challenge.Rubric[1].Criterion, challenge.Rubric[2].Criterion, challenge.Rubric[3].Criterion],
            [missedFirstCriterion],
            [],
            "مرور Lesson 0",
            isTestOut: true);

        Assert.False(failRecord.Passed);
        var st = progress.Topics["CSJ18"];
        Assert.False(st.Mastered);
        Assert.False(st.WeakReviewPending); // Failing Test-Out must NOT unlock prerequisites via WeakReviewPending
        Assert.False(Planner.Unlocked(Planner.Find("CSJ19")!, progress));
        Assert.Empty(st.Attempts); // No synthetic double-write on modular chapter
        Assert.Single(progress.AssessmentAttempts);
        Assert.Equal(AssessmentAttemptMode.TestOut, progress.AssessmentAttempts[0].AttemptMode);
        Assert.Equal([0], st.RemedialLessonResumeIndices.ToArray());
        Assert.Equal(["CSJ18-LAB-01"], st.RemedialLabIds.ToArray());

        // Next steps must route ONLY to Lesson 0 -> CSJ18-LAB-01 (skipping Lesson 1 & Lab 2)
        Assert.Equal(StudyStage.Lesson, Planner.Next(csj18, progress, Date)!.Stage);
        Assert.Equal(0, Planner.Next(csj18, progress, Date)!.LessonPosition);

        // Pass Test-Out later -> Mastered + 1-click unmet prerequisite Skip unblocks CSJ19 and marks CSJ00..17 Skipped
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now.AddMinutes(5), testOut: true);
        var passRecord = Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(8),
            challenge.ModelAnswer, ["پاسخ دقیق اول", "پاسخ دقیق دوم"],
            score: 100, "offline-rubric", "عالی",
            challenge.Rubric.Select(r => r.Criterion).ToArray(),
            [], [], "تکمیل", isTestOut: true);

        Assert.True(passRecord.Passed);
        Assert.True(progress.Topics["CSJ18"].Mastered);
        Assert.Empty(progress.Topics["CSJ18"].RemedialLessonResumeIndices);
        Assert.Empty(progress.Topics["CSJ18"].RemedialLabIds);

        var skippedPrereqs = Interviews.ApplyTestOutPrerequisiteSkip(csj18, progress, Date);
        Assert.True(skippedPrereqs > 0);
        Assert.True(progress.Topics["CSJ00"].Skipped);
        Assert.True(progress.Topics["CSJ14"].Skipped);
        Assert.True(progress.Topics["CSJ17"].Skipped);
        Assert.True(Planner.Unlocked(csj18, progress));
        Assert.Empty(Interviews.UnmetPrerequisitesForTestOut(csj18, progress));

        // CSJ19 also depends on side-branch CSJ09; once CSJ09 is Skipped, CSJ19 unlocks cleanly too
        progress.Topics["CSJ09"] = new StudyTopicProgress { Skipped = true };
        Assert.True(Planner.Unlocked(Planner.Find("CSJ19")!, progress));
    }

    [Fact]
    public void WeakReviewRecoveryPreservesReviewStepAndBlindMockSchedulesConsistently()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var challenge = csj18.Source.JobReady!.Interview!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        for (var i = 0; i <= 17; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        // Pass initial interview (ReviewStep = 0 -> +3 days)
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now);
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(2),
            challenge.ModelAnswer, ["1", "2"], 90, "offline-rubric", "ok",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "next");
        Assert.Equal(0, progress.Topics["CSJ18"].ReviewStep);

        // Day+3: Pass scheduled Review #1 (ReviewStep = 1, Interval = 3 -> 6 days)
        var d1 = Date.AddDays(3);
        Interviews.JumpToInterviewSimulator(csj18, progress, d1, Now.AddDays(3));
        Interviews.SubmitInterviewSimulation(
            csj18, progress, d1, Now.AddDays(3).AddMinutes(2),
            challenge.ModelAnswer, ["1", "2"], 95, "offline-rubric", "ok",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "next");
        Assert.Equal(1, progress.Topics["CSJ18"].ReviewStep);
        Assert.Equal(6, progress.Topics["CSJ18"].ReviewIntervalDays);

        // BlindMock fail on Day+4 -> Mastered cleared, EverMastered remains true, WeakReviewPending = true, interval halved (6 -> 3), relearn +1d
        var d2 = Date.AddDays(4);
        Interviews.RecordMockInterviewOutcome(csj18, progress, d2, new InterviewSimulationRecord(
            d2, "ضعف", ["1", "2"], 55, false, "offline-rubric", "نقص", [], [challenge.Rubric[0].Criterion], [], "مرور"));
        Assert.True(progress.Topics["CSJ18"].EverMastered);
        Assert.False(progress.Topics["CSJ18"].Mastered);
        Assert.True(progress.Topics["CSJ18"].WeakReviewPending);
        Assert.Equal(3, progress.Topics["CSJ18"].ReviewIntervalDays);
        Assert.Equal(d2.AddDays(1), progress.Topics["CSJ18"].ReviewOn);
        Assert.True(Planner.Unlocked(Planner.Find("CSJ19")!, progress));
        Assert.Contains(progress.AssessmentAttempts, a => a.AttemptMode == AssessmentAttemptMode.BlindMock && !a.Passed);

        // Pass weak review -> restores halved interval (+3d), Mastered restored, WeakReviewPending cleared
        var d5 = progress.Topics["CSJ18"].ReviewOn!.Value;
        Interviews.SubmitInterviewSimulation(
            csj18, progress, d5, Now.AddDays(7),
            challenge.ModelAnswer, ["1", "2"], 92, "offline-rubric", "ok",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "next");
        Assert.Equal(3, progress.Topics["CSJ18"].ReviewIntervalDays);
        Assert.True(progress.Topics["CSJ18"].Mastered);
        Assert.False(progress.Topics["CSJ18"].WeakReviewPending);
        Assert.Equal(d5.AddDays(3), progress.Topics["CSJ18"].ReviewOn);
    }

    [Fact]
    public void FirstFailThenFirstPassSchedulesPlusThreeDaysAndLockedBlindMockFailDoesNotUnlockDownstream()
    {
        var csj00 = Planner.Find("CSJ00")!;
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });

        // BlindMock fail on unmastered root chapter CSJ00 must NOT unlock CSJ01
        Interviews.RecordMockInterviewOutcome(csj00, progress, Date, new InterviewSimulationRecord(
            Date, "ضعف", ["1"], 40, false, "offline-rubric", "نقص", [], ["نوع"], [], "مرور"));
        Assert.False(Planner.Unlocked(csj01, progress));

        // Unmastered CSJ18: first-ever Official fail -> then first-ever Official pass -> must schedule Step 0 (+3d, NOT +10d!)
        var csj18 = Planner.Find("CSJ18")!;
        for (var i = 0; i <= 17; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        var challenge = csj18.Source.JobReady!.Interview!;
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now);
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(3),
            "ناکامل", ["1", "2"], 50, "offline-rubric", "نقص", [], [challenge.Rubric[0].Criterion], [], "مرور");
        Assert.False(progress.Topics["CSJ18"].Mastered);

        var d1 = Date.AddDays(1);
        Interviews.JumpToInterviewSimulator(csj18, progress, d1, Now.AddDays(1));
        Interviews.SubmitInterviewSimulation(
            csj18, progress, d1, Now.AddDays(1).AddMinutes(3),
            challenge.ModelAnswer, ["1", "2"], 95, "offline-rubric", "ok",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "ok");

        Assert.True(progress.Topics["CSJ18"].Mastered);
        Assert.Equal(0, progress.Topics["CSJ18"].ReviewStep);
        Assert.Equal(d1.AddDays(3), progress.Topics["CSJ18"].ReviewOn);

        // StudyTime.Week must not double count CSJ01 official interview attempts
        var mockChallenge = csj01.Source.JobReady!.Interview!;
        Interviews.JumpToInterviewSimulator(csj01, progress, d1, Now.AddDays(1));
        Interviews.SubmitInterviewSimulation(
            csj01, progress, d1, Now.AddDays(1).AddMinutes(5),
            mockChallenge.ModelAnswer, ["1", "2"], 95, "offline-rubric", "ok",
            mockChallenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "ok");
        Assert.Empty(progress.Topics["CSJ01"].Attempts);
        var week = StudyTime.Week(progress, d1, d1.AddDays(2));
        Assert.Equal(2, week.Assessments); // 1 for CSJ18 on d1 + 1 for CSJ01 on d1
    }

    [Fact]
    public async Task ReviewerEvaluateInterviewRespectsCustomPassThresholdAndRedFlagCap()
    {
        var csj18 = Planner.Find("CSJ18")!.Source;
        var challenge = csj18.JobReady!.Interview!;
        string? capturedPrompt = null;
        string responsePayload = "";

        using var http = new HttpClient(new StubAiHandler(reqBody =>
        {
            capturedPrompt = reqBody;
            return responsePayload;
        }));

        var profile = new ResolvedAiProfile(
            AiProviderKind.OpenRouter,
            new Uri("http://127.0.0.1/api/v1/chat/completions"),
            "test/mock-model",
            AiReasoningLevel.Off,
            "test-key",
            IsDefaultFreeOpenRouter: true);
        var reviewer = new Reviewer(http, profile);

        // Case 1: Model awards 75 against passScore 85 -> must evaluate as Failed
        responsePayload = System.Text.Json.JsonSerializer.Serialize(new
        {
            choices = new[]
            {
                new
                {
                    message = new
                    {
                        content = System.Text.Json.JsonSerializer.Serialize(new
                        {
                            score = 75,
                            summary = "پاسخ نسبتا خوب ولی حد نصاب ۸۵ را نگرفته است.",
                            criterionScores = challenge.Rubric.Select((r, idx) => new
                            {
                                criterion = r.Criterion,
                                earnedPoints = idx < 3 ? r.Weight : 0,
                                covered = idx < 3,
                                note = "ثبت شد"
                            }),
                            missingPoints = new[] { challenge.Rubric[3].Criterion },
                            detectedRedFlags = Array.Empty<string>(),
                            followUpFeedback = "خوب",
                            nextHint = "پوشش معیار آخر"
                        })
                    }
                }
            }
        });

        var eval75 = await reviewer.EvaluateInterview(csj18, "پاسخ کامل درباره IQueryable و AsNoTracking", ["۱"], CancellationToken.None, passScore: 85);
        Assert.NotNull(capturedPrompt);
        Assert.Contains("85", capturedPrompt);
        Assert.False(eval75.Passed);
        Assert.Equal(85, eval75.PassScore);

        // Case 2: Red flag detected even with high scores -> capped at 85 - 6 = 79 -> Failed
        responsePayload = System.Text.Json.JsonSerializer.Serialize(new
        {
            choices = new[]
            {
                new
                {
                    message = new
                    {
                        content = System.Text.Json.JsonSerializer.Serialize(new
                        {
                            score = 95,
                            summary = "با وجود نکات درست، یک دام مهم رخ داده است.",
                            criterionScores = challenge.Rubric.Select(r => new
                            {
                                criterion = r.Criterion,
                                earnedPoints = r.Weight,
                                covered = true,
                                note = "ثبت شد"
                            }),
                            missingPoints = Array.Empty<string>(),
                            detectedRedFlags = new[] { challenge.Rubric[0].RedFlagHint! },
                            followUpFeedback = "خوب",
                            nextHint = "اصلاح دام"
                        })
                    }
                }
            }
        });

        var evalRedFlag = await reviewer.EvaluateInterview(csj18, "پاسخ با یک فرض اشتباه", ["۱"], CancellationToken.None, passScore: 85);
        Assert.Equal(79, evalRedFlag.Score);
        Assert.False(evalRedFlag.Passed);
    }

    [Fact]
    public void LockedTestOutFailureAllowsSubmittingRemedialLessonAndReopensCompletedLabOnFailure()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 60 });

        // CSJ18 is locked; fail Test-Out on Criterion 0 (Lesson 0 + CSJ18-LAB-01)
        var challenge = csj18.Source.JobReady!.Interview!;
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now, testOut: true);
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(2),
            "ناقص", ["۱", "۲"], score: 60, "offline-rubric", "نقص",
            [challenge.Rubric[1].Criterion, challenge.Rubric[2].Criterion, challenge.Rubric[3].Criterion],
            [challenge.Rubric[0].Criterion], [], "مرور", isTestOut: true);

        Assert.True(progress.Topics["CSJ18"].RemedialReturnToInterview);

        // User completes remedial Lesson 0 + CSJ18-LAB-01 directly even though chapter is still locked!
        var engine = new StudySessionEngine(Planner);
        engine.Start(progress, csj18, Date, Now.AddMinutes(3), new StudyStartOptions(LessonPosition: 0, AllowOutsideBudget: true));
        engine.Submit(csj18, progress, Date, Now.AddMinutes(5));
        Assert.DoesNotContain(0, progress.Topics["CSJ18"].RemedialLessonResumeIndices);

        var nextLab = Planner.Next(csj18, progress, Date)!;
        Assert.Equal(StudyStage.PracticalLab, nextLab.Stage);
        Assert.Equal("CSJ18-LAB-01", nextLab.LabId);

        engine.Start(progress, csj18, Date, Now.AddMinutes(6), new StudyStartOptions(LabId: "CSJ18-LAB-01", AllowOutsideBudget: true));
        engine.Submit(csj18, progress, Date, Now.AddMinutes(10));
        Assert.Empty(progress.Topics["CSJ18"].RemedialLabIds);
        Assert.Equal(LabProgressStatus.Completed, progress.LabProgress["CSJ18-LAB-01"].Status);

        // While STILL locked: failing Test-Out retake on Criterion 0 reopens completed CSJ18-LAB-01
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now.AddMinutes(11), testOut: true);
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(13),
            "باز هم ناقص", ["۱", "۲"], score: 60, "offline-rubric", "نقص",
            [challenge.Rubric[1].Criterion, challenge.Rubric[2].Criterion, challenge.Rubric[3].Criterion],
            [challenge.Rubric[0].Criterion], [], "مرور", isTestOut: true);

        Assert.Equal(LabProgressStatus.InProgress, progress.LabProgress["CSJ18-LAB-01"].Status);
        Assert.True(progress.LabProgress["CSJ18-LAB-01"].RemainingEstimatedMinutes > 0);
        Assert.Equal(StudyStage.Lesson, Planner.Next(csj18, progress, Date)!.Stage);

        // Still locked: complete remedial Lesson 0 + reopened CSJ18-LAB-01, then submit PASSING final Test-Out retake!
        engine.Start(progress, csj18, Date, Now.AddMinutes(14), new StudyStartOptions(LessonPosition: 0, AllowOutsideBudget: true));
        engine.Submit(csj18, progress, Date, Now.AddMinutes(16));
        engine.Start(progress, csj18, Date, Now.AddMinutes(17), new StudyStartOptions(LabId: "CSJ18-LAB-01", AllowOutsideBudget: true));
        engine.Submit(csj18, progress, Date, Now.AddMinutes(20));

        Assert.Equal(StudyStage.Assessment, Planner.Next(csj18, progress, Date)!.Stage);
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now.AddMinutes(21), testOut: true);
        var finalPass = Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(25),
            "پاسخ کامل و دقیق", ["۱", "۲"], score: 92, "offline-rubric", "عالی",
            [.. challenge.Rubric.Select(r => r.Criterion)],
            [], [], "تسلط کامل", isTestOut: true);

        Assert.True(finalPass.Passed);
        Assert.True(progress.Topics["CSJ18"].Mastered);
        Assert.True(progress.Topics["CSJ18"].EverMastered);
        Assert.False(progress.Topics["CSJ18"].RemedialReturnToInterview);
        var childChapter = Planner.Graph.Catalog.First(t => t.Prerequisites.Contains("CSJ18"));
        Assert.DoesNotContain(Planner.BlockingPrerequisites(childChapter, progress), b => b.Id == "CSJ18");

        // Passing only a bonus scenario (ScenarioIndex = 1) or failing a BlindMock does NOT satisfy WeakReviewPending in PrerequisiteGraph
        var bonusOnlyProgress = new StudyProgress
        {
            AssessmentAttempts =
            [
                new UserAssessmentAttempt(
                    Guid.NewGuid(), "CSJ18", ScenarioOrder: 1, AssessmentAttemptMode.Official,
                    "offline-rubric", "bonus only", ["۱"], [0], [], 90, 70, true, [], [], [], Now),
                new UserAssessmentAttempt(
                    Guid.NewGuid(), "CSJ18", ScenarioOrder: 0, AssessmentAttemptMode.BlindMock,
                    "offline-rubric", "blind mock fail", ["۱"], [], [0], 55, 70, false, ["c"], [], [], Now.AddMinutes(1))
            ]
        };
        bonusOnlyProgress.Topics["CSJ18"] = new StudyTopicProgress
        {
            Mastered = false,
            EverMastered = false,
            WeakReviewPending = true,
            InterviewAttempts =
            [
                new InterviewSimulationRecord(Date, "bonus only", ["۱"], 90, true, "offline-rubric", "bonus only", ["c"], [], [], "ok", ScenarioIndex: 1)
            ]
        };
        Assert.Contains(Planner.BlockingPrerequisites(childChapter, bonusOnlyProgress), b => b.Id == "CSJ18");

        bonusOnlyProgress.Topics["CSJ18"].InterviewAttempts.Add(
            new InterviewSimulationRecord(Date, "primary passed", ["۱"], 92, true, "offline-rubric", "primary passed", ["c"], [], [], "ok", ScenarioIndex: 0));
        bonusOnlyProgress.AssessmentAttempts.Add(
            new UserAssessmentAttempt(
                Guid.NewGuid(), "CSJ18", ScenarioOrder: 0, AssessmentAttemptMode.Review,
                "offline-rubric", "primary passed", ["۱"], [0], [], 92, 70, true, [], [], [], Now.AddMinutes(5)));
        Assert.DoesNotContain(Planner.BlockingPrerequisites(childChapter, bonusOnlyProgress), b => b.Id == "CSJ18");
    }

    [Fact]
    public async Task PracticeAttemptsExcludedFromStudyTimeEarlyReviewDoesNotAdvanceAndAiParserRejectsEmptyScore()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var csj19 = Planner.Find("CSJ19")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 45, PassThresholdPercent = 80 });
        for (var i = 0; i <= 17; i++)
            progress.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };

        var challenge = csj18.Source.JobReady!.Interview!;

        // 1. Failing 0/100 on unmastered CSJ18 with WeakReviewPending=true must NOT unlock CSJ19 (R2-P0-03)
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now);
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(2),
            "پاسخ ناکامل", ["۱", "۲"], score: 0, "offline-rubric", "رد",
            [], [.. challenge.Rubric.Select(r => r.Criterion)], [], "مرور");
        Assert.False(Planner.Unlocked(csj19, progress));

        // 2. Pass CSJ18 on Date -> ReviewStep = 0, ReviewOn = Date + 3d; re-submit same day BEFORE ReviewOn -> step stays 0!
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now.AddMinutes(4));
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(6),
            challenge.ModelAnswer, ["۱", "۲"], score: 92, "offline-rubric", "قبول",
            [.. challenge.Rubric.Select(r => r.Criterion)], [], [], "عالی");
        Assert.Equal(0, progress.Topics["CSJ18"].ReviewStep);
        Assert.Equal(Date.AddDays(3), progress.Topics["CSJ18"].ReviewOn);

        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now.AddMinutes(8));
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(10),
            challenge.ModelAnswer, ["۱", "۲"], score: 98, "offline-rubric", "تکرار همان روز",
            [.. challenge.Rubric.Select(r => r.Criterion)], [], [], "تثبیت");
        Assert.Equal(0, progress.Topics["CSJ18"].ReviewStep);
        Assert.Equal(Date.AddDays(3), progress.Topics["CSJ18"].ReviewOn);

        // 3. Optional scenario (ScenarioIndex = 1, countAsOfficialReview = false) records Practice and is excluded from StudyTime.Week
        var practiceBefore = progress.AssessmentAttempts.Count;
        Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(12),
            "تمرین اختیاری سناریو ۲", ["۱"], score: 90, "offline-rubric", "خوب",
            [csj18.Source.JobReady.AllInterviews[1].Rubric[0].Criterion], [], [], "تمرین",
            scenarioIndex: 1, countAsOfficialReview: false);
        Assert.Equal(practiceBefore + 1, progress.AssessmentAttempts.Count);
        Assert.Equal(AssessmentAttemptMode.Practice, progress.AssessmentAttempts[^1].AttemptMode);
        Assert.Equal(Date, progress.AssessmentAttempts[^1].StudyDate);
        var week = StudyTime.Week(progress, Date, Date.AddDays(1));
        Assert.Equal(3, week.Assessments); // 3 official attempts on Date; Practice attempt excluded

        // 4. Failed Test-Out on legacy v3 chapter (CSJ01) without finished lessons routes back to StudyStage.Lesson
        var csj01 = Planner.Find("CSJ01")!;
        var v3Prog = new StudyProgress();
        Planner.Configure(v3Prog, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        var v3Challenge = csj01.Source.JobReady!.Interview!;
        Interviews.JumpToInterviewSimulator(csj01, v3Prog, Date, Now, testOut: true);
        Interviews.SubmitInterviewSimulation(
            csj01, v3Prog, Date, Now.AddMinutes(2),
            "پاسخ ضعیف", ["۱", "۲"], score: 30, "offline-rubric", "رد",
            [], [v3Challenge.Rubric[0].Criterion], [], "درس را بخوان", isTestOut: true);
        Assert.Equal(StudyStage.Lesson, v3Prog.Topics["CSJ01"].Stage);

        // 5. Paraphrased AI red flag matches fuzzy rubric target -> CSJ18-LAB-02
        var fuzzyProgress = new StudyProgress();
        Planner.Configure(fuzzyProgress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        Interviews.JumpToInterviewSimulator(csj18, fuzzyProgress, Date, Now, testOut: true);
        Interviews.SubmitInterviewSimulation(
            csj18, fuzzyProgress, Date, Now.AddMinutes(3),
            "پاسخ", ["۱", "۲"], score: 60, "ai", "نقص",
            [challenge.Rubric[0].Criterion, challenge.Rubric[1].Criterion, challenge.Rubric[2].Criterion],
            [],
            ["استفادهٔ سراسری از AsSplitQuery برای همهٔ کوئری‌ها بدون تراکنش RepeatableRead"],
            "مرور", isTestOut: true);
        Assert.Contains("CSJ18-LAB-02", fuzzyProgress.Topics["CSJ18"].RemedialLabIds);

        // 6. Evaluator rejects JSON omitting both score and criterionScores, and Reviewer clamps pass threshold
        var emptyPayload = System.Text.Json.JsonSerializer.Serialize(new
        {
            choices = new[] { new { message = new { content = """{"summary":"فقط متن بدون نمره"}""" } } }
        });

        using var badScoreHttp = new HttpClient(new StubAiHandler(_ => emptyPayload));
        var prof = new ResolvedAiProfile(AiProviderKind.OpenRouter, new Uri("http://127.0.0.1/api/v1/chat/completions"), "m", AiReasoningLevel.Off, "k", true);
        var rev = new Reviewer(badScoreHttp, prof);
        await Assert.ThrowsAsync<InvalidDataException>(() => rev.EvaluateInterview(csj18.Source, "پاسخ معتبر", ["۱"], CancellationToken.None));

        var partialWeights = InterviewRubricScorer.Evaluate(challenge, new(
            80, "خلاصه آزمایشی فارسی برای آزمون حد نصاب پویا.",
            challenge.Rubric.Select(r => new InterviewCriterionCandidate(r.Criterion, (int)Math.Floor(r.Weight * 0.72), false, null)).ToArray(),
            null, null, null, null), passScore: 85);
        Assert.All(partialWeights.CriterionScores, c => Assert.False(c.Covered));
    }

    [Fact]
    public void TestOutMasteredWithoutSkippingPrereqsAllowsScheduledReviewAndCustomThresholds()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        var challenge = csj18.Source.JobReady!.Interview!;

        // Pass Test-Out on locked CSJ18 WITHOUT calling ApplyTestOutPrerequisiteSkip
        Interviews.JumpToInterviewSimulator(csj18, progress, Date, Now, testOut: true);
        var pass = Interviews.SubmitInterviewSimulation(
            csj18, progress, Date, Now.AddMinutes(3),
            challenge.ModelAnswer, ["اول", "دوم"],
            score: 90, "offline-rubric", "عالی",
            challenge.Rubric.Select(r => r.Criterion).ToArray(),
            [], [], "تکمیل", isTestOut: true);

        Assert.True(pass.Passed);
        var state = progress.Topics["CSJ18"];
        Assert.True(state.Mastered);
        Assert.Equal(StudyStage.Review, state.Stage);
        Assert.False(Planner.Unlocked(csj18, progress)); // prereqs unmet
        var dueDate = state.ReviewOn!.Value;

        // Plan + BuildDailyPlan + Planner.Next + StudySessionEngine.Start must still include scheduled Review
        Assert.Contains(Planner.Plan(progress, dueDate, Now.AddDays(3)), t => t.Topic.Id == "CSJ18" && t.Stage == StudyStage.Review);
        Assert.Contains(Planner.BuildDailyPlan(progress, dueDate).RemainingSteps, s => s.Task.Topic.Id == "CSJ18" && s.Task.Stage == StudyStage.Review);
        Assert.Equal(StudyStage.Review, Planner.Next(csj18, progress, dueDate)!.Stage);
        var sessions = new StudySessionEngine(Planner);
        sessions.Start(progress, csj18, dueDate, Now.AddDays(3));
        Assert.True(progress.Topics["CSJ18"].Open);
        Assert.Equal(StudyStage.Review, progress.Topics["CSJ18"].Stage);

        // Verify custom PassThresholdPercent propagation (50 passes at 50; 85 fails at 80)
        var csj00 = Planner.Find("CSJ00")!;
        var qTwo = new[]
        {
            new StudyQuestion("s1", "p1", "0", "f1", ["a", "b"]),
            new StudyQuestion("s2", "p2", "0", "f2", ["a", "b"])
        };
        var state50 = new StudyTopicProgress { Stage = StudyStage.Assessment, Draft = ["0", "1"] };
        var attempt50 = AssessmentGrader.Grade(csj00, state50, qTwo, Date, passThreshold: 50);
        Assert.Equal(50, attempt50.Score);
        Assert.Equal(50, attempt50.PassThreshold);
        Assert.True(attempt50.Passed);

        var qFive = new[]
        {
            new StudyQuestion("s1", "p1", "0", "f1", ["a", "b"]),
            new StudyQuestion("s2", "p2", "0", "f2", ["a", "b"]),
            new StudyQuestion("s3", "p3", "0", "f3", ["a", "b"]),
            new StudyQuestion("s4", "p4", "0", "f4", ["a", "b"]),
            new StudyQuestion("s5", "p5", "0", "f5", ["a", "b"])
        };
        var state80 = new StudyTopicProgress { Stage = StudyStage.Assessment, Draft = ["0", "0", "0", "0", "1"] };
        var attempt85 = AssessmentGrader.Grade(csj00, state80, qFive, Date, passThreshold: 85);
        Assert.Equal(80, attempt85.Score);
        Assert.Equal(85, attempt85.PassThreshold);
        Assert.False(attempt85.Passed);
    }

    [Fact]
    public void StudyTimeWeekExcludesTestOutFailures()
    {
        var progress = new StudyProgress();
        progress.AssessmentAttempts.AddRange([
            new UserAssessmentAttempt(Guid.NewGuid(), "CSJ18", 0, AssessmentAttemptMode.TestOut, "offline-rubric", "ans", [], [], [], 40, 70, false, ["c0"], [], [], Now, Date),
            new UserAssessmentAttempt(Guid.NewGuid(), "CSJ18", 0, AssessmentAttemptMode.BlindMock, "offline-rubric", "ans", [], [], [], 50, 70, false, ["c0"], [], [], Now.AddMinutes(1), Date),
            new UserAssessmentAttempt(Guid.NewGuid(), "CSJ18", 0, AssessmentAttemptMode.Practice, "offline-rubric", "ans", [], [], [], 60, 70, false, ["c0"], [], [], Now.AddMinutes(2), Date)
        ]);

        var beforeOfficial = StudyTime.Week(progress, Date.AddDays(-6), Date.AddDays(1));
        Assert.Equal(0, beforeOfficial.Assessments);
        Assert.Equal(0, beforeOfficial.Passed);

        progress.AssessmentAttempts.Add(
            new UserAssessmentAttempt(Guid.NewGuid(), "CSJ00", 0, AssessmentAttemptMode.Official, "offline-rubric", "ans", [], [], [], 55, 70, false, ["c0"], [], [], Now.AddMinutes(3), Date));

        var afterOfficial = StudyTime.Week(progress, Date.AddDays(-6), Date.AddDays(1));
        Assert.Equal(1, afterOfficial.Assessments);
        Assert.Equal(0, afterOfficial.Passed);
    }

    [Fact]
    public void Wave1Regressions_ScheduledReviewOfTestOutDoesNotLockMockBatchUnionsAndScorerFallback()
    {
        var csj18 = Planner.Find("CSJ18")!;
        var csj19 = Planner.Find("CSJ19")!;
        var csj01 = Planner.Find("CSJ01")!;
        var challenge18 = csj18.Source.JobReady!.Interview!;

        // 1. Test-Out mastered CSJ18 without skipping prereqs -> fail scheduled Review -> must NOT trigger lockedUnmasteredFlow or lock CSJ19
        var prog = new StudyProgress();
        Planner.Configure(prog, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        Interviews.JumpToInterviewSimulator(csj18, prog, Date, Now, testOut: true);
        Interviews.SubmitInterviewSimulation(
            csj18, prog, Date, Now.AddMinutes(3),
            challenge18.ModelAnswer, ["۱", "۲"], score: 92, "offline-rubric", "قبول",
            [.. challenge18.Rubric.Select(r => r.Criterion)], [], [], "تکمیل", isTestOut: true);

        var due1 = prog.Topics["CSJ18"].ReviewOn!.Value;
        Interviews.JumpToInterviewSimulator(csj18, prog, due1, Now.AddDays(1));
        Interviews.SubmitInterviewSimulation(
            csj18, prog, due1, Now.AddDays(1).AddMinutes(2),
            "ناقص", ["۱", "۲"], score: 50, "offline-rubric", "نیاز به مرور",
            [challenge18.Rubric[1].Criterion], [challenge18.Rubric[0].Criterion], [], "مرور",
            countAsOfficialReview: true, isTestOut: true);

        Assert.True(prog.Topics["CSJ18"].WeakReviewPending);
        Assert.NotNull(prog.Topics["CSJ18"].ReviewOn);
        Assert.DoesNotContain(Planner.BlockingPrerequisites(csj19, prog), b => b.Id == "CSJ18");
        Assert.Equal(AssessmentAttemptMode.Review, prog.AssessmentAttempts[^1].AttemptMode);

        // Future WeakReviewPending (ReviewOn > due1) is NOT auto-scheduled into Today before ReviewOn arrives,
        // yet manual launch from Chapter Hub/Calendar still works and keeps cursor on remaining lab!
        Assert.Null(Planner.Next(csj18, prog, due1));
        var scheduledWeakDate = prog.Topics["CSJ18"].ReviewOn!.Value;
        Assert.True(scheduledWeakDate > due1);
        var dueRemedial = Planner.Next(csj18, prog, scheduledWeakDate);
        Assert.NotNull(dueRemedial);
        Assert.Equal(StudyStage.Lesson, dueRemedial.Stage);

        var engine = new StudySessionEngine(Planner);
        engine.Start(prog, csj18, due1, Now.AddDays(1).AddMinutes(3), new(LessonPosition: dueRemedial.LessonPosition, AllowOutsideBudget: true));
        engine.Submit(csj18, prog, due1, Now.AddDays(1).AddMinutes(5));
        Assert.Equal(StudyStage.PracticalLab, prog.Topics["CSJ18"].Stage);
        Assert.Equal("CSJ18-LAB-01", prog.Topics["CSJ18"].ActiveLabId);

        // 2. RecordMockInterviewBatch with 2 failed scenarios from SAME chapter unions remedials, increments WeakReviewStep once, normalizes RedFlag score
        var mockProg = new StudyProgress();
        Planner.Configure(mockProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        mockProg.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 24 };
        var sc0 = csj01.Source.JobReady!.AllInterviews[0];
        var sc1 = csj01.Source.JobReady!.AllInterviews[1];
        var batchCount = Interviews.RecordMockInterviewBatch(mockProg, Date,
        [
            (csj01, new InterviewSimulationRecord(Date, "پاسخ ۱", ["a"], 95, true, "offline-rubric", "دام ۱", [], [sc0.Rubric[0].Criterion], [sc0.Rubric[0].RedFlagHint!], "h1", ScenarioIndex: 0)),
            (csj01, new InterviewSimulationRecord(Date, "پاسخ ۲", ["b"], 50, false, "offline-rubric", "دام ۲", [], [sc1.Rubric[^1].Criterion], [], "h2", ScenarioIndex: 1))
        ], now: Now);

        Assert.Equal(1, batchCount);
        Assert.Equal(1, mockProg.Topics["CSJ01"].WeakReviewStep);
        Assert.Equal(12, mockProg.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(Date.AddDays(1), mockProg.Topics["CSJ01"].ReviewOn);
        Assert.Contains(0, mockProg.Topics["CSJ01"].RemedialLessonResumeIndices);
        Assert.Equal(64, mockProg.Topics["CSJ01"].InterviewAttempts[0].Score);
        Assert.False(mockProg.Topics["CSJ01"].InterviewAttempts[0].Passed);

        // 2b. RecordMockInterviewBatch mixing clean PASS + FAIL on same mastered chapter must shrink interval cleanly (never cancel out)
        var mixedProg = new StudyProgress();
        Planner.Configure(mixedProg, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });
        mixedProg.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 24, ReviewOn = Date };
        var mixedWeak = Interviews.RecordMockInterviewBatch(mixedProg, Date,
        [
            (csj01, new InterviewSimulationRecord(Date, "پاسخ ۱", ["a"], 95, true, "offline-rubric", "عالی", [.. sc0.Rubric.Select(r => r.Criterion)], [], [], "ok", ScenarioIndex: 0)),
            (csj01, new InterviewSimulationRecord(Date, "پاسخ ۲", ["b"], 45, false, "offline-rubric", "ضعیف", [], [sc1.Rubric[^1].Criterion], [], "h2", ScenarioIndex: 1))
        ], now: Now);
        Assert.Equal(1, mixedWeak);
        Assert.True(mixedProg.Topics["CSJ01"].WeakReviewPending);
        Assert.False(mixedProg.Topics["CSJ01"].Mastered);
        Assert.Equal(12, mixedProg.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(Date.AddDays(1), mixedProg.Topics["CSJ01"].ReviewOn);

        // 3. Failed Test-Out attempt must NOT mark Today's 20m budget consumed
        var testOutBudgetProg = UnlockUpToCsj17(dailyMinutes: 20);
        var unlock18Prog = new StudyProgress();
        Planner.Configure(unlock18Prog, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 20 });
        unlock18Prog.Topics["CSJ00"] = new StudyTopicProgress { Mastered = true, EverMastered = true };
        var scCsj01 = csj01.Source.JobReady!.Interview!;
        Interviews.JumpToInterviewSimulator(csj01, unlock18Prog, Date, Now, testOut: true);
        Interviews.SubmitInterviewSimulation(csj01, unlock18Prog, Date, Now.AddMinutes(2),
            "غلط", ["a"], 30, "offline-rubric", "رد", [], [scCsj01.Rubric[0].Criterion], [], "درس", isTestOut: true);
        Assert.False(StudyTracker.DayStatus(unlock18Prog, Planner, Date, Date, Now.AddMinutes(2)).IsCompleted);

        // 4. InterviewRubricScorer extracts partial-point missing criteria when AI marks covered=true with Score < PassScore
        var evaluated = InterviewRubricScorer.Evaluate(challenge18, new(
            60, "خلاصه فارسی ارزیابی جزئی",
            challenge18.Rubric.Select(r => new InterviewCriterionCandidate(r.Criterion, r.Weight / 2, Covered: true, "ناقص")).ToArray(),
            null, null, null, null));
        Assert.False(evaluated.Passed);
        Assert.NotEmpty(evaluated.MissingPoints);
    }

    [Fact]
    public void CustomReviewMultiplierAndMaxIntervalPropagateFromSettingsThroughSimulator()
    {
        var csj00 = Planner.Find("CSJ00")!;
        var challenge = csj00.Source.JobReady!.Interview!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new()
        {
            Paths = [Lesson.CSharpCoreSubject],
            DailyMinutes = 30,
            ReviewMultiplier = 1.5,
            ReviewMaxIntervalDays = 14
        });

        progress.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            EverMastered = true,
            Stage = StudyStage.Review,
            ReviewIntervalDays = 10,
            ReviewOn = Date
        };

        var passOutcome = Interviews.SubmitInterviewSimulationWithSchedule(
            csj00, progress, Date, Now.AddMinutes(2),
            challenge.ModelAnswer, ["۱", "۲"], 92, "offline-rubric", "قبول",
            [.. challenge.Rubric.Select(r => r.Criterion)], [], [], "عالی", countAsOfficialReview: true);
        Assert.Equal(14, passOutcome.ScheduleUpdate?.NewIntervalDays);
        Assert.Equal(14, progress.Topics["CSJ00"].ReviewIntervalDays);

        var nextDay = Date.AddDays(14);
        var lapseOutcome = Interviews.SubmitInterviewSimulationWithSchedule(
            csj00, progress, nextDay, Now.AddDays(14).AddMinutes(2),
            "پاسخ ناقص", ["۱", "۲"], 55, "offline-rubric", "نیاز به مرور",
            [], [challenge.Rubric[0].Criterion], [], "مرور", countAsOfficialReview: true);
        Assert.Equal(ReviewScheduleChangeKind.RelearnScheduled, lapseOutcome.ScheduleUpdate?.Kind);
        Assert.Equal(9, lapseOutcome.ScheduleUpdate?.NewIntervalDays);
        Assert.Equal(9, progress.Topics["CSJ00"].ReviewIntervalDays);
        Assert.True(progress.Topics["CSJ00"].WeakReviewPending);
    }

    static StudyProgress UnlockUpToCsj17(int dailyMinutes)
    {
        var p = new StudyProgress();
        Planner.Configure(p, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = dailyMinutes });
        for (var i = 0; i <= 17; i++)
            p.Topics[$"CSJ{i:00}"] = new StudyTopicProgress { Mastered = true, EverMastered = true };
        return p;
    }

    sealed class StubAiHandler(Func<string, string> responder) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            var body = request.Content is null ? "" : await request.Content.ReadAsStringAsync(cancellationToken);
            var json = responder(body);
            return new HttpResponseMessage(System.Net.HttpStatusCode.OK)
            {
                Content = new StringContent(json, System.Text.Encoding.UTF8, "application/json")
            };
        }
    }
}
