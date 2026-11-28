using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Reviewing;

namespace ILearn.Tests;

public sealed class JobReadyCoreTrackTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 0, 0, TimeSpan.Zero);
    static readonly CurriculumSnapshot Content = LoadPack();
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Content));
    static readonly StudySessionEngine Sessions = new(Planner);

    static CurriculumSnapshot LoadPack()
    {
        var path = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        return CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
    }

    [Fact]
    public void PackSeparatesCoreAndReferenceTracksAndPreservesInterviewRubrics()
    {
        var coreCourses = Content.Courses.Where(c => c.IsCore).ToArray();
        var refCourses = Content.Courses.Where(c => !c.IsCore).ToArray();

        Assert.Single(coreCourses);
        Assert.Equal(Lesson.CSharpCoreSubject, coreCourses[0].Id);
        Assert.NotNull(coreCourses[0].PlacementQuestions);
        Assert.Equal(12, coreCourses[0].PlacementQuestions!.Length);

        Assert.Equal(12, refCourses.Length);
        var coreLessons = Content.Lessons.Where(l => l.Subject == Lesson.CSharpCoreSubject).ToArray();
        Assert.Equal(25, coreLessons.Length);
        Assert.Equal("CSJ00", coreLessons[0].Id);
        Assert.True(coreLessons[0].JobReady?.IsFoundationPrimer);
        Assert.Equal("CSJ24", coreLessons[^1].Id);
        Assert.Equal(
            [.. Enumerable.Range(0, 25).Select(i => $"CSJ{i:00}")],
            [.. coreLessons.Select(l => l.Id)]);
        var interviewLessons = coreLessons.Skip(1).ToArray();
        Assert.All(interviewLessons, l =>
        {
            var meta = l.JobReady!;
            Assert.NotNull(meta.Interview);
            Assert.NotNull(meta.AdditionalInterviews);
            Assert.NotEmpty(meta.AdditionalInterviews!);
            Assert.All(meta.AllInterviews, iv =>
            {
                Assert.InRange(iv.FollowUps.Length, 1, 2);
                Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
            });
        });
        Assert.Equal(60, interviewLessons.Sum(l => l.JobReady!.AllInterviews.Count));
        Assert.Equal(57, coreLessons.Sum(l => l.Sessions.Length));
        foreach (var splitId in new[] { "CSJ06", "CSJ07", "CSJ13", "CSJ15", "CSJ21", "CSJ22", "CSJ23" })
        {
            var splitLesson = coreLessons.Single(l => l.Id == splitId);
            Assert.Equal(3, splitLesson.Sessions.Length);
        }

        Assert.All(coreLessons, l =>
        {
            Assert.False(string.IsNullOrWhiteSpace(l.Example), $"{l.Id} missing Example");
            Assert.False(string.IsNullOrWhiteSpace(l.ExampleOutput), $"{l.Id} missing ExampleOutput");
        });

        var coreKinds = coreLessons.SelectMany(l => l.Activities).Select(a => a.Kind).ToHashSet(StringComparer.Ordinal);
        foreach (var expectedKind in new[] { "choice", "explain", "workshop", "fill-blank", "bug-line", "order", "match", "repair" })
            Assert.Contains(expectedKind, coreKinds);

        Assert.All(interviewLessons.SelectMany(l => l.JobReady!.AllInterviews), iv =>
        {
            Assert.False(string.IsNullOrWhiteSpace(iv.Code));
            Assert.True(iv.Rubric.Length >= 3);
            Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
            Assert.True(iv.Rubric.Count(r => !string.IsNullOrWhiteSpace(r.RedFlagHint)) >= 2);
        });

        Assert.Equal("multi-choice", Content.StudyAssessments["CSJ05"][0][0].Kind);
        Assert.Equal("order", Content.StudyAssessments["CSJ16"][0][0].Kind);

        foreach (var lesson in coreLessons.Skip(1))
        {
            Assert.NotNull(lesson.JobReady);
            var jr = lesson.JobReady!;
            Assert.False(jr.IsFoundationPrimer);
            Assert.True(jr.RedFlags.Length >= 3, $"{lesson.Id} needs >=3 RedFlags");
            Assert.InRange(jr.ProjectChecklist.Length, 2, 3);
            Assert.NotNull(jr.Interview);
            var iv = jr.Interview!;
            Assert.InRange(iv.FollowUps.Length, 1, 2);
            Assert.False(string.IsNullOrWhiteSpace(iv.ModelAnswer));
            Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
        }

        Assert.Equal(433, Content.Lessons.Count(l => l.Subject != Lesson.CSharpCoreSubject));
    }

    [Fact]
    public void CoursePlacementBelowSeventyActivatesFoundationPrimerWhileHighScoreSkipsIt()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var primerTopic = Planner.Find("CSJ00")!;
        var firstInterviewTopic = Planner.Find("CSJ01")!;

        // Low placement score (< 70%): activates CSJ00 primer as next unlocked step
        var lowProgress = new StudyProgress();
        Planner.Configure(lowProgress, new() { Paths = [core.Id], DailyMinutes = 45 });
        Assert.True(StudySessionEngine.NeedsCoursePlacement(core, lowProgress));

        var wrongAnswers = core.PlacementQuestions!.Select(q => (q.AnswerIndex + 1) % q.Options.Length).ToArray();
        var lowResult = Sessions.RecordCoursePlacement(core, lowProgress, wrongAnswers, Date);

        Assert.False(StudySessionEngine.NeedsCoursePlacement(core, lowProgress));
        Assert.True(lowResult.NeedsFoundationPrimer);
        Assert.True(lowResult.Score < 70);
        Assert.True(Planner.Unlocked(primerTopic, lowProgress));
        Assert.False(Planner.Unlocked(firstInterviewTopic, lowProgress));
        Assert.False(lowProgress.Topics.GetValueOrDefault("CSJ00")?.Mastered == true);

        // High placement score (>= 70%): auto-masters CSJ00 and unlocks CSJ01 immediately
        var highProgress = new StudyProgress();
        Planner.Configure(highProgress, new() { Paths = [core.Id], DailyMinutes = 45 });
        var rightAnswers = core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray();
        var highResult = Sessions.RecordCoursePlacement(core, highProgress, rightAnswers, Date);

        Assert.False(highResult.NeedsFoundationPrimer);
        Assert.Equal(100, highResult.Score);
        Assert.True(highProgress.Topics["CSJ00"].Mastered);
        Assert.True(Planner.Unlocked(firstInterviewTopic, highProgress));
        Assert.Equal(TopicStudyMode.Review, StudySessionEngine.EffectiveMode(highProgress.Topics.GetValueOrDefault("CSJ01")));
    }

    [Fact]
    public void DualModeToggleAndTicketingChecklistPersistThroughSerialization()
    {
        var topic = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });

        StudySessionEngine.SetTopicMode(progress, topic, TopicStudyMode.Review);
        Assert.Equal(TopicStudyMode.Review, StudySessionEngine.EffectiveMode(progress.Topics[topic.Id]));

        var count = topic.Source.JobReady!.ProjectChecklist.Length;
        StudySessionEngine.ToggleProjectChecklistItem(progress, topic.Id, 0, count);
        StudySessionEngine.ToggleProjectChecklistItem(progress, topic.Id, 1, count);
        StudySessionEngine.ToggleProjectChecklistItem(progress, topic.Id, 1, count);

        var roundTripped = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(progress))!;
        Assert.Equal(TopicStudyMode.Review, StudySessionEngine.EffectiveMode(roundTripped.Topics[topic.Id]));
        Assert.Contains(0, roundTripped.Topics[topic.Id].CheckedProjectItems);
        Assert.DoesNotContain(1, roundTripped.Topics[topic.Id].CheckedProjectItems);
    }

    [Fact]
    public void OfflineRubricAndWeakSchedulingSchedulePlus3AndPlus7WithoutDeadlockingAndTickCalendar()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var csj02 = Planner.Find("CSJ02")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 5 });

        var rightAnswers = core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray();
        Sessions.RecordCoursePlacement(core, progress, rightAnswers, Date);

        // Even if all rubric weights are checked, checking a Red Flag forces failure (< 80)
        var challenge = csj01.Source.JobReady!.Interview!;
        var allTrue = Enumerable.Repeat(true, challenge.Rubric.Length).ToArray();
        var redFlagsChecked = challenge.Rubric.Select(r => !string.IsNullOrWhiteSpace(r.RedFlagHint)).ToArray();
        var redFlagGrade = StudySessionEngine.GradeOfflineRubric(challenge, allTrue, redFlagsChecked);
        Assert.True(redFlagGrade.Score < 80);
        Assert.NotEmpty(redFlagGrade.TriggeredRedFlags);

        // Step 1 Fail -> schedules +3 days and marks Today complete when daily budget satisfied
        Sessions.JumpToInterviewSimulator(csj01, progress, Date, Now);
        var fail1 = Sessions.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            "struct همیشه روی stack است.", ["فیلد روی stack است"],
            redFlagGrade.Score, "offline-rubric", redFlagGrade.Summary,
            redFlagGrade.MetCriteria, redFlagGrade.MissedCriteria,
            redFlagGrade.TriggeredRedFlags, redFlagGrade.NextHint);

        Assert.False(fail1.Passed);
        Assert.True(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.Equal(1, progress.Topics["CSJ01"].WeakReviewStep);
        Assert.Equal(Date.AddDays(3), progress.Topics["CSJ01"].ReviewOn);
        Assert.True(StudyTracker.DayStatus(progress, Planner, Date, Date, Now).IsCompleted);

        // Non-deadlock guarantee: CSJ02 stays unlocked while CSJ01 awaits +3d weak review
        Assert.True(Planner.Unlocked(csj02, progress));

        // Step 2 Fail on Day+3 -> schedules +7 days
        var day3 = Date.AddDays(3);
        var fail2 = Sessions.SubmitInterviewSimulation(
            csj01, progress, day3, Now.AddDays(3),
            "جواب ناقص", ["ناقص"],
            50, "offline-rubric", "خلاصه ناقص",
            [], ["معیار اول"], ["ادعای غلط"], "مرور کن");

        Assert.False(fail2.Passed);
        Assert.True(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.Equal(2, progress.Topics["CSJ01"].WeakReviewStep);
        Assert.Equal(day3.AddDays(7), progress.Topics["CSJ01"].ReviewOn);

        // Pass on Day+10 -> Mastered = true, WeakReviewPending cleared
        var day10 = day3.AddDays(7);
        var pass = Sessions.SubmitInterviewSimulation(
            csj01, progress, day10, Now.AddDays(10),
            challenge.ModelAnswer, ["توضیح کامل", "راهکار ژنریک"],
            100, "offline-rubric", "عالی بود",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "تکمیل شد");

        Assert.True(pass.Passed);
        Assert.True(progress.Topics["CSJ01"].Mastered);
        Assert.False(progress.Topics["CSJ01"].WeakReviewPending);
    }

    [Fact]
    public async Task ReviewerParsesThinkTaggedOllamaInterviewJsonAndCapsOnRedFlags()
    {
        var lesson = Content.Lessons.First(l => l.Id == "CSJ01");
        var challenge = lesson.JobReady!.Interview!;

        var innerJson = JsonSerializer.Serialize(new
        {
            score = 95,
            summary = "پاسخ کلی خوب است اما یک دام مصاحبه‌ای در توضیحات دیده شد.",
            criterionScores = challenge.Rubric.Select(r => new
            {
                criterion = r.Criterion,
                earnedPoints = r.Weight,
                covered = true,
                note = "پوشش خوب"
            }),
            missingPoints = Array.Empty<string>(),
            detectedRedFlags = new[] { "ادعای اینکه struct در هر حالت روی Stack می‌ماند" },
            followUpFeedback = "پاسخ پیگیری نیازمند دقت بیشتر در محل ذخیره فیلد کلاس است.",
            nextHint = "موضوع فیلدهای struct داخل class را دوباره مرور کن."
        });

        var ollamaBody = JsonSerializer.Serialize(new
        {
            message = new
            {
                role = "assistant",
                content = $"<think>Checking rubric items carefully.</think>\n```json\n{innerJson}\n```"
            }
        });

        var profile = new ResolvedAiProfile(
            AiProviderKind.Ollama,
            new Uri("http://localhost:11434/api/chat"),
            "deepseek-r1:8b",
            AiReasoningLevel.High,
            null,
            false);
        var reviewer = new Reviewer(new HttpClient(new StubResponseHandler(ollamaBody)), profile);

        var parsed = await reviewer.EvaluateInterview(lesson, "Struct توضیح دارد", ["فیلد روی stack است", "ژنریک"], CancellationToken.None);
        Assert.NotNull(parsed);
        Assert.True(parsed.Score <= 74);
        Assert.False(parsed.Passed);
        Assert.Single(parsed.DetectedRedFlags);
    }

    [Fact]
    public async Task BonusScenarioRecordsAttemptWithoutMutatingMasteryAndReviewerGradesSelectedScenario()
    {
        var csj01 = Planner.Find("CSJ01")!;
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });
        var rightAnswers = core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray();
        Sessions.RecordCoursePlacement(core, progress, rightAnswers, Date);
        Sessions.JumpToInterviewSimulator(csj01, progress, Date, Now);

        var bonus = csj01.Source.JobReady!.AllInterviews[1];
        var bonusPass = Sessions.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            bonus.ModelAnswer, ["پاسخ"],
            100, "offline-rubric", "خوب",
            bonus.Rubric.Select(r => r.Criterion).ToArray(), [], [], "ادامه",
            scenarioIndex: 1);

        Assert.True(bonusPass.Passed);
        Assert.Equal(1, bonusPass.ScenarioIndex);
        Assert.Single(progress.Topics["CSJ01"].InterviewAttempts);
        Assert.Equal(1, progress.Topics["CSJ01"].InterviewAttempts[0].ScenarioIndex);
        Assert.False(progress.Topics["CSJ01"].Mastered);
        Assert.False(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.Equal(0, progress.Topics["CSJ01"].WeakReviewStep);
        Assert.Null(progress.Topics["CSJ01"].ReviewOn);
        Assert.Empty(progress.Topics["CSJ01"].Attempts);

        var primary = csj01.Source.JobReady!.Interview!;
        var primaryPass = Sessions.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            primary.ModelAnswer, ["توضیح اول", "توضیح دوم"],
            100, "offline-rubric", "عالی",
            primary.Rubric.Select(r => r.Criterion).ToArray(), [], [], "تسلط تایید شد",
            scenarioIndex: 0);
        Assert.True(primaryPass.Passed);
        Assert.True(progress.Topics["CSJ01"].Mastered);

        var bonusFail = Sessions.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            "پاسخ ناقص سناریوی تکمیلی", ["توضیح کوتاه"],
            40, "offline-rubric", "نیازمند تمرین",
            [], bonus.Rubric.Select(r => r.Criterion).ToArray(), ["دام تستی"], "مرور شود",
            scenarioIndex: 1);
        Assert.False(bonusFail.Passed);
        Assert.Equal(1, bonusFail.ScenarioIndex);
        Assert.True(progress.Topics["CSJ01"].Mastered);
        Assert.False(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.Contains(progress.Topics["CSJ01"].InterviewAttempts, a => a.ScenarioIndex == 1 && !a.Passed);

        var lesson = Content.Lessons.First(l => l.Id == "CSJ01");
        var bonusChallenge = lesson.JobReady!.AllInterviews[1];
        var innerJson = JsonSerializer.Serialize(new
        {
            score = 100,
            summary = "ارزیابی کامل سناریوی تکمیلی با پوشش دقیق همه معیارها.",
            criterionScores = bonusChallenge.Rubric.Select(r => new
            {
                criterion = r.Criterion,
                earnedPoints = r.Weight,
                covered = true,
                note = "پوشش دقیق"
            }),
            missingPoints = Array.Empty<string>(),
            detectedRedFlags = Array.Empty<string>(),
            followUpFeedback = "پاسخ پیگیری کامل است.",
            nextHint = "آماده سناریوی بعدی."
        });
        var ollamaBody = JsonSerializer.Serialize(new
        {
            message = new
            {
                role = "assistant",
                content = innerJson
            }
        });
        var profile = new ResolvedAiProfile(
            AiProviderKind.Ollama,
            new Uri("http://localhost:11434/api/chat"),
            "deepseek-r1:8b",
            AiReasoningLevel.High,
            null,
            false);
        var reviewer = new Reviewer(new HttpClient(new StubResponseHandler(ollamaBody)), profile);

        var parsed = await reviewer.EvaluateInterview(lesson, "پاسخ کامل", ["پیگیری"], CancellationToken.None, scenarioIndex: 1);
        Assert.NotNull(parsed);
        Assert.True(parsed.Passed);
        Assert.Equal(100, parsed.Score);
        Assert.Equal(bonusChallenge.Rubric.Select(r => r.Criterion), parsed.CriterionScores.Select(c => c.Criterion));
    }

    [Fact]
    public void CanStartPlacement_IsDisabledForJobReadyTopics()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj00 = Planner.Find("CSJ00")!;
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        Assert.False(Sessions.CanStartPlacement(csj00, progress, Date));

        var rightAnswers = core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray();
        Sessions.RecordCoursePlacement(core, progress, rightAnswers, Date);

        Assert.False(Sessions.CanStartPlacement(csj01, progress, Date));
    }

    [Fact]
    public void CoursePlacementRetake_CoversAll24ChaptersAndResetsUntouchedPrimerOnLowScore()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 45 });

        var rightAnswers = core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray();
        var high = Sessions.RecordCoursePlacement(core, progress, rightAnswers, Date);

        Assert.False(high.NeedsFoundationPrimer);
        Assert.Equal(24, high.RecommendedReviewTopics.Length);
        Assert.Empty(high.RecommendedNewTopics);
        Assert.True(progress.Topics["CSJ00"].Mastered);
        for (var i = 1; i <= 24; i++)
            Assert.Equal(TopicStudyMode.Review, StudySessionEngine.EffectiveMode(progress.Topics[$"CSJ{i:00}"]));

        // Retake with < 70% while CSJ00 has no logged attempts/sessions -> CSJ00 resets to Lesson and CSJ01..CSJ24 reset to New mode
        var wrongAnswers = core.PlacementQuestions!.Select(q => (q.AnswerIndex + 1) % q.Options.Length).ToArray();
        var low = Sessions.RecordCoursePlacement(core, progress, wrongAnswers, Date);

        Assert.True(low.NeedsFoundationPrimer);
        Assert.Equal(24, low.RecommendedNewTopics.Length);
        Assert.False(progress.Topics["CSJ00"].Mastered);
        Assert.Equal(StudyStage.Lesson, progress.Topics["CSJ00"].Stage);
        for (var i = 1; i <= 24; i++)
            Assert.Equal(TopicStudyMode.New, StudySessionEngine.EffectiveMode(progress.Topics[$"CSJ{i:00}"]));
    }

    [Fact]
    public void SetTopicModeAndPlanner_RouteReviewModeToEightMinuteAssessmentAndResetNewPosition()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });
        Sessions.RecordCoursePlacement(core, progress, core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray(), Date);

        var nextInReview = Planner.Next(csj01, progress, Date);
        Assert.NotNull(nextInReview);
        Assert.Equal(StudyStage.Assessment, nextInReview.Stage);
        Assert.Equal(8, nextInReview.Minutes);

        StudySessionEngine.SetTopicMode(progress, csj01, TopicStudyMode.Review);
        Assert.True(progress.Topics["CSJ01"].LessonPosition > 0);

        StudySessionEngine.SetTopicMode(progress, csj01, TopicStudyMode.New);
        Assert.Equal(0, progress.Topics["CSJ01"].LessonPosition);
        var nextInNew = Planner.Next(csj01, progress, Date);
        Assert.NotNull(nextInNew);
        Assert.Equal(StudyStage.Lesson, nextInNew.Stage);
    }

    [Fact]
    public void GradeOfflineRubricBonusAndReviewScenarioRotationBehaveCorrectly()
    {
        var csj01 = Planner.Find("CSJ01")!;
        var bonus = csj01.Source.JobReady!.AdditionalInterviews![0];
        var falseRubric = new bool[bonus.Rubric.Length];
        var falseFlags = new bool[bonus.Rubric.Length];

        var bonusGrade = StudySessionEngine.GradeOfflineRubric(bonus, falseRubric, falseFlags, isPrimaryScenario: false);
        Assert.Contains("بدون تغییر وضعیت تسلط فصل", bonusGrade.Summary);

        var state = new StudyTopicProgress();
        Assert.Equal(0, StudySessionEngine.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date, "m0", ["f0"], 95, true, "offline-rubric", "ok", ["c0"], [], [], "h", 0));
        Assert.Equal(1, StudySessionEngine.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date.AddDays(1), "m1", ["f1"], 95, true, "offline-rubric", "ok", ["c1"], [], [], "h", 1));
        Assert.Equal(2, StudySessionEngine.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date.AddDays(2), "m2", ["f2"], 95, true, "offline-rubric", "ok", ["c2"], [], [], "h", 2));
        Assert.Equal(0, StudySessionEngine.SelectReviewScenarioIndex(csj01.Source, state));
    }

    [Fact]
    public void JobReadyExtendedReviews_ScheduleOneFourTenTwentyFiveAndSixtyDays()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });
        Sessions.RecordCoursePlacement(core, progress, core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray(), Date);

        var iv = csj01.Source.JobReady!.Interview!;
        var allCriteria = iv.Rubric.Select(r => r.Criterion).ToArray();
        Sessions.JumpToInterviewSimulator(csj01, progress, Date, Now);

        // Pass initial Assessment -> +1d
        Sessions.SubmitInterviewSimulation(csj01, progress, Date, Now, "answer", ["f1", "f2"], 100, "offline-rubric", "ok", allCriteria, [], [], "next", scenarioIndex: 0);
        Assert.Equal(Date.AddDays(1), progress.Topics["CSJ01"].ReviewOn);

        // Pass Review step 1..4 -> +4d, +10d, +25d, +60d
        var expectedDeltas = new[] { 4, 10, 25, 60 };
        var cursor = Date.AddDays(1);
        for (var i = 0; i < expectedDeltas.Length; i++)
        {
            Sessions.SubmitInterviewSimulation(csj01, progress, cursor, Now.AddDays(cursor.DayNumber - Date.DayNumber),
                "review answer", ["f1"], 95, "offline-rubric", "ok", allCriteria, [], [], "next",
                scenarioIndex: 1, countAsOfficialReview: true);
            Assert.Equal(cursor.AddDays(expectedDeltas[i]), progress.Topics["CSJ01"].ReviewOn);
            cursor = cursor.AddDays(expectedDeltas[i]);
        }
    }

    [Fact]
    public void MockInterviewOutcome_SchedulesPlus3DaysOnFailAndLeavesPassClean()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj02 = Planner.Find("CSJ02")!;
        var csj03 = Planner.Find("CSJ03")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        Sessions.RecordMockInterviewOutcome(
            csj02, progress, Date, Now,
            new InterviewSimulationRecord(Date, "weak", ["f1"], 55, false, "offline-rubric", "weak", [], ["MissingInvariant"], ["MutableKey"], "review", 0));

        Assert.True(progress.Topics["CSJ02"].WeakReviewPending);
        Assert.Equal(Date.AddDays(3), progress.Topics["CSJ02"].ReviewOn);
        Assert.Contains("MissingInvariant", progress.Topics["CSJ02"].WeakSkills);
        Assert.Contains("MutableKey", progress.Topics["CSJ02"].WeakSkills);

        Sessions.RecordMockInterviewOutcome(
            csj03, progress, Date, Now,
            new InterviewSimulationRecord(Date, "strong", ["f1"], 95, true, "offline-rubric", "good", ["ConstVsReadonly"], [], [], "ok", 0));

        Assert.False(progress.Topics["CSJ03"].WeakReviewPending);
        Assert.Null(progress.Topics["CSJ03"].ReviewOn);
    }

    [Fact]
    public void StudyTrackerTotalStudyXp_AndLearningService_AwardGuidedMasteryAndInterviewXp()
    {
        var userProgress = new Progress();
        userProgress.Study.Topics["CSJ01"] = new StudyTopicProgress
        {
            Mastered = true,
            GuidedResponses = new Dictionary<string, StudyGuidedResponse>
            {
                ["act-1"] = new("draft", [], true)
            },
            InterviewAttempts =
            [
                new InterviewSimulationRecord(Date, "m0", ["f0"], 92, true, "offline-rubric", "ok", ["c0"], [], [], "h", 0),
                new InterviewSimulationRecord(Date, "m1", ["f1"], 90, true, "offline-rubric", "ok", ["c1"], [], [], "h", 1)
            ]
        };

        var studyXp = StudyTracker.TotalStudyXp(userProgress.Study);
        Assert.Equal(5 + 25 + 20 + 15, studyXp);
        Assert.Equal(studyXp, LearningService.Xp(Content, userProgress));
    }

    [Fact]
    public void RecordBeginnerPlacement_ActivatesPrimerAndSetsAllTopicsToNewWithoutGuessing()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        // First take placement with high score to verify retake as beginner resets untouched primer
        Sessions.RecordCoursePlacement(core, progress, core.PlacementQuestions!.Select(q => q.AnswerIndex).ToArray(), Date);
        Assert.True(progress.Topics["CSJ00"].Mastered);

        var beginner = Sessions.RecordBeginnerPlacement(core, progress, Date);

        Assert.False(StudySessionEngine.NeedsCoursePlacement(core, progress));
        Assert.True(beginner.SkippedAsBeginner);
        Assert.True(beginner.NeedsFoundationPrimer);
        Assert.Equal(12, beginner.TotalCount);
        Assert.Equal(12, beginner.UnknownCount);
        Assert.Equal(0, beginner.Score);
        Assert.Equal(24, beginner.RecommendedNewTopics.Length);
        Assert.Empty(beginner.RecommendedReviewTopics);
        Assert.False(progress.Topics["CSJ00"].Mastered);
        Assert.Equal(StudyStage.Lesson, progress.Topics["CSJ00"].Stage);
        Assert.True(Planner.Unlocked(Planner.Find("CSJ00")!, progress));
        Assert.False(Planner.Unlocked(Planner.Find("CSJ01")!, progress));
        for (var i = 1; i <= 24; i++)
            Assert.Equal(TopicStudyMode.New, StudySessionEngine.EffectiveMode(progress.Topics[$"CSJ{i:00}"]));
    }

    [Fact]
    public void RecordCoursePlacement_WithUnknownAnswers_RoutesUnknownClustersToNewAndKnownToReview()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        // 9 right (indices 0..8 -> 75% >= 70%), 3 explicit "I don't know" (-1 at indices 9, 10, 11 -> CSJ17..CSJ24)
        var answers = core.PlacementQuestions!
            .Select((q, idx) => idx < 9 ? q.AnswerIndex : StudySessionEngine.UnknownPlacementAnswer)
            .ToArray();
        var result = Sessions.RecordCoursePlacement(core, progress, answers, Date);

        Assert.False(result.SkippedAsBeginner);
        Assert.False(result.NeedsFoundationPrimer);
        Assert.Equal(75, result.Score);
        Assert.Equal(9, result.CorrectCount);
        Assert.Equal(3, result.UnknownCount);
        Assert.Equal(TopicStudyMode.Review, StudySessionEngine.EffectiveMode(progress.Topics["CSJ01"]));
        Assert.Equal(TopicStudyMode.New, StudySessionEngine.EffectiveMode(progress.Topics["CSJ17"]));
        Assert.Equal(TopicStudyMode.New, StudySessionEngine.EffectiveMode(progress.Topics["CSJ24"]));
    }

    [Fact]
    public void CoursePlacementResult_DeserializesLegacyJsonWithoutNewFields()
    {
        const string legacyJson = """{"Date":"2026-11-20","Score":83,"CorrectCount":10,"TotalCount":12,"NeedsFoundationPrimer":false,"RecommendedReviewTopics":["CSJ01"],"RecommendedNewTopics":["CSJ22"]}""";
        var deserialized = JsonSerializer.Deserialize<CoursePlacementResult>(legacyJson)!;

        Assert.Equal(83, deserialized.Score);
        Assert.False(deserialized.SkippedAsBeginner);
        Assert.Equal(0, deserialized.UnknownCount);
    }

    [Fact]
    public void MigrateLegacyAcademyToCore_ReplacesOldPathsAndClearsLegacyProgressWhilePreservingBudget()
    {
        var coreTopicIds = Planner.Catalog
            .Where(t => t.Path == Lesson.CSharpCoreSubject)
            .Select(t => t.Id)
            .ToHashSet(StringComparer.Ordinal);

        var progress = new Progress { Lesson = "R023", Position = 2, CodeRoomExercise = "old-ex", InterviewQuestion = "old-q" };
        progress.Entries["code-room/csharp/R017/infer-text-rule"] = new() { Complete = true, Draft = "ok" };
        progress.Positions["R001"] = 1;
        progress.IntroductionsRead.Add("csharp/R001");
        progress.IntroductionSessions["R001"] = 1;
        progress.Study.Settings = new StudySettings
        {
            Paths = ["csharp", "rest-api", "sql-fundamentals", "postgresql"],
            DailyMinutes = 30,
            EmergencyMinutes = 2,
            Goal = "آمادگی مصاحبه بک‌اند .NET"
        };
        progress.Study.Topics["R001"] = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review };
        progress.Study.Days[Date] = new StudyDay { Completed = true, PlannedMinutes = 30 };
        progress.Study.Overrides[Date] = 45;

        var migrated = StudyPlanner.MigrateLegacyAcademyToCore(progress, [Lesson.CSharpCoreSubject], coreTopicIds);

        Assert.True(migrated);
        Assert.Equal([Lesson.CSharpCoreSubject], progress.Study.Settings.Paths);
        Assert.Equal(30, progress.Study.Settings.DailyMinutes);
        Assert.Equal(2, progress.Study.Settings.EmergencyMinutes);
        Assert.Equal("آمادگی مصاحبه بک‌اند .NET", progress.Study.Settings.Goal);
        Assert.Empty(progress.Study.Topics);
        Assert.Empty(progress.Study.Days);
        Assert.Empty(progress.Study.Overrides);
        Assert.Empty(progress.Entries);
        Assert.Empty(progress.Positions);
        Assert.Empty(progress.IntroductionsRead);
        Assert.Empty(progress.IntroductionSessions);
        Assert.Equal("", progress.Lesson);
        Assert.Equal(0, progress.Position);
        Assert.Equal("", progress.CodeRoomExercise);
        Assert.Equal("", progress.InterviewQuestion);
        Assert.Equal(0, LearningService.Xp(Content, progress));

        // Second invocation is idempotent
        Assert.False(StudyPlanner.MigrateLegacyAcademyToCore(progress, [Lesson.CSharpCoreSubject], coreTopicIds));
    }

    [Fact]
    public void MigrateLegacyAcademyToCore_PreservesCoreOrderAndExistingCoreProgress()
    {
        var coreTopicIds = Planner.Catalog
            .Where(t => t.Path == Lesson.CSharpCoreSubject)
            .Select(t => t.Id)
            .ToHashSet(StringComparer.Ordinal);
        var coreDate = Date.AddDays(-1);
        var legacyDate = Date.AddDays(-3);

        var progress = new Progress();
        progress.Study.Settings = new StudySettings
        {
            Paths = ["csharp", "aspnet-core", Lesson.CSharpCoreSubject],
            DailyMinutes = 40
        };
        progress.Study.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            Sessions = [new(StudyStage.Lesson, coreDate, true, 180, 0)]
        };
        progress.Study.Topics["R001"] = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            Sessions = [new(StudyStage.Lesson, legacyDate, true, 120, 0)]
        };
        progress.Study.Days[coreDate] = new StudyDay { Completed = true };
        progress.Study.Days[legacyDate] = new StudyDay { Completed = true };

        var migrated = StudyPlanner.MigrateLegacyAcademyToCore(
            progress,
            [Lesson.CSharpCoreSubject, "aspnet-core"],
            coreTopicIds);

        Assert.True(migrated);
        Assert.Equal(["aspnet-core", Lesson.CSharpCoreSubject], progress.Study.Settings.Paths);
        Assert.True(progress.Study.Topics.ContainsKey("CSJ00"));
        Assert.False(progress.Study.Topics.ContainsKey("R001"));
        Assert.True(progress.Study.Days.ContainsKey(coreDate));
        Assert.False(progress.Study.Days.ContainsKey(legacyDate));
    }

    [Fact]
    public void JobReadyChainChapter_ProjectsLessonPracticeAndInterviewSimulator()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 60 });
        Sessions.RecordBeginnerPlacement(core, progress, Date);
        progress.Topics["CSJ00"] = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review };

        var daily = Planner.BuildDailyPlan(progress, Date);
        var csj01Steps = daily.RemainingSteps.Where(s => s.Task.Topic.Id == "CSJ01").ToArray();

        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.Lesson);
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.Practice);
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.Assessment && s.Reason == "شبیه‌ساز مصاحبه برای ثبت تسلط");
    }

    [Fact]
    public void CoreCurriculumMeetsPedagogicalPsychometricAndAntiLeakGates()
    {
        static int CleanLen(string opt) => Regex.Replace(opt, "`([^`]+)`", "$1").Trim().Length;

        var coreCourse = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var coreLessons = Content.Lessons.Where(l => l.Subject == Lesson.CSharpCoreSubject).ToArray();
        Assert.Equal(25, coreLessons.Length);

        var shomaRegex = new Regex(
            @"(?:^|[\s،.:؛؟!\(\)\[\]«»""'`—–\-])(شما|کنید|دهید|ببرید|بفرستید|ننویسید|بزنید|شوید|ببینید|بگذارید|بفرمایید)(?=$|[\s،.:؛؟!\(\)\[\]«»""'`—–\-])");
        var codeFenceRegex = new Regex(@"```[\s\S]*?```");
        var listOrTableRegex = new Regex(@"(?m)^\s*(?:[-*•]|[0-9۰-۹]+[.)]|\|)");
        var listPrefixRegex = new Regex(@"^\s*(?:[-*•]|[0-9۰-۹]+[.)])\s+");

        foreach (var lesson in coreLessons)
        {
            foreach (var session in lesson.Sessions)
            {
                var h3Count = Regex.Matches(session.Text, @"(?m)^###\s+").Count;
                Assert.True(h3Count >= 2, $"{lesson.Id}/{session.Title}: expected >= 2 h3 headings, got {h3Count}");
                Assert.True(listOrTableRegex.IsMatch(session.Text), $"{lesson.Id}/{session.Title}: missing structured list/table");
                Assert.False(shomaRegex.IsMatch(session.Text), $"{lesson.Id}/{session.Title}: contains shoma/formal plural verb");

                var stripped = codeFenceRegex.Replace(session.Text, "");
                Assert.DoesNotMatch(@"(?i)\bwhy\b", stripped);
                foreach (var rawBlk in stripped.Split("\n\n"))
                {
                    var blk = rawBlk.Trim();
                    if (string.IsNullOrEmpty(blk) || blk.StartsWith('#') || blk.StartsWith('|') || listPrefixRegex.IsMatch(blk))
                        continue;
                    Assert.True(blk.Length <= 450, $"{lesson.Id}/{session.Title}: prose block too long ({blk.Length} chars)");
                }
            }

            if (lesson.JobReady is not null)
            {
                var interviewBlob = JsonSerializer.Serialize(lesson.JobReady);
                Assert.False(shomaRegex.IsMatch(interviewBlob), $"{lesson.Id}: JobReady contains shoma/formal plural verb");
            }
        }

        // Placement gates
        var pq = coreCourse.PlacementQuestions!;
        Assert.Equal(12, pq.Length);
        var pqSlots = pq.GroupBy(q => q.AnswerIndex).ToDictionary(g => g.Key, g => g.Count());
        for (var slot = 0; slot < 4; slot++)
            Assert.Equal(3, pqSlots.GetValueOrDefault(slot));
        Assert.True(pq.Count(q => !string.IsNullOrWhiteSpace(q.Code)) >= 10);
        var pqLongest = pq.Count(q => CleanLen(q.Options[q.AnswerIndex]) == q.Options.Max(CleanLen));
        Assert.True(pqLongest <= 4, $"Placement longest-is-correct {pqLongest}/12 > 4");
        Assert.DoesNotContain(pq, q => shomaRegex.IsMatch(JsonSerializer.Serialize(q)));

        // Guided activities psychometrics & anti-identity
        var guidedChoices = coreLessons.SelectMany(l => l.Activities).Where(a => a.Kind == "choice").ToArray();
        Assert.NotEmpty(guidedChoices);
        var guidedSlots = new int[4];
        var guidedLongest = 0;
        foreach (var act in guidedChoices)
        {
            var ansIdx = int.Parse(act.Answers[0]);
            guidedSlots[ansIdx]++;
            if (CleanLen(act.Options[ansIdx]) == act.Options.Max(CleanLen))
                guidedLongest++;
        }
        Assert.True((double)guidedSlots.Max() / guidedChoices.Length <= 0.35);
        Assert.True((double)guidedLongest / guidedChoices.Length <= 0.35);

        foreach (var act in coreLessons.SelectMany(l => l.Activities))
        {
            if (act.Kind == "order")
                Assert.NotEqual(Enumerable.Range(0, act.Options.Length).Select(i => i.ToString()).ToArray(), act.Answers);
            if (act.Kind == "match")
            {
                var identityPairs = Enumerable.Range(0, act.Rows.Length).Select(i => $"{i}:{i}").ToArray();
                var identityIndices = Enumerable.Range(0, act.Rows.Length).Select(i => i.ToString()).ToArray();
                Assert.NotEqual(identityPairs, act.Answers);
                Assert.NotEqual(identityIndices, act.Answers);
            }
        }

        // Core StudyAssessments psychometrics & anti-identity
        var coreAssess = coreLessons.SelectMany(l => Content.StudyAssessments[l.Id]).SelectMany(v => v).ToArray();
        var assessChoices = coreAssess.Where(q => q.Kind == "choice").ToArray();
        var assessSlots = new int[4];
        var assessLongest = 0;
        foreach (var q in assessChoices)
        {
            var ansIdx = int.Parse(q.Answer!);
            assessSlots[ansIdx]++;
            var opts = q.Options!;
            if (CleanLen(opts[ansIdx]) == opts.Max(CleanLen))
                assessLongest++;
            Assert.DoesNotMatch(shomaRegex, JsonSerializer.Serialize(q));
        }
        Assert.True((double)assessSlots.Max() / assessChoices.Length <= 0.35);
        Assert.True((double)assessLongest / assessChoices.Length <= 0.35, $"Core MCQ longest {assessLongest}/{assessChoices.Length}");
        foreach (var ord in coreAssess.Where(q => q.Kind == "order"))
            Assert.NotEqual(string.Join(",", Enumerable.Range(0, ord.Options!.Length)), ord.Answer);

        // Forward-reference isolation checks
        string BlobFor(string cid) => JsonSerializer.Serialize(new { Lesson = coreLessons.Single(l => l.Id == cid), Assess = Content.StudyAssessments[cid] });
        var csj05 = BlobFor("CSJ05");
        foreach (var tok in new[] { "private protected", "protected internal", "InternalsVisibleTo" })
            Assert.DoesNotContain(tok, csj05);
        var csj14 = BlobFor("CSJ14");
        foreach (var tok in new[] { "IAsyncDisposable", "IAsyncEnumerable", "await using", "DisposeAsync", "HttpClient" })
            Assert.DoesNotContain(tok, csj14);
        var csj16 = BlobFor("CSJ16");
        foreach (var tok in new[] { "IAsyncEnumerable", "await foreach", "EnumeratorCancellation" })
            Assert.DoesNotContain(tok, csj16);
    }

    [Fact]
    public void CoreTrackHasNoMalformedMarkdownLeaks()
    {
        var codeFenceRegex = new Regex(@"```[\s\S]*?```", RegexOptions.Compiled);
        var richInlineRegex = new Regex(
            @"(`[^`\r\n]+`)|(\*\*(?=\S)(?:[^*\r\n]|\*(?!\*))+?(?<=\S)\*\*)|((?<![A-Za-z0-9_*])\*(?=\S)[^*\r\n]+?(?<=\S)\*(?![A-Za-z0-9_*]))",
            RegexOptions.Compiled);

        var leaks = new List<string>();
        void Check(string path, string? text)
        {
            if (string.IsNullOrEmpty(text) || (!text.Contains("**", StringComparison.Ordinal) && !text.Contains('`')))
                return;
            var stripped = codeFenceRegex.Replace(text, "");
            var lines = stripped.Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
            for (var i = 0; i < lines.Length; i++)
            {
                var remaining = richInlineRegex.Replace(lines[i], "");
                if (remaining.Contains("**", StringComparison.Ordinal) || remaining.Contains('`'))
                    leaks.Add($"{path} L{i + 1}: {lines[i].Trim()}");
            }
        }

        var coreCourse = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        Check("CoreCourse.Summary", coreCourse.Summary);
        for (var pi = 0; pi < (coreCourse.PlacementQuestions?.Length ?? 0); pi++)
        {
            var q = coreCourse.PlacementQuestions![pi];
            Check($"Placement[{pi}].Skill", q.Skill);
            Check($"Placement[{pi}].Prompt", q.Prompt);
            Check($"Placement[{pi}].Feedback", q.Feedback);
            for (var oi = 0; oi < q.Options.Length; oi++)
            {
                Check($"Placement[{pi}].Option[{oi}]", q.Options[oi]);
                Check($"Placement[{pi}].OptionHint[{oi}]", q.OptionHints[oi]);
            }
        }

        foreach (var lesson in Content.Lessons.Where(l => l.Subject == Lesson.CSharpCoreSubject))
        {
            Check($"{lesson.Id}.Title", lesson.Title);
            Check($"{lesson.Id}.Summary", lesson.Summary);
            Check($"{lesson.Id}.Objective", lesson.Objective);
            Check($"{lesson.Id}.Topics", lesson.Topics);
            for (var si = 0; si < lesson.Sessions.Length; si++)
            {
                var s = lesson.Sessions[si];
                Check($"{lesson.Id}.S{si}.Title", s.Title);
                Check($"{lesson.Id}.S{si}.Goal", s.Goal);
                Check($"{lesson.Id}.S{si}.Text", s.Text);
                Check($"{lesson.Id}.S{si}.CommonMistake", s.CommonMistake);
                Check($"{lesson.Id}.S{si}.Practice.Prompt", s.Practice?.Prompt);
                Check($"{lesson.Id}.S{si}.Practice.Criteria", s.Practice?.Criteria);
            }
            foreach (var act in lesson.Activities)
            {
                Check($"{lesson.Id}.Act.{act.Id}.Title", act.Title);
                Check($"{lesson.Id}.Act.{act.Id}.Prompt", act.Prompt);
                Check($"{lesson.Id}.Act.{act.Id}.Hint", act.Hint);
                Check($"{lesson.Id}.Act.{act.Id}.Solution", act.Solution);
                Check($"{lesson.Id}.Act.{act.Id}.Explanation", act.Explanation);
                for (var oi = 0; oi < act.Options.Length; oi++)
                    Check($"{lesson.Id}.Act.{act.Id}.Opt[{oi}]", act.Options[oi]);
                for (var oi = 0; oi < act.OptionHints.Length; oi++)
                    Check($"{lesson.Id}.Act.{act.Id}.HintOpt[{oi}]", act.OptionHints[oi]);
            }
            if (lesson.JobReady is { } jr)
            {
                Check($"{lesson.Id}.JR.ProblemSolved", jr.ProblemSolved);
                Check($"{lesson.Id}.JR.WhenNotToUse", jr.WhenNotToUse);
                Check($"{lesson.Id}.JR.Prereq", jr.EssentialPrerequisitesNote);
                Check($"{lesson.Id}.JR.DeepSummary", jr.ReviewDeepSummary);
                for (var ii = 0; ii < jr.AllInterviews.Count; ii++)
                {
                    var iv = jr.AllInterviews[ii];
                    Check($"{lesson.Id}.IV{ii}.Title", iv.ScenarioTitle);
                    Check($"{lesson.Id}.IV{ii}.Main", iv.MainQuestion);
                    Check($"{lesson.Id}.IV{ii}.Model", iv.ModelAnswer);
                    for (var fi = 0; fi < iv.FollowUps.Length; fi++)
                        Check($"{lesson.Id}.IV{ii}.FU[{fi}]", iv.FollowUps[fi]);
                    for (var ri = 0; ri < iv.Rubric.Length; ri++)
                    {
                        Check($"{lesson.Id}.IV{ii}.R[{ri}].Criterion", iv.Rubric[ri].Criterion);
                        Check($"{lesson.Id}.IV{ii}.R[{ri}].RedFlag", iv.Rubric[ri].RedFlagHint);
                    }
                }
            }
            if (Content.StudyAssessments.TryGetValue(lesson.Id, out var variants))
            {
                for (var vi = 0; vi < variants.Length; vi++)
                {
                    for (var qi = 0; qi < variants[vi].Length; qi++)
                    {
                        var q = variants[vi][qi];
                        Check($"{lesson.Id}:v{vi}:q{qi}.Prompt", q.Prompt);
                        Check($"{lesson.Id}:v{vi}:q{qi}.Feedback", q.Feedback);
                        for (var oi = 0; oi < (q.Options?.Length ?? 0); oi++)
                            Check($"{lesson.Id}:v{vi}:q{qi}.Opt[{oi}]", q.Options![oi]);
                        for (var oi = 0; oi < (q.OptionHints?.Length ?? 0); oi++)
                            Check($"{lesson.Id}:v{vi}:q{qi}.Hint[{oi}]", q.OptionHints![oi]);
                    }
                }
            }
        }

        Assert.Empty(leaks);
    }

    sealed class StubResponseHandler(string responseBody) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken) =>
            Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent(responseBody, Encoding.UTF8, "application/json")
            });
    }
}
