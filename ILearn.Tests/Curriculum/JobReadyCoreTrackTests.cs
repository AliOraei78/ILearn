using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ILearn.Application.AiTutor;
using ILearn.Infrastructure.AiTutor;

namespace ILearn.Tests;

public sealed class JobReadyCoreTrackTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 0, 0, TimeSpan.Zero);
    static readonly CurriculumSnapshot Content = LoadPack();
    static readonly StudyPlanner Planner = new(StudyCatalog.FromCurriculum(Content));
    static readonly StudySessionEngine Sessions = new(Planner);
    static readonly CoursePlacementService Placements = new(Planner);
    static readonly InterviewSimulatorService Interviews = new(Planner);

    static CurriculumSnapshot LoadPack()
    {
        var path = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        return CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
    }

    static IReadOnlyDictionary<string, SelfCheckChoice> AllTestOutChoices(Course course) =>
        Content.Lessons
            .Where(l => l.Subject == course.Id)
            .ToDictionary(
                l => l.Id,
                l => l.JobReady?.IsFoundationPrimer == true ? SelfCheckChoice.Skip : SelfCheckChoice.TestOut,
                StringComparer.Ordinal);

    static IReadOnlyDictionary<string, SelfCheckChoice> AllLearnChoices(Course course) =>
        Content.Lessons
            .Where(l => l.Subject == course.Id)
            .ToDictionary(
                _ => _.Id,
                _ => SelfCheckChoice.Learn,
                StringComparer.Ordinal);

    [Fact]
    public void PackContainsPureCoreTracksAndPreservesInterviewRubrics()
    {
        var coreCourses = Content.Courses.ToArray();

        Assert.Equal(3, coreCourses.Length);
        Assert.Equal([Lesson.DevFoundationsSubject, Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject], [.. coreCourses.Select(c => c.Id)]);

        var expectedSplits = new Dictionary<string, string[]>(StringComparer.Ordinal)
        {
            [Lesson.DevFoundationsSubject] = [],
            [Lesson.CSharpCoreSubject] = ["CSJ06", "CSJ07", "CSJ11", "CSJ13", "CSJ15", "CSJ21", "CSJ22", "CSJ23", "CSJ24"],
            [Lesson.RestApiCoreSubject] = ["RAJ00", "RAJ02", "RAJ06", "RAJ07", "RAJ11", "RAJ14", "RAJ16", "RAJ21"],
        };

        foreach (var coreCourse in coreCourses)
        {
            var isDev = coreCourse.Id == Lesson.DevFoundationsSubject;
            var isCs = coreCourse.Id == Lesson.CSharpCoreSubject;
            var prefix = isDev ? "DEV" : isCs ? "CSJ" : "RAJ";
            var coreLessons = Content.Lessons.Where(l => l.Subject == coreCourse.Id).ToArray();
            var expectedCount = isDev ? 1 : isCs ? 27 : 25;
            Assert.Equal(expectedCount, coreLessons.Length);
            Assert.Equal($"{prefix}00", coreLessons[0].Id);
            Assert.True(coreLessons[0].JobReady?.IsFoundationPrimer);
            Assert.Single(coreLessons[0].JobReady!.AllInterviews);
            Assert.Equal(isDev ? "DEV00" : isCs ? "CSJ26" : "RAJ24", coreLessons[^1].Id);
            Assert.Equal(
                [.. Enumerable.Range(0, expectedCount).Select(i => $"{prefix}{i:00}")],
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
                    Assert.Equal(2, iv.FollowUps.Length);
                    Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
                });
            });
            Assert.Equal(isDev ? 1 : isCs ? 71 : 65, coreLessons.Sum(l => l.JobReady!.AllInterviews.Count));
            Assert.Equal(isDev ? 4 : isCs ? 65 : 58, coreLessons.Sum(l => l.Sessions.Length));
            Assert.Equal(4, coreLessons.Single(l => l.Id == $"{prefix}00").Sessions.Length + (isDev || isCs ? 0 : 1));
            foreach (var splitId in expectedSplits[coreCourse.Id])
            {
                var splitLesson = coreLessons.Single(l => l.Id == splitId);
                Assert.Equal(3, splitLesson.Sessions.Length);
            }

            Assert.All(coreLessons, l =>
            {
                Assert.False(string.IsNullOrWhiteSpace(l.Example), $"{l.Id} missing Example");
                Assert.False(string.IsNullOrWhiteSpace(l.ExampleOutput), $"{l.Id} missing ExampleOutput");
            });

            Assert.Empty(coreLessons.SelectMany(l => l.Activities));
            Assert.Equal(isDev ? 2 : isCs ? 79 : 55, coreLessons.Sum(l => l.PracticalLabs.Length));
            Assert.All(coreLessons, l => Assert.True(l.IsModularV4));

            Assert.All(coreLessons.SelectMany(l => l.JobReady!.AllInterviews), iv =>
            {
                Assert.False(string.IsNullOrWhiteSpace(iv.Code));
                Assert.True(iv.Rubric.Length >= 3);
                Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
                Assert.True(iv.Rubric.Count(r => !string.IsNullOrWhiteSpace(r.RedFlagHint)) >= 2);
            });

            foreach (var lesson in coreLessons)
            {
                Assert.NotNull(lesson.JobReady);
                var jr = lesson.JobReady!;
                if (lesson != coreLessons[0] || coreCourse.Id == Lesson.DevFoundationsSubject)
                    Assert.True(jr.RedFlags.Length >= 3, $"{lesson.Id} needs >=3 RedFlags");
                if (lesson == coreLessons[0])
                    continue;
                Assert.False(jr.IsFoundationPrimer);
                Assert.NotEmpty(lesson.PracticalLabs);
                Assert.NotNull(jr.Interview);
                var iv = jr.Interview!;
                Assert.Equal(2, iv.FollowUps.Length);
                Assert.False(string.IsNullOrWhiteSpace(iv.ModelAnswer));
                Assert.Equal(100, iv.Rubric.Sum(r => r.Weight));
            }
        }

        Assert.All(Content.Lessons, l => Assert.True(Content.StudyAssessments is null || !Content.StudyAssessments.TryGetValue(l.Id, out var variants) || variants.Length == 0));
        Assert.Equal(53, Content.Lessons.Count);
    }

    [Fact]
    public void SelfCheckPlacementLearnActivatesFoundationPrimerWhileTestOutSkipsIt()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var primerTopic = Planner.Find("CSJ00")!;
        var firstInterviewTopic = Planner.Find("CSJ01")!;

        // Beginner / Learn selection: activates CSJ00 primer as next unlocked step
        var lowProgress = new StudyProgress();
        Planner.Configure(lowProgress, new() { Paths = [core.Id], DailyMinutes = 45 });
        Assert.True(CoursePlacementService.NeedsCoursePlacement(core, lowProgress));

        var lowResult = Placements.RecordBeginnerPlacement(core, lowProgress, Date);

        Assert.False(CoursePlacementService.NeedsCoursePlacement(core, lowProgress));
        Assert.True(lowResult.NeedsFoundationPrimer);
        Assert.True(Planner.Unlocked(primerTopic, lowProgress));
        Assert.False(Planner.Unlocked(firstInterviewTopic, lowProgress));
        Assert.False(lowProgress.Topics.GetValueOrDefault("CSJ00")?.Mastered == true);

        // Skipping primer + selecting Test-Out: auto-masters CSJ00 and unlocks CSJ01 immediately
        var highProgress = new StudyProgress();
        Planner.Configure(highProgress, new() { Paths = [core.Id], DailyMinutes = 45 });
        var highResult = Placements.RecordSelfCheckPlacement(core, highProgress, AllTestOutChoices(core), Date);

        Assert.False(highResult.NeedsFoundationPrimer);
        Assert.Equal(27, highResult.RecommendedReviewTopics.Length);
        Assert.True(highProgress.Topics["CSJ00"].Skipped);
        Assert.True(Planner.Unlocked(firstInterviewTopic, highProgress));
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(highProgress.Topics.GetValueOrDefault("CSJ01")));
    }

    [Fact]
    public void BeginnerStudiesLessonsLabsAndPrimerInterviewBeforeUnlockingNextChapter()
    {
        var course = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var primer = Planner.Find("CSJ00")!;
        var next = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [course.Id], DailyMinutes = 60 });
        Placements.RecordBeginnerPlacement(course, progress, Date);

        Assert.Throws<InvalidOperationException>(() => Interviews.JumpToInterviewSimulator(primer, progress, Date, Now));

        CompleteChapterLearningSteps(primer, progress, Date, Now);

        Assert.Equal(StudyStage.Assessment, Planner.Next(primer, progress, Date)!.Stage);

        // Failing modular primer interview triggers remediation (Lesson/Lab), not StudyStage.Practice
        Assert.False(Interview(30).Passed);
        Assert.False(Planner.Unlocked(next, progress));
        Assert.Throws<InvalidOperationException>(() => Interviews.SubmitInterviewSimulation(next, progress, Date, Now,
            "پاسخ", ["پاسخ پیگیری"], 100, "offline-rubric", "نتیجه", [], [], [], ""));
        Assert.False(progress.Topics.GetValueOrDefault(next.Id)?.Mastered ?? false);
        Assert.Empty(progress.Topics.GetValueOrDefault(next.Id)?.InterviewAttempts ?? []);
        Assert.False(progress.Topics[primer.Id].WeakReviewPending);
        Assert.True(progress.Topics[primer.Id].RemedialReturnToInterview);
        Assert.Contains(Planner.Next(primer, progress, Date)!.Stage, new[] { StudyStage.Lesson, StudyStage.PracticalLab });

        // Complete remedial step and pass primer interview -> CSJ01 unlocks
        CompleteChapterLearningSteps(primer, progress, Date, Now);
        Assert.True(Interview(100).Passed);
        Assert.True(Planner.Unlocked(next, progress));

        InterviewSimulationRecord Interview(int score)
        {
            Interviews.JumpToInterviewSimulator(primer, progress, Date, Now);
            var missed = score < 80
                ? primer.Source.JobReady!.Interview!.Rubric.Select(r => r.Criterion).ToArray()
                : Array.Empty<string>();
            var met = score >= 80
                ? primer.Source.JobReady!.Interview!.Rubric.Select(r => r.Criterion).ToArray()
                : Array.Empty<string>();
            return Interviews.SubmitInterviewSimulation(primer, progress, Date, Now.AddMinutes(1),
                "پاسخ", ["پاسخ پیگیری اول", "پاسخ پیگیری دوم"], score, "offline-rubric", "نتیجه", met, missed, [], "");
        }
    }

    void CompleteChapterLearningSteps(StudyTopic topic, StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        var guard = 0;
        while (Planner.Next(topic, progress, date) is { Stage: StudyStage.ChapterBriefing or StudyStage.Lesson or StudyStage.PracticalLab } nextTask && guard++ < 20)
        {
            Sessions.Start(progress, topic, date, now, new StudyStartOptions(
                AllowOutsideBudget: true,
                AllowOutsideActivePaths: true,
                LessonPosition: nextTask.LessonPosition,
                LabId: nextTask.LabId));
            Sessions.Submit(topic, progress, date, now.AddMinutes(1));
        }
    }

    [Fact]
    public void DualModeTogglePersistsThroughSerialization()
    {
        var topic = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 30 });

        CoursePlacementService.SetTopicMode(progress, topic, TopicStudyMode.Review);
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(progress.Topics[topic.Id]));

        progress.Topics[topic.Id].BriefingCompleted = true;
        progress.Topics[topic.Id].SkippedLessonResumeIndices.Add(0);

        var roundTripped = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(progress))!;
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(roundTripped.Topics[topic.Id]));
        Assert.True(roundTripped.Topics[topic.Id].BriefingCompleted);
        Assert.Contains(0, roundTripped.Topics[topic.Id].SkippedLessonResumeIndices);
    }

    [Fact]
    public void OfflineRubricAndWeakSchedulingSchedulePlus3AndPlus7WithoutDeadlockingAndTickCalendar()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var csj02 = Planner.Find("CSJ02")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 5 });

        Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);

        // Even if all rubric weights are checked, checking a Red Flag forces failure (< 80)
        var challenge = csj01.Source.JobReady!.Interview!;
        var allTrue = Enumerable.Repeat(true, challenge.Rubric.Length).ToArray();
        var redFlagsChecked = challenge.Rubric.Select(r => !string.IsNullOrWhiteSpace(r.RedFlagHint)).ToArray();
        var redFlagGrade = InterviewSimulatorService.GradeOfflineRubric(challenge, allTrue, redFlagsChecked);
        Assert.True(redFlagGrade.Score < 80);
        Assert.NotEmpty(redFlagGrade.TriggeredRedFlags);

        // Fail 1 on unmastered modular CSJ01 -> triggers targeted remediation and marks Today complete when budget met
        Interviews.JumpToInterviewSimulator(csj01, progress, Date, Now);
        var fail1 = Interviews.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            "struct همیشه روی stack است.", ["فیلد روی stack است"],
            redFlagGrade.Score, "offline-rubric", redFlagGrade.Summary,
            redFlagGrade.MetCriteria, redFlagGrade.MissedCriteria,
            redFlagGrade.TriggeredRedFlags, redFlagGrade.NextHint,
            elapsedSeconds: 300);

        Assert.False(fail1.Passed);
        Assert.True(progress.Topics["CSJ01"].RemedialReturnToInterview);
        Assert.False(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.True(StudyTracker.DayStatus(progress, Planner, Date, Date, Now).IsCompleted);

        // Failing an unmastered chapter (EverMastered == false) must NOT unlock downstream CSJ02
        Assert.False(progress.Topics["CSJ01"].EverMastered);
        Assert.False(Planner.Unlocked(csj02, progress));

        // Master CSJ01 once -> unlocks CSJ02 and schedules Day+1 review
        var pass = Interviews.SubmitInterviewSimulation(
            csj01, progress, Date, Now.AddMinutes(5),
            challenge.ModelAnswer, ["توضیح کامل", "راهکار ژنریک"],
            100, "offline-rubric", "عالی بود",
            challenge.Rubric.Select(r => r.Criterion).ToArray(), [], [], "تکمیل شد",
            elapsedSeconds: 300);

        Assert.True(pass.Passed);
        Assert.True(progress.Topics["CSJ01"].Mastered);
        Assert.True(progress.Topics["CSJ01"].EverMastered);
        Assert.False(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.True(Planner.Unlocked(csj02, progress));

        // Non-deadlock guarantee: review lapse 1 -> relearn +1d (interval 24->12), review lapse 2 -> relearn +2d (interval 12->6), while keeping downstream CSJ02 unlocked
        progress.Topics["CSJ01"].ReviewIntervalDays = 24;
        var day1 = Date.AddDays(1);
        var lapse1 = Interviews.SubmitInterviewSimulation(
            csj01, progress, day1, Now.AddDays(1),
            "لغزش اول در مرور", ["ناقص"],
            40, "offline-rubric", "نقص اول در مرور",
            [], ["معیار اول"], [], "مرور کن",
            countAsOfficialReview: true, elapsedSeconds: 300);
        Assert.False(lapse1.Passed);
        Assert.True(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.Equal(1, progress.Topics["CSJ01"].WeakReviewStep);
        Assert.Equal(12, progress.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(day1.AddDays(1), progress.Topics["CSJ01"].ReviewOn);
        Assert.True(progress.Topics["CSJ01"].EverMastered);
        Assert.True(Planner.Unlocked(csj02, progress));

        var day2 = day1.AddDays(1);
        var lapse2 = Interviews.SubmitInterviewSimulation(
            csj01, progress, day2, Now.AddDays(2),
            "لغزش دوم در مرور", ["ناقص"],
            40, "offline-rubric", "نقص دوم در مرور",
            [], ["معیار اول"], [], "مرور کن",
            countAsOfficialReview: true, elapsedSeconds: 300);
        Assert.False(lapse2.Passed);
        Assert.Equal(2, progress.Topics["CSJ01"].WeakReviewStep);
        Assert.Equal(6, progress.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(day2.AddDays(2), progress.Topics["CSJ01"].ReviewOn);
        Assert.True(Planner.Unlocked(csj02, progress));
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
        Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);
        Interviews.JumpToInterviewSimulator(csj01, progress, Date, Now);

        var bonus = csj01.Source.JobReady!.AllInterviews[1];
        var bonusPass = Interviews.SubmitInterviewSimulation(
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
        var primaryPass = Interviews.SubmitInterviewSimulation(
            csj01, progress, Date, Now,
            primary.ModelAnswer, ["توضیح اول", "توضیح دوم"],
            100, "offline-rubric", "عالی",
            primary.Rubric.Select(r => r.Criterion).ToArray(), [], [], "تسلط تایید شد",
            scenarioIndex: 0);
        Assert.True(primaryPass.Passed);
        Assert.True(progress.Topics["CSJ01"].Mastered);

        var bonusFail = Interviews.SubmitInterviewSimulation(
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
    public void SelfCheckPlacementRetake_CoversAll24ChaptersAndResetsUntouchedPrimerOnLearn()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 45 });

        var high = Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);

        Assert.False(high.NeedsFoundationPrimer);
        Assert.Equal(27, high.RecommendedReviewTopics.Length);
        Assert.Empty(high.RecommendedNewTopics);
        Assert.True(progress.Topics["CSJ00"].Skipped);
        for (var i = 1; i <= 26; i++)
            Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(progress.Topics[$"CSJ{i:00}"]));

        // Retake with Learn across all chapters while CSJ00 has no logged attempts/sessions -> CSJ00 unskips/prunes and CSJ01..CSJ26 reset to New mode
        var low = Placements.RecordSelfCheckPlacement(core, progress, AllLearnChoices(core), Date);

        Assert.True(low.NeedsFoundationPrimer);
        Assert.Equal(27, low.RecommendedNewTopics.Length);
        Assert.False(progress.Topics.GetValueOrDefault("CSJ00")?.Mastered == true);
        Assert.False(progress.Topics.GetValueOrDefault("CSJ00")?.Skipped == true);
        for (var i = 0; i <= 26; i++)
        {
            Assert.False(progress.Topics.ContainsKey($"CSJ{i:00}"));
            Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(progress.Topics.GetValueOrDefault($"CSJ{i:00}")));
        }
    }

    [Fact]
    public void SetTopicModeAndPlanner_RouteReviewModeToEightMinuteAssessmentAndResetNewPosition()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });
        Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);

        var nextInReview = Planner.Next(csj01, progress, Date);
        Assert.NotNull(nextInReview);
        Assert.Equal(StudyStage.Assessment, nextInReview.Stage);
        Assert.Equal(csj01.Source.JobReady!.InterviewEstimatedMinutes, nextInReview.Minutes);

        CoursePlacementService.SetTopicMode(progress, csj01, TopicStudyMode.Review);
        Assert.True(progress.Topics["CSJ01"].LessonPosition > 0);

        CoursePlacementService.SetTopicMode(progress, csj01, TopicStudyMode.New);
        Assert.Equal(0, progress.Topics["CSJ01"].LessonPosition);
        var nextInNew = Planner.Next(csj01, progress, Date);
        Assert.NotNull(nextInNew);
        Assert.Equal(StudyStage.ChapterBriefing, nextInNew.Stage);
        Sessions.SkipBriefing(csj01, progress, Date);
        Assert.Equal(StudyStage.Lesson, Planner.Next(csj01, progress, Date)!.Stage);
    }

    [Fact]
    public void GradeOfflineRubricBonusAndReviewScenarioRotationBehaveCorrectly()
    {
        var csj01 = Planner.Find("CSJ01")!;
        var bonus = csj01.Source.JobReady!.AdditionalInterviews![0];
        var falseRubric = new bool[bonus.Rubric.Length];
        var falseFlags = new bool[bonus.Rubric.Length];

        var bonusGrade = InterviewSimulatorService.GradeOfflineRubric(bonus, falseRubric, falseFlags, isPrimaryScenario: false);
        Assert.Contains("بدون تغییر وضعیت تسلط فصل", bonusGrade.Summary);

        var state = new StudyTopicProgress();
        Assert.Equal(0, InterviewSimulatorService.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date, "m0", ["f0"], 95, true, "offline-rubric", "ok", ["c0"], [], [], "h", 0));
        Assert.Equal(1, InterviewSimulatorService.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date.AddDays(1), "m1", ["f1"], 95, true, "offline-rubric", "ok", ["c1"], [], [], "h", 1));
        Assert.Equal(2, InterviewSimulatorService.SelectReviewScenarioIndex(csj01.Source, state));

        state.InterviewAttempts.Add(new InterviewSimulationRecord(Date.AddDays(2), "m2", ["f2"], 95, true, "offline-rubric", "ok", ["c2"], [], [], "h", 2));
        Assert.Equal(0, InterviewSimulatorService.SelectReviewScenarioIndex(csj01.Source, state));
    }

    [Fact]
    public void JobReadyExtendedReviews_ScheduleThreeTenTwentyFiveAndSixtyDays()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });
        Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);

        var iv = csj01.Source.JobReady!.Interview!;
        var allCriteria = iv.Rubric.Select(r => r.Criterion).ToArray();
        Interviews.JumpToInterviewSimulator(csj01, progress, Date, Now);

        // Pass initial Assessment -> +3d
        Interviews.SubmitInterviewSimulation(csj01, progress, Date, Now, "answer", ["f1", "f2"], 100, "offline-rubric", "ok", allCriteria, [], [], "next", scenarioIndex: 0);
        Assert.Equal(Date.AddDays(3), progress.Topics["CSJ01"].ReviewOn);

        // Pass Review step 1..6 -> +6d, +12d, +24d, +48d, capped at +90d
        var expectedDeltas = new[] { 6, 12, 24, 48, 90, 90 };
        var cursor = Date.AddDays(3);
        for (var i = 0; i < expectedDeltas.Length; i++)
        {
            Interviews.SubmitInterviewSimulation(csj01, progress, cursor, Now.AddDays(cursor.DayNumber - Date.DayNumber),
                "review answer", ["f1"], 95, "offline-rubric", "ok", allCriteria, [], [], "next",
                scenarioIndex: 1, countAsOfficialReview: true);
            Assert.Equal(cursor.AddDays(expectedDeltas[i]), progress.Topics["CSJ01"].ReviewOn);
            cursor = cursor.AddDays(expectedDeltas[i]);
        }
    }

    [Fact]
    public void MockInterviewOutcome_SchedulesAdaptiveRelearnOnFailAndLeavesPassClean()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj02 = Planner.Find("CSJ02")!;
        var csj03 = Planner.Find("CSJ03")!;
        var csj04 = Planner.Find("CSJ04")!;
        var csj05 = Planner.Find("CSJ05")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });
        progress.Topics["CSJ02"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 12 };
        progress.Topics["CSJ03"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewOn = Date.AddDays(10) };

        // Mastered chapter failing BlindMock shrinks interval (12->6), schedules +1d relearn review & records WeakSkills
        Interviews.RecordMockInterviewOutcome(
            csj02, progress, Date,
            new InterviewSimulationRecord(Date, "weak", ["f1"], 55, false, "offline-rubric", "weak", [], ["MissingInvariant"], ["MutableKey"], "review", 0));

        Assert.True(progress.Topics["CSJ02"].WeakReviewPending);
        Assert.True(progress.Topics["CSJ02"].EverMastered);
        Assert.False(progress.Topics["CSJ02"].Mastered);
        Assert.Equal(6, progress.Topics["CSJ02"].ReviewIntervalDays);
        Assert.Equal(Date.AddDays(1), progress.Topics["CSJ02"].ReviewOn);
        Assert.Contains("MissingInvariant", progress.Topics["CSJ02"].WeakSkills);
        Assert.Contains("MutableKey", progress.Topics["CSJ02"].WeakSkills);

        // Never-mastered chapter failing BlindMock must NOT get phantom WeakReviewPending / ReviewOn
        Interviews.RecordMockInterviewOutcome(
            csj04, progress, Date,
            new InterviewSimulationRecord(Date, "weak", ["f1"], 40, false, "offline-rubric", "weak", [], ["Missing"], [], "review", 0));
        Assert.False(progress.Topics["CSJ04"].WeakReviewPending);
        Assert.Null(progress.Topics["CSJ04"].ReviewOn);

        // Mastered chapter passing an unscheduled BlindMock keeps its existing future ReviewOn intact
        Interviews.RecordMockInterviewOutcome(
            csj03, progress, Date,
            new InterviewSimulationRecord(Date, "strong", ["f1"], 95, true, "offline-rubric", "good", ["ConstVsReadonly"], [], [], "ok", 0));

        Assert.False(progress.Topics["CSJ03"].WeakReviewPending);
        Assert.Equal(Date.AddDays(10), progress.Topics["CSJ03"].ReviewOn);

        // Unmastered chapter passing BlindMock leaves ReviewOn == null without phantom review schedule
        Interviews.RecordMockInterviewOutcome(
            csj05, progress, Date,
            new InterviewSimulationRecord(Date, "strong", ["f1"], 95, true, "offline-rubric", "good", ["ConstVsReadonly"], [], [], "ok", 0));
        Assert.Null(progress.Topics["CSJ05"].ReviewOn);

        // BlindMock batch mixing fail (Q0) and pass (Q1) on the SAME mastered chapter must preserve WeakReviewPending (+1d)
        progress.Topics["CSJ01"] = new StudyTopicProgress { Mastered = true, EverMastered = true, Stage = StudyStage.Review, ReviewIntervalDays = 10 };
        var csj01 = Planner.Find("CSJ01")!;
        var scheduledWeak = Interviews.RecordMockInterviewBatch(progress, Date,
        [
            (csj01, new InterviewSimulationRecord(Date, "weak0", ["f1"], 50, false, "offline-rubric", "weak", [], ["C0"], ["RF0"], "review", 0)),
            (csj01, new InterviewSimulationRecord(Date, "pass1", ["f1"], 95, true, "offline-rubric", "good", ["C1"], [], [], "ok", 1))
        ]);
        Assert.Equal(1, scheduledWeak); // CSJ01 inside this batch entered WeakReviewPending despite sibling pass
        Assert.True(progress.Topics["CSJ01"].WeakReviewPending);
        Assert.False(progress.Topics["CSJ01"].Mastered);
        Assert.Equal(5, progress.Topics["CSJ01"].ReviewIntervalDays);
        Assert.Equal(Date.AddDays(1), progress.Topics["CSJ01"].ReviewOn);
    }

    [Fact]
    public void StudyTrackerTotalStudyXp_AndExperienceCalculator_AwardGuidedMasteryAndInterviewXp()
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
        Assert.Equal(studyXp, ExperienceCalculator.Xp(userProgress));
    }

    [Fact]
    public void RecordBeginnerPlacement_ActivatesPrimerAndSetsAllTopicsToNewWithoutGuessing()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        // First take Test-Out/Skip placement to verify retake as beginner resets untouched primer
        Placements.RecordSelfCheckPlacement(core, progress, AllTestOutChoices(core), Date);
        Assert.True(progress.Topics["CSJ00"].Skipped);

        var beginner = Placements.RecordBeginnerPlacement(core, progress, Date);

        Assert.False(CoursePlacementService.NeedsCoursePlacement(core, progress));
        Assert.True(beginner.SkippedAsBeginner);
        Assert.True(beginner.NeedsFoundationPrimer);
        Assert.Equal(0, beginner.TotalCount);
        Assert.Equal(0, beginner.UnknownCount);
        Assert.Equal(0, beginner.Score);
        Assert.Equal(26, beginner.RecommendedNewTopics.Length);
        Assert.Empty(beginner.RecommendedReviewTopics);
        Assert.False(progress.Topics.GetValueOrDefault("CSJ00")?.Mastered == true);
        Assert.False(progress.Topics.GetValueOrDefault("CSJ00")?.Skipped == true);
        Assert.True(Planner.Unlocked(Planner.Find("CSJ00")!, progress));
        Assert.False(Planner.Unlocked(Planner.Find("CSJ01")!, progress));
        for (var i = 1; i <= 26; i++)
        {
            Assert.False(progress.Topics.ContainsKey($"CSJ{i:00}"));
            Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(progress.Topics.GetValueOrDefault($"CSJ{i:00}")));
        }
    }

    [Fact]
    public void RecordSelfCheckPlacement_MixOfLearnTestOutAndSkip_RoutesChaptersToNewAndReview()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 30 });

        var choices = AllTestOutChoices(core).ToDictionary(k => k.Key, k => k.Value, StringComparer.Ordinal);
        choices["CSJ17"] = SelfCheckChoice.Learn;
        choices["CSJ24"] = SelfCheckChoice.Learn;

        var result = Placements.RecordSelfCheckPlacement(core, progress, choices, Date);

        Assert.False(result.SkippedAsBeginner);
        Assert.False(result.NeedsFoundationPrimer);
        Assert.Equal(25, result.RecommendedReviewTopics.Length);
        Assert.Equal(2, result.RecommendedNewTopics.Length);
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(progress.Topics.GetValueOrDefault("CSJ01")));
        Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(progress.Topics.GetValueOrDefault("CSJ17")));
        Assert.Equal(TopicStudyMode.New, CoursePlacementService.EffectiveMode(progress.Topics.GetValueOrDefault("CSJ24")));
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
    public void PruneUnknownContent_ReplacesRetiredPathsAndTopicsWhilePreservingCoreProgressAndBudget()
    {
        var coreTopicIds = Planner.Catalog
            .Select(t => t.Id)
            .ToHashSet(StringComparer.Ordinal);
        var coreDate = Date.AddDays(-1);
        var legacyDate = Date.AddDays(-3);

        var study = new StudyProgress
        {
            Settings = new StudySettings
            {
                Paths = ["csharp", Lesson.CSharpCoreSubject, "aspnet-core"],
                DailyMinutes = 40,
                EmergencyMinutes = 2,
                Goal = "آمادگی مصاحبه بک‌اند .NET"
            }
        };
        study.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            Sessions = [new(StudyStage.Lesson, coreDate, true, 180, 0)]
        };
        study.Topics["R001"] = new StudyTopicProgress
        {
            Mastered = true,
            Stage = StudyStage.Review,
            Sessions = [new(StudyStage.Lesson, legacyDate, true, 120, 0)]
        };
        study.Days[coreDate] = new StudyDay { Completed = true };
        study.Days[legacyDate] = new StudyDay { Completed = true };

        var pruned = StudyScheduleSettings.PruneUnknownContent(
            study,
            [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject],
            coreTopicIds);

        Assert.True(pruned);
        Assert.Equal([Lesson.CSharpCoreSubject], study.Settings.Paths);
        Assert.Equal(40, study.Settings.DailyMinutes);
        Assert.Equal(2, study.Settings.EmergencyMinutes);
        Assert.Equal("آمادگی مصاحبه بک‌اند .NET", study.Settings.Goal);
        Assert.True(study.Topics.ContainsKey("CSJ00"));
        Assert.False(study.Topics.ContainsKey("R001"));
        Assert.True(study.Days.ContainsKey(coreDate));
        Assert.False(study.Days.ContainsKey(legacyDate));

        // Second invocation is idempotent
        Assert.False(StudyScheduleSettings.PruneUnknownContent(
            study,
            [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject],
            coreTopicIds));
    }

    [Fact]
    public void JobReadyChainChapter_ProjectsBriefingLessonLabAndInterviewSimulator()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 60 });
        Placements.RecordBeginnerPlacement(core, progress, Date);
        progress.Topics["CSJ00"] = new StudyTopicProgress { Mastered = true, Stage = StudyStage.Review };

        var daily = Planner.BuildDailyPlan(progress, Date);
        var csj01Steps = daily.RemainingSteps.Where(s => s.Task.Topic.Id == "CSJ01").ToArray();

        // Modular v4 chapters project ChapterBriefing -> Lesson -> PracticalLab -> Assessment
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.ChapterBriefing);
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.Lesson);
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.PracticalLab);
        Assert.Contains(csj01Steps, s => s.Task.Stage == StudyStage.PracticalLab && s.Task.LabId == "CSJ01-LAB-01");
    }

    [Fact]
    public void CoreCurriculumMeetsPedagogicalPsychometricAndAntiLeakGates()
    {
        static int CleanLen(string opt) => Regex.Replace(opt, "`([^`]+)`", "$1").Trim().Length;

        var shomaRegex = new Regex(
            @"(?:^|[\s،.:؛؟!\(\)\[\]«»""'`—–\-])(شما|می‌توانید|می‌کنید|می‌دهید|می‌بینید|می‌زنید|دارید|هستید|باشید|کنید|دهید|ببرید|بفرستید|ننویسید|بنویسید|بزنید|شوید|ببینید|بگذارید|نگذارید|بگیرید|بسازید|بخوانید|بدهید|بگویید|بیایید|بفرمایید)(?=$|[\s،.:؛؟!\(\)\[\]«»""'`—–\-])");
        var bidiControlRegex = new Regex(@"[\u200E\u200F\u202A-\u202E\u2066-\u2069]", RegexOptions.Compiled);
        var codeFenceRegex = new Regex(@"```[\s\S]*?```");
        var listOrTableRegex = new Regex(@"(?m)^\s*(?:[-*•]|[0-9۰-۹]+[.)]|\|)");
        var listPrefixRegex = new Regex(@"^\s*(?:[-*•]|[0-9۰-۹]+[.)])\s+");

        foreach (var coreCourseId in new[] { Lesson.DevFoundationsSubject, Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject })
        {
            var coreCourse = Content.Courses.Single(c => c.Id == coreCourseId);
            var coreLessons = Content.Lessons.Where(l => l.Subject == coreCourseId).ToArray();
            var expectedCount = coreCourseId == Lesson.DevFoundationsSubject ? 1 : coreCourseId == Lesson.CSharpCoreSubject ? 27 : 25;
            Assert.Equal(expectedCount, coreLessons.Length);

            foreach (var lesson in coreLessons)
            {
                Assert.DoesNotContain("`", lesson.Title, StringComparison.Ordinal);
                foreach (var session in lesson.Sessions)
                {
                    var h3Count = Regex.Matches(session.Text, @"(?m)^###\s+").Count;
                    Assert.True(h3Count >= 2, $"{lesson.Id}/{session.Title}: expected >= 2 h3 headings, got {h3Count}");
                    Assert.True(listOrTableRegex.IsMatch(session.Text), $"{lesson.Id}/{session.Title}: missing structured list/table");
                    Assert.False(shomaRegex.IsMatch(session.Text), $"{lesson.Id}/{session.Title}: contains shoma/formal plural verb");

                    var stripped = codeFenceRegex.Replace(session.Text, "");
                    Assert.DoesNotMatch(@"(?i)\bwhy\b", stripped);
                    Assert.DoesNotContain("- - ", stripped, StringComparison.Ordinal);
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
                    foreach (var iv in lesson.JobReady.AllInterviews)
                    {
                        Assert.False((iv.MainQuestion ?? "").TrimEnd().EndsWith('?'), $"{lesson.Id}: interview MainQuestion ends with ASCII '?'");
                        foreach (var fu in iv.FollowUps)
                            Assert.False((fu ?? "").TrimEnd().EndsWith('?'), $"{lesson.Id}: interview FollowUp ends with ASCII '?'");
                    }
                }
            }

            // Modular v4 gates
            Assert.All(coreLessons, l =>
            {
                Assert.True(l.IsModularV4);
                Assert.Empty(l.Activities);
                Assert.True(l.PracticalLabs.Length >= 2);
            });

            var forbiddenCharRegex = new Regex(@"[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF\u4E00-\u9FFF\u0400-\u04FF\u064A\u0643\u0629\u0649\u0660-\u0669]", RegexOptions.Compiled);
            static IEnumerable<string> AllStrings(object? node)
            {
                if (node is null) yield break;
                if (node is string s) { yield return s; yield break; }
                if (node is System.Collections.IEnumerable seq)
                {
                    foreach (var item in seq)
                        foreach (var sub in AllStrings(item))
                            yield return sub;
                    yield break;
                }
                foreach (var prop in node.GetType().GetProperties())
                    if (prop.GetIndexParameters().Length == 0)
                        foreach (var sub in AllStrings(prop.GetValue(node)))
                            yield return sub;
            }
            foreach (var lesson in coreLessons)
            {
                Assert.DoesNotContain("...", lesson.ExampleOutput ?? "");
                foreach (var s in AllStrings(lesson))
                {
                    Assert.DoesNotContain("\\u200", s, StringComparison.OrdinalIgnoreCase);
                    Assert.DoesNotContain("____", s, StringComparison.Ordinal);
                    Assert.DoesNotMatch(forbiddenCharRegex, s);
                    Assert.DoesNotMatch(bidiControlRegex, s);
                }

                var chGuidedChoices = lesson.Activities.Where(a => a.Kind == "choice").ToArray();
                if (chGuidedChoices.Length >= 2)
                {
                    var chGuidedLongest = chGuidedChoices.Count(a => CleanLen(a.Options[int.Parse(a.Answers[0])]) == a.Options.Max(CleanLen));
                    Assert.True(chGuidedLongest <= 1, $"{lesson.Id}: per-chapter guided longest {chGuidedLongest}/{chGuidedChoices.Length} > 1");
                }

                foreach (var act in lesson.Activities)
                {
                    if (!string.IsNullOrEmpty(act.Code))
                        Assert.True(act.Code == act.Code.Trim('\r', '\n'), $"{lesson.Id}.{act.Id}: activity Code has leading/trailing newline");
                    Assert.DoesNotContain("`", act.Placeholder ?? "", StringComparison.Ordinal);
                    Assert.False((act.Prompt ?? "").TrimEnd().EndsWith('?'), $"{lesson.Id}.{act.Id}: activity Prompt ends with ASCII '?'");
                    if (act.Kind == "bug-line")
                    {
                        var lines = (act.Code ?? "").Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
                        var ln = int.Parse(act.Answers[0]);
                        Assert.InRange(ln, 1, lines.Length);
                        Assert.False(string.IsNullOrWhiteSpace(lines[ln - 1]), $"{lesson.Id}.{act.Id}: bug-line points to blank line {ln}");
                        Assert.False(lines[ln - 1].TrimStart().StartsWith("//", StringComparison.Ordinal), $"{lesson.Id}.{act.Id}: bug-line points to pure comment line {ln}");
                    }
                }
                var chAssessChoices = (Content.StudyAssessments?.GetValueOrDefault(lesson.Id) ?? []).SelectMany(v => v).Where(q => q.Kind == "choice").ToArray();
                var chAssessLongest = chAssessChoices.Count(q => CleanLen(q.Options![int.Parse(q.Answer!)]) == q.Options!.Max(CleanLen));
                Assert.True(chAssessLongest <= 2, $"{lesson.Id}: per-chapter assess longest {chAssessLongest}/{chAssessChoices.Length} > 2");
                foreach (var v in Content.StudyAssessments?.GetValueOrDefault(lesson.Id) ?? [])
                {
                    foreach (var s in AllStrings(v))
                    {
                        Assert.DoesNotContain("\\u200", s, StringComparison.OrdinalIgnoreCase);
                        Assert.DoesNotContain("____", s, StringComparison.Ordinal);
                        Assert.DoesNotMatch(forbiddenCharRegex, s);
                        Assert.DoesNotMatch(bidiControlRegex, s);
                    }
                    foreach (var q in v)
                    {
                        if (!string.IsNullOrEmpty(q.Code))
                            Assert.True(q.Code == q.Code.Trim('\r', '\n'), $"{lesson.Id}: assess Code has leading/trailing newline");
                        Assert.DoesNotContain("`", q.Placeholder ?? "", StringComparison.Ordinal);
                        if (q.Kind is "code-blank" or "code-fix" or "bug-line")
                            Assert.DoesNotContain("`", q.Code ?? "", StringComparison.Ordinal);
                        Assert.False((q.Prompt ?? "").TrimEnd().EndsWith('?'), $"{lesson.Id}: assess Prompt ends with ASCII '?'");
                        if (q.Kind == "bug-line")
                        {
                            var lines = (q.Code ?? "").Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
                            var ln = int.Parse(q.Answer!);
                            Assert.InRange(ln, 1, lines.Length);
                            Assert.False(string.IsNullOrWhiteSpace(lines[ln - 1]), $"{lesson.Id}: assess bug-line points to blank line {ln}");
                            Assert.False(lines[ln - 1].TrimStart().StartsWith("//", StringComparison.Ordinal), $"{lesson.Id}: assess bug-line points to pure comment line {ln}");
                        }
                    }
                }
            }

            // Modular v4 PracticalLab gates (zero legacy MCQ Activities)
            Assert.Empty(coreLessons.SelectMany(l => l.Activities));
            var labs = coreLessons.SelectMany(l => l.PracticalLabs).ToArray();
            var expectedMinLabs = coreLessons.Length * 2;
            Assert.True(labs.Length >= expectedMinLabs, $"{coreCourseId}: expected >= {expectedMinLabs} labs, got {labs.Length}");
            foreach (var lab in labs)
            {
                Assert.False(string.IsNullOrWhiteSpace(lab.PredictPrompt), $"{lab.Id}: empty PredictPrompt");
                Assert.False(string.IsNullOrWhiteSpace(lab.ReferenceSolutionSpoiler), $"{lab.Id}: empty ReferenceSolutionSpoiler");
                Assert.False(string.IsNullOrWhiteSpace(lab.ReadmeLogTemplate), $"{lab.Id}: empty ReadmeLogTemplate");
                Assert.True(lab.LinkedLessonResumeIndices.Length <= 2, $"{lab.Id}: linked > 2 lessons");
                if (lab.LabTier == LabTier.MicroLab)
                {
                    var optCount = new[]
                    {
                        lab.InterviewTrapHandsOnTest,
                        lab.AntiPatternAndWhenNotToUse,
                        lab.FailureModeAndEdgeCase,
                        lab.TradeoffAndTestabilityCheck
                    }.Count(s => !string.IsNullOrWhiteSpace(s));
                    Assert.True(optCount <= 2, $"{lab.Id}: MicroLab optional count {optCount} > 2");
                }
            }

            Assert.True(Content.StudyAssessments is null || Content.StudyAssessments.GetValueOrDefault(coreLessons[0].Id) is null or { Length: 0 });
        }

        // Forward-reference isolation checks
        string BlobFor(string cid) => JsonSerializer.Serialize(new { Lesson = Content.Lessons.Single(l => l.Id == cid), Assess = Content.StudyAssessments?.GetValueOrDefault(cid) });
        var csj05 = BlobFor("CSJ05");
        foreach (var tok in new[] { "private protected", "protected internal", "InternalsVisibleTo" })
            Assert.DoesNotContain(tok, csj05);
        var csj14 = BlobFor("CSJ14");
        foreach (var tok in new[] { "IAsyncDisposable", "IAsyncEnumerable", "await using", "DisposeAsync", "HttpClient" })
            Assert.DoesNotContain(tok, csj14);
        var csj16 = BlobFor("CSJ16");
        foreach (var tok in new[] { "IAsyncEnumerable", "await foreach", "EnumeratorCancellation" })
            Assert.DoesNotContain(tok, csj16);
        var raj05 = BlobFor("RAJ05");
        Assert.DoesNotContain("DbUpdateConcurrencyException", raj05);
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

        foreach (var coreCourseId in new[] { Lesson.DevFoundationsSubject, Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject })
        {
            var coreCourse = Content.Courses.Single(c => c.Id == coreCourseId);
            Check($"{coreCourseId}.Summary", coreCourse.Summary);
        }

        foreach (var lesson in Content.Lessons.Where(l => l.Subject is Lesson.DevFoundationsSubject or Lesson.CSharpCoreSubject or Lesson.RestApiCoreSubject))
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
                Check($"{lesson.Id}.JR.CoreQuestion", jr.CoreQuestion);
                Check($"{lesson.Id}.JR.BigPicture", jr.BigPicture);
                Check($"{lesson.Id}.JR.ProblemSolved", jr.ProblemSolved);
                Check($"{lesson.Id}.JR.WhenNotToUse", jr.WhenNotToUse);
                Check($"{lesson.Id}.JR.Prereq", jr.EssentialPrerequisitesNote);
                Check($"{lesson.Id}.JR.DeepSummary", jr.ReviewDeepSummary);
                for (var rfi = 0; rfi < jr.RedFlags.Length; rfi++)
                    Check($"{lesson.Id}.JR.RedFlag[{rfi}]", jr.RedFlags[rfi]);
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
            foreach (var lab in lesson.PracticalLabs)
            {
                Check($"{lesson.Id}/{lab.Id}.Title", lab.Title);
                Check($"{lesson.Id}/{lab.Id}.Setup", lab.RequiredPackagesAndSetup);
                Check($"{lesson.Id}/{lab.Id}.Predict", lab.PredictPrompt);
                Check($"{lesson.Id}/{lab.Id}.HowToRun", lab.HowToRunAndObserve);
                Check($"{lesson.Id}/{lab.Id}.Expected", lab.ExpectedInitialOutput);
                Check($"{lesson.Id}/{lab.Id}.Mission", lab.FixOrNextMissionAndAcceptanceCriteria);
                Check($"{lesson.Id}/{lab.Id}.Trap", lab.InterviewTrapHandsOnTest);
                Check($"{lesson.Id}/{lab.Id}.AntiPattern", lab.AntiPatternAndWhenNotToUse);
                Check($"{lesson.Id}/{lab.Id}.FailureMode", lab.FailureModeAndEdgeCase);
                Check($"{lesson.Id}/{lab.Id}.Tradeoff", lab.TradeoffAndTestabilityCheck);
                Check($"{lesson.Id}/{lab.Id}.ReadmeLog", lab.ReadmeLogTemplate);
            }
            if (Content.StudyAssessments?.TryGetValue(lesson.Id, out var variants) == true)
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

    [Fact]
    public void DevFoundationsPrimerPlacementAndFullFlowWorkCleanly()
    {
        var dev = Content.Courses.Single(c => c.Id == Lesson.DevFoundationsSubject);
        var dev00 = Planner.Find("DEV00")!;
        Assert.Equal(Lesson.DevFoundationsSubject, Lesson.SubjectFor("DEV00"));
        Assert.Equal(4, dev00.Source.Sessions.Length);
        Assert.Equal(2, dev00.Source.PracticalLabs.Length);
        Assert.Equal(4, dev00.Source.JobReady!.Interview!.Rubric.Length);
        Assert.Equal(100, dev00.Source.JobReady.Interview.Rubric.Sum(r => r.Weight));

        // Beginner flow: briefing -> S0 -> S1 -> LAB01 -> S2 -> S3 -> LAB02 -> interview -> mastered
        var beginner = new StudyProgress();
        Planner.Configure(beginner, new() { Paths = [dev.Id], DailyMinutes = 60 });
        var placement = Placements.RecordBeginnerPlacement(dev, beginner, Date);
        Assert.True(placement.NeedsFoundationPrimer);
        Assert.True(Planner.Unlocked(dev00, beginner));
        Assert.Equal(StudyStage.ChapterBriefing, Planner.Next(dev00, beginner, Date)!.Stage);

        CompleteChapterLearningSteps(dev00, beginner, Date, Now);
        Assert.Equal(StudyStage.Assessment, Planner.Next(dev00, beginner, Date)!.Stage);

        Interviews.JumpToInterviewSimulator(dev00, beginner, Date, Now);
        var iv = dev00.Source.JobReady.Interview;
        var pass = Interviews.SubmitInterviewSimulation(
            dev00, beginner, Date, Now.AddMinutes(5),
            iv.ModelAnswer, ["پاسخ اول", "پاسخ دوم"],
            score: 100, "offline-rubric", "قبول",
            [.. iv.Rubric.Select(r => r.Criterion)], [], [], "");
        Assert.True(pass.Passed);
        Assert.True(beginner.Topics["DEV00"].Mastered);

        // Skip flow: 1-click Skip marks DEV00 skipped without blocking
        var experienced = new StudyProgress();
        Planner.Configure(experienced, new() { Paths = [dev.Id], DailyMinutes = 45 });
        var skipResult = Placements.RecordSelfCheckPlacement(dev, experienced, AllTestOutChoices(dev), Date);
        Assert.False(skipResult.NeedsFoundationPrimer);
        Assert.True(experienced.Topics["DEV00"].Skipped);
    }

    [Fact]
    public void RestApiCorePlacementAndDualCoreSchedulingWorkIndependently()
    {
        var restCore = Content.Courses.Single(c => c.Id == Lesson.RestApiCoreSubject);
        var primer = Planner.Find("RAJ00")!;
        var firstInterview = Planner.Find("RAJ01")!;

        // Beginner selection activates RAJ00 primer and locks RAJ01
        var lowProgress = new StudyProgress();
        Planner.Configure(lowProgress, new() { Paths = [restCore.Id], DailyMinutes = 45 });
        Assert.True(CoursePlacementService.NeedsCoursePlacement(restCore, lowProgress));
        var lowResult = Placements.RecordBeginnerPlacement(restCore, lowProgress, Date);

        Assert.False(CoursePlacementService.NeedsCoursePlacement(restCore, lowProgress));
        Assert.True(lowResult.NeedsFoundationPrimer);
        Assert.True(Planner.Unlocked(primer, lowProgress));
        Assert.False(Planner.Unlocked(firstInterview, lowProgress));

        // Skipping RAJ00 + Test-Out unlocks RAJ01 + marks selected chapters Review
        var highProgress = new StudyProgress();
        Planner.Configure(highProgress, new() { Paths = [restCore.Id], DailyMinutes = 45 });
        var highResult = Placements.RecordSelfCheckPlacement(restCore, highProgress, AllTestOutChoices(restCore), Date);

        Assert.False(highResult.NeedsFoundationPrimer);
        Assert.Equal(25, highResult.RecommendedReviewTopics.Length);
        Assert.True(highProgress.Topics["RAJ00"].Skipped);
        Assert.True(Planner.Unlocked(firstInterview, highProgress));
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(highProgress.Topics.GetValueOrDefault("RAJ01")));
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(highProgress.Topics.GetValueOrDefault("RAJ10")));
        Assert.Equal(TopicStudyMode.Review, CoursePlacementService.EffectiveMode(highProgress.Topics.GetValueOrDefault("RAJ24")));

        // Dual-core scheduling activates both CSJ00 and RAJ00 independently
        var dualProgress = new StudyProgress();
        Planner.Configure(dualProgress, new() { Paths = [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject], DailyMinutes = 60 });
        Assert.True(CoursePlacementService.NeedsCoursePlacement(Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject), dualProgress));
        Assert.True(CoursePlacementService.NeedsCoursePlacement(restCore, dualProgress));
        var nextTopics = Planner.Catalog
            .Where(t => (dualProgress.Settings?.Paths?.Contains(t.Path) ?? false) && Planner.Unlocked(t, dualProgress))
            .Select(t => t.Id)
            .ToHashSet(StringComparer.Ordinal);
        Assert.Contains("CSJ00", nextTopics);
        Assert.Contains("RAJ00", nextTopics);
    }

    [Fact]
    public void RestApiCoreAssessmentsAcceptCaseInsensitiveHttpHeadersAndRoutes()
    {
        Assert.All(Content.Lessons, l => Assert.True(Content.StudyAssessments is null || !Content.StudyAssessments.TryGetValue(l.Id, out var variants) || variants.Length == 0));

        Assert.True(AssessmentGrader.Matches(new("تکرارپذیری", "هدر", "Idempotency-Key", "توضیح", null) { Kind = "code-blank", Code = "headers[___]" }, "IDEMPOTENCY-KEY", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(new("هم‌زمانی", "هدر", "If-Match", "توضیح", null) { Kind = "code-blank", Code = "headers[___]" }, "IF-MATCH", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(new("نسخه‌بندی", "هدر", "Sunset", "توضیح", null) { Kind = "code-blank", Code = "headers[___]" }, "SUNSET", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(new("مسیر", "مسیر", "GET /api/orders/90", "توضیح", null) { Kind = "code-blank", Code = "___" }, "Get /api/orders/90", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(new("کوئری", "کوئری", "GET /api/orders?status=Open&priority=high", "توضیح", null) { Kind = "code-blank", Code = "___" }, "get /api/orders?status=Open&priority=high", Lesson.RestApiCoreSubject));
    }

    [Fact]
    public void FirstTimeModularInterviewFailureWithUnlinkedRubricsFallsBackWithoutThreeDayDeadlock()
    {
        var baseCsj01 = Content.Lessons.Single(l => l.Id == "CSJ01");
        var unlinkedChallenge = baseCsj01.JobReady!.Interview! with
        {
            Rubric =
            [
                .. baseCsj01.JobReady.Interview.Rubric.Select(r => r with
                {
                    LinkedLessonResumeIndex = null,
                    LinkedLabId = null
                })
            ]
        };
        var unlinkedLesson = JsonSerializer.Deserialize<Lesson>(JsonSerializer.Serialize(baseCsj01))!;
        unlinkedLesson.JobReady = baseCsj01.JobReady with { Interview = unlinkedChallenge };

        var localCatalog = StudyCatalog.FromCurriculum(Content)
            .Select(t => t.Id == "CSJ01" ? t with { Source = unlinkedLesson } : t)
            .ToArray();
        var localPlanner = new StudyPlanner(localCatalog);
        var localInterviews = new InterviewSimulatorService(localPlanner);
        var topic = localPlanner.Find("CSJ01")!;

        var progress = new StudyProgress();
        localPlanner.Configure(progress, new() { Paths = [Lesson.CSharpCoreSubject], DailyMinutes = 45 });
        progress.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            EverMastered = true,
            Stage = StudyStage.Review,
            ReviewOn = Date.AddDays(30)
        };

        localInterviews.JumpToInterviewSimulator(topic, progress, Date, Now, testOut: true);
        var fail = localInterviews.SubmitInterviewSimulation(
            topic, progress, Date, Now.AddMinutes(3),
            "پاسخ ناقص", ["ناقص", "ناقص"],
            score: 40, "offline-rubric", "نیازمند تمرین",
            [], [unlinkedChallenge.Rubric[0].Criterion], [], "مرور کن",
            elapsedSeconds: 180, isTestOut: false);

        Assert.False(fail.Passed);
        var state = progress.Topics["CSJ01"];
        Assert.False(state.WeakReviewPending);
        Assert.Null(state.ReviewOn);
        Assert.True(state.RemedialReturnToInterview);
        Assert.True(state.RemedialLabIds.Count > 0 || state.RemedialLessonResumeIndices.Count > 0);
    }

    [Fact]
    public void ModularInterviewDraftPersistsAcrossStartReentryAndClearsOnSubmit()
    {
        var core = Content.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject);
        var csj01 = Planner.Find("CSJ01")!;
        var progress = new StudyProgress();
        Planner.Configure(progress, new() { Paths = [core.Id], DailyMinutes = 60 });
        progress.Topics["CSJ00"] = new StudyTopicProgress
        {
            Mastered = true,
            EverMastered = true,
            Stage = StudyStage.Review,
            ReviewOn = Date.AddDays(30)
        };
        CompleteChapterLearningSteps(csj01, progress, Date, Now);

        var state = Sessions.Start(progress, csj01, Date, Now, new StudyStartOptions(AllowOutsideBudget: true));
        Assert.Equal(StudyStage.Assessment, state.Stage);
        state.Draft = ["پاسخ ذخیره شده اصلی", "پاسخ پیگیری اول", "پاسخ پیگیری دوم"];
        StudySessionEngine.Pause(state, Now.AddMinutes(2));

        var resumed = Sessions.Start(progress, csj01, Date, Now.AddMinutes(3), new StudyStartOptions(AllowOutsideBudget: true));
        Assert.Equal(StudyStage.Assessment, resumed.Stage);
        Assert.Equal(["پاسخ ذخیره شده اصلی", "پاسخ پیگیری اول", "پاسخ پیگیری دوم"], resumed.Draft);

        var iv = csj01.Source.JobReady!.Interview!;
        var record = Interviews.SubmitInterviewSimulation(
            csj01, progress, Date, Now.AddMinutes(5),
            iv.ModelAnswer, ["پاسخ کامل ۱", "پاسخ کامل ۲"],
            score: 100, "offline-rubric", "عالی",
            [.. iv.Rubric.Select(r => r.Criterion)], [], [], "تکمیل شد",
            elapsedSeconds: 120);

        Assert.True(record.Passed);
        Assert.Empty(progress.Topics["CSJ01"].Draft);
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
