using System.Text.Json;

namespace ILearn.Tests;

public class StudyFlowTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 15, 0, TimeSpan.Zero);
    static readonly CurriculumSnapshot Content = CurriculumFixture.Load();
    static readonly IReadOnlyList<StudyTopic> Topics = StudyCatalog.FromCurriculum(Content);
    static readonly StudyPlanner Planner = new(Topics);
    static readonly StudySessionEngine Engine = new(Planner);

    static readonly StudyTopic Csj00 = Topics.Single(t => t.Id == "CSJ00");
    static readonly StudyTopic Csj01 = Topics.Single(t => t.Id == "CSJ01");
    static readonly StudyTopic Csj02 = Topics.Single(t => t.Id == "CSJ02");
    static readonly StudyTopic Raj00 = Topics.Single(t => t.Id == "RAJ00");
    static readonly StudyTopic Raj01 = Topics.Single(t => t.Id == "RAJ01");

    [Fact]
    public void CatalogHasOrderedPrerequisitesMeasurableSkillsAndDistinctVariants()
    {
        var byPath = Topics.GroupBy(t => t.Path);
        foreach (var group in byPath)
        {
            foreach (var topic in group)
            {
                var hints = StudyHintProvider.Hints(topic, new() { Stage = StudyStage.Practice });
                Assert.Equal(5, hints.Length);
                var skills = topic.Questions(0).Select(q => q.Skill).ToArray();
                Assert.True(skills.Distinct().Count() >= 2);
                foreach (var seed in new[] { 0, 1, 2, 3, 11 })
                {
                    var questions = topic.Questions(seed);
                    Assert.Equal(skills, questions.Select(q => q.Skill));
                    Assert.All(questions, q => Assert.False(string.IsNullOrWhiteSpace(q.Feedback)));
                }
            }
        }
    }

    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(3)]
    [InlineData(15)]
    [InlineData(180)]
    [InlineData(360)]
    public void PlansFitBudgetAndDelayLessonsWithMissingPrerequisites(int minutes)
    {
        var study = New(minutes);
        var plan = Planner.Plan(study, Date, Now);
        if (minutes == 0) Assert.Empty(plan);
        else if (minutes < 3) Assert.Equal([Csj00], plan.Select(task => task.Topic));
        else Assert.InRange(plan.Sum(task => task.Minutes), 0, minutes);
        Assert.DoesNotContain(plan, task => task.Topic == Csj01 || task.Topic == Csj02 || task.Topic == Raj01);
        if (minutes >= 30) Assert.Equal([Csj00, Raj00], plan.Select(task => task.Topic));
    }

    [Fact]
    public void WeeklyBudgetOverridePriorityAndMissedDaysPreserveDraftAndProgress()
    {
        var data = new Progress();
        Planner.Configure(data.Study, new()
        {
            Paths = [Lesson.RestApiCoreSubject, Lesson.CSharpCoreSubject],
            DailyMinutes = 30,
            WeekdayMinutes = new() { [Date.DayOfWeek] = 4 }
        });
        Assert.Equal(Raj00, Assert.Single(Planner.Plan(data.Study, Date, Now)).Topic);
        StudyScheduleSettings.Override(data.Study, Date, 8);
        Assert.Equal(2, Planner.BuildDailyPlan(data.Study, Date).RemainingSteps.Count);
        StudyScheduleSettings.Override(data.Study, Date, 18);
        Assert.Equal([Raj00, Csj00], Planner.Plan(data.Study, Date, Now).Select(task => task.Topic));

        EndLesson(Csj00, data.Study);
        var practice = Engine.Start(data.Study, Csj00, Date, Now);
        StudySessionEngine.Draft(Csj00, practice, ["0", ""]);
        StudySessionEngine.Pause(practice, Now.AddSeconds(35));
        StudyScheduleSettings.Override(data.Study, Date, 0);
        Assert.Empty(Planner.Plan(data.Study, Date, Now.AddMinutes(1)));

        var stored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(data))!;
        var nextDate = Date.AddDays(2);
        Assert.Equal(30, StudyScheduleSettings.Budget(stored.Study, nextDate));
        Assert.Equal(Csj00, Planner.Plan(stored.Study, nextDate, Now.AddDays(2))[0].Topic);
        Assert.Equal(["0", ""], Engine.Start(stored.Study, Csj00, nextDate, Now.AddDays(2)).Draft);
        Assert.Empty(JsonSerializer.Deserialize<Progress>("{}")!.Study.Topics);
    }

    [Fact]
    public void StartingOnRestDayThrowsBlockedExceptionWithoutMutatingAndOverrideAllowsStart()
    {
        var study = New(0);
        var blocked = Assert.Throws<StudyStartBlockedException>(() => Engine.Start(study, Csj00, Date, Now));
        Assert.Equal(StudyBlockedReason.RestDay, blocked.Reason);
        Assert.Empty(study.Topics);
        StudyScheduleSettings.Override(study, Date, 2);
        var state = Engine.Start(study, Csj00, Date, Now);
        Assert.Equal(StudyStage.Lesson, state.Stage);
        Assert.Single(study.Days[Date].Planned);
    }

    [Fact]
    public void ResumingRevisedAssessmentKeepsOnlyAnswersToUnchangedQuestions()
    {
        var study = New();
        study.Topics[Csj00.Id] = new() { Stage = StudyStage.Assessment };
        var original = Engine.Start(study, Csj00, Date, Now);
        var answers = StudySessionEngine.Questions(Csj00, original).Select(q => q.Answer).ToArray();
        StudySessionEngine.Draft(Csj00, original, answers);
        original.DraftQuestionVersions = [];
        StudySessionEngine.Pause(original, Now);
        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(study))!;
        var revised = Csj00 with
        {
            Questions = seed =>
            {
                var questions = Csj00.Questions(seed);
                return [questions[0] with { Prompt = "نمونهٔ تازه", ContentVersion = 1 }, questions[1]];
            }
        };
        var revisedEngine = new StudySessionEngine(new([revised]));
        var resumed = revisedEngine.Start(restored, revised, Date, Now);

        Assert.Equal(["", answers[1]], resumed.Draft);
        Assert.Equal([1, 0], resumed.DraftQuestionVersions);
        Assert.Throws<ArgumentException>(() => revisedEngine.Submit(revised, restored, Date, Now));
        StudySessionEngine.Draft(revised, resumed, answers);
        var result = revisedEngine.Submit(revised, restored, Date, Now)!;
        Assert.True(result.Passed);
        Assert.All(result.Rubric!, item => Assert.False(string.IsNullOrWhiteSpace(item.Reference)));
    }

    [Fact]
    public void AssistedPracticeDoesNotGrantMasteryAndIndependentPassImmediatelyUnlocksNext()
    {
        var study = New();
        EndLesson(Csj00, study);
        var state = Engine.Start(study, Csj00, Date, Now);
        var practice = StudySessionEngine.Questions(Csj00, state);
        for (int i = 0; i < 5; i++) StudySessionEngine.Help(Csj00, state);
        StudySessionEngine.Help(Csj00, state, model: true);
        SubmitCorrect(Csj00, study);
        Assert.Equal(6, state.Sessions.Last().Help);
        Assert.False(state.Mastered);
        Assert.False(Planner.Unlocked(Csj01, study));
        Assert.Throws<InvalidOperationException>(() => Engine.Start(study, Csj01, Date, Now));

        Engine.Start(study, Csj00, Date, Now);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.Help(Csj00, state, model: true));
        Assert.NotEqual(practice[1].Prompt, StudySessionEngine.Questions(Csj00, state)[1].Prompt);
        StudySessionEngine.Draft(Csj00, state, StudySessionEngine.Questions(Csj00, state).Select(q => q.Answer).ToArray());
        var result = Engine.Submit(Csj00, study, Date, Now.AddSeconds(10))!;
        Assert.Equal(100, result.Score);
        Assert.True(state.Mastered);
        Assert.Equal(Date.AddDays(3), state.ReviewOn);
        Assert.True(Planner.Unlocked(Csj01, study));
        Assert.Contains(Planner.Plan(study, Date, Now.AddSeconds(10)), task => task.Topic == Csj01);
    }

    [Fact]
    public void AssessedWeakSkillGetsTargetedRecoveryFreshRetryAndEvidenceBasedAppeal()
    {
        var study = New();
        EndLesson(Csj00, study);
        Engine.Start(study, Csj00, Date, Now);
        SubmitCorrect(Csj00, study);
        var state = Engine.Start(study, Csj00, Date, Now);
        var first = StudySessionEngine.Questions(Csj00, state);
        StudySessionEngine.Draft(Csj00, state, [first[0].Answer, "999"]);
        var fail = Engine.Submit(Csj00, study, Date, Now)!;
        Assert.Equal(50, fail.Score);
        Assert.Equal([first[1].Skill], fail.WeakSkills);
        Assert.False(state.Mastered);

        var appeal = AssessmentGrader.Appeal(state, 0, "گام دوم را دوباره بررسی کن");
        Assert.Contains(first[1].Feedback, appeal.AppealResult);
        Assert.Equal(50, appeal.Score);

        Engine.Start(study, Csj00, Date, Now);
        Assert.Equal(StudyStage.Recovery, state.Stage);
        Assert.Equal(first[1].Skill, Assert.Single(StudySessionEngine.Questions(Csj00, state)).Skill);
        StudySessionEngine.Draft(Csj00, state, ["9"]);
        Engine.Submit(Csj00, study, Date, Now);
        Assert.Empty(state.Draft);
        SubmitCorrect(Csj00, study);
        Assert.False(state.Mastered);

        Engine.Start(study, Csj00, Date, Now);
        Assert.NotEqual(first[1].Prompt, StudySessionEngine.Questions(Csj00, state)[1].Prompt);
        SubmitCorrect(Csj00, study);
        Assert.True(state.Mastered);
    }

    [Fact]
    public void MissedReviewIsRescheduledAndFailureTracksWeakReviewWithoutDeadlocking()
    {
        var study = New();
        Assert.False(Planner.Unlocked(Csj02, study));
        study.Topics[Csj00.Id] = new() { Stage = StudyStage.Assessment };
        var state = Engine.Start(study, Csj00, Date, Now);
        SubmitCorrect(Csj00, study);
        study.Topics[Csj01.Id] = new() { Stage = StudyStage.Assessment };
        Engine.Start(study, Csj01, Date, Now);
        SubmitCorrect(Csj01, study);
        Assert.True(Planner.Unlocked(Csj02, study));
        Assert.DoesNotContain(Planner.Plan(study, Date, Now), task => task.Stage == StudyStage.Review);

        var late = Date.AddDays(4);
        var later = Now.AddDays(4);
        Assert.Equal(StudyStage.Review, Planner.Plan(study, late, later)[0].Stage);
        Engine.Start(study, Csj00, late, later);
        SubmitCorrect(Csj00, study, late, later);
        Assert.Equal(late.AddDays(10), state.ReviewOn);

        Engine.Start(study, Csj00, late.AddDays(10), later.AddDays(10));
        StudySessionEngine.Draft(Csj00, state, ["wrong", "-99"]);
        Engine.Submit(Csj00, study, late.AddDays(10), later.AddDays(10));
        Assert.False(state.Mastered);
        Assert.True(state.EverMastered);
        Assert.True(state.WeakReviewPending);
        Assert.Equal(StudyStage.Recovery, state.Stage);
        Assert.Null(state.ReviewOn);
        Assert.True(Planner.Unlocked(Csj02, study));
    }

    [Fact]
    public void OpenSessionCanAlwaysResumeAfterShortOrPartialPauseWithinBudget()
    {
        // Case 1: 2-minute assessment paused after 10 seconds on a 2-minute budget can still resume.
        var assessStudy = New(2);
        assessStudy.Topics[Csj00.Id] = new() { Stage = StudyStage.Assessment };
        var assessState = Engine.Start(assessStudy, Csj00, Date, Now);
        StudySessionEngine.Pause(assessState, Now.AddSeconds(10));
        Assert.Equal(10, assessState.Sessions.Single().Seconds);
        Assert.Equal(2, Planner.DiagnoseEmptyPlan(assessStudy, Date, Now.AddSeconds(10)).RemainingMinutes);
        Assert.Single(Planner.Plan(assessStudy, Date, Now.AddSeconds(10)));
        var resumedAssess = Engine.Start(assessStudy, Csj00, Date, Now.AddSeconds(15));
        Assert.Equal(StudyStage.Assessment, resumedAssess.Stage);

        // Case 2: Lesson part paused partway through on an exact-fit budget still fits and resumes.
        var partMinutes = Planner.Task(Csj00, StudyStage.Lesson, 0).Minutes;
        var lessonStudy = new StudyProgress();
        Planner.Configure(lessonStudy, new() { DailyMinutes = partMinutes, Paths = [Csj00.Path] });
        var lessonState = Engine.Start(lessonStudy, Csj00, Date, Now);
        StudySessionEngine.Pause(lessonState, Now.AddSeconds(90));
        var plan = Planner.Plan(lessonStudy, Date, Now.AddSeconds(95));
        Assert.Single(plan);
        Assert.Equal(Csj00, plan[0].Topic);
        var resumedLesson = Engine.Start(lessonStudy, Csj00, Date, Now.AddSeconds(95));
        Assert.Equal(StudyStage.Lesson, resumedLesson.Stage);

        // Case 3: Pausing even after 60 real minutes on an exact-fit budget never locks out resuming or submitting.
        StudySessionEngine.Pause(resumedLesson, Now.AddMinutes(60));
        Assert.Single(Planner.Plan(lessonStudy, Date, Now.AddMinutes(61)));
        var resumedAfterHour = Engine.Start(lessonStudy, Csj00, Date, Now.AddMinutes(61));
        Assert.Equal(StudyStage.Lesson, resumedAfterHour.Stage);
    }

    [Fact]
    public void ProjectDayFillsBudgetPriorityFirstAcrossChapterStepsAndPaths()
    {
        // Single path with 30-minute budget projects all CSJ00 parts + Practice + Assessment (+ CSJ01 steps).
        var single = new StudyProgress();
        Planner.Configure(single, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });
        var singleSteps = Planner.BuildDailyPlan(single, Date).RemainingSteps;
        Assert.True(singleSteps.Count >= Csj00.Source.Sessions.Length + 2);
        Assert.True(singleSteps[0].ActionableNow);
        Assert.Equal(Csj00, singleSteps[0].Task.Topic);
        Assert.Contains(singleSteps, s => s.Task.Topic == Csj00 && s.Task.Stage == StudyStage.Practice);
        Assert.Contains(singleSteps, s => s.Task.Topic == Csj00 && s.Task.Stage == StudyStage.Assessment);
        Assert.InRange(singleSteps.Sum(s => s.Task.Minutes), 14, 30);

        // Two paths with priority [rest-api-core, csharp-core] chains RAJ00 first, then moves to CSJ00.
        var multi = new StudyProgress();
        Planner.Configure(multi, new() { DailyMinutes = 30, Paths = [Lesson.RestApiCoreSubject, Lesson.CSharpCoreSubject] });
        var multiSteps = Planner.BuildDailyPlan(multi, Date).RemainingSteps;
        var lastRestIndex = multiSteps.ToList().FindLastIndex(s => s.Task.Topic == Raj00);
        var firstCSharpIndex = multiSteps.ToList().FindIndex(s => s.Task.Topic == Csj00);
        Assert.True(lastRestIndex >= 0 && firstCSharpIndex > lastRestIndex);
        Assert.True(multiSteps[firstCSharpIndex].ActionableNow);
    }

    [Fact]
    public void DiagnoseEmptyPlanExplainsBlockedCoursesSmallBudgetAndRestDay()
    {
        // RestApiCore after RAJ00 is blocked on CSJ01 (csharp-core).
        var blocked = new StudyProgress();
        Planner.Configure(blocked, new() { DailyMinutes = 30, Paths = [Lesson.RestApiCoreSubject] });
        blocked.Topics[Raj00.Id] = new() { Mastered = true };
        Assert.Empty(Planner.Plan(blocked, Date, Now));
        var blockedDiag = Planner.DiagnoseEmptyPlan(blocked, Date, Now);
        Assert.Equal(EmptyPlanReason.BlockedByPrerequisites, blockedDiag.Reason);
        Assert.Contains(blockedDiag.BlockedCourses!, info => info.CourseId == Lesson.RestApiCoreSubject && info.RequiredCourseIds.Contains(Lesson.CSharpCoreSubject));

        // Positive budget smaller than first task still guarantees minimum 1 actionable lesson.
        var tinyBudget = New(2);
        var tinyPlan = Planner.Plan(tinyBudget, Date, Now);
        Assert.Single(tinyPlan);
        Assert.Equal(Csj00, tinyPlan[0].Topic);
        var tinyDiag = Planner.DiagnoseEmptyPlan(tinyBudget, Date, Now);
        Assert.Equal(EmptyPlanReason.None, tinyDiag.Reason);
        Assert.Equal(Csj00, tinyDiag.NextTask?.Topic);

        // Rest day reports RestDay.
        var restDay = New(0);
        var restDiag = Planner.DiagnoseEmptyPlan(restDay, Date, Now);
        Assert.Equal(EmptyPlanReason.RestDay, restDiag.Reason);
    }

    [Fact]
    public void ChaptersNearTracksFrontierWhenPlanIsEmptyAndDirectOptionsWorkOutsideDailyPlan()
    {
        var packPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        var pack = CurriculumSnapshot.ReadPack(File.ReadAllBytes(packPath));
        var realTopics = StudyCatalog.FromCurriculum(pack);
        var realPlanner = new StudyPlanner(realTopics);

        var study = new StudyProgress();
        realPlanner.Configure(study, new() { DailyMinutes = 0, Paths = [Lesson.CSharpCoreSubject] });
        foreach (var chapter in realTopics.Where(t => t.Path == Lesson.CSharpCoreSubject).Take(10))
            study.Topics[chapter.Id] = new() { Mastered = true };

        var frontier = realPlanner.ChaptersNear(study, focus: null);
        Assert.DoesNotContain(frontier, t => t.Id == "CSJ00");
        Assert.Contains(frontier, t => t.Id == "CSJ10");

        // Starting an unlocked chapter outside active paths & outside budget works with explicit StudyStartOptions.
        var fixtureStudy = new StudyProgress();
        Planner.Configure(fixtureStudy, new() { DailyMinutes = 0, Paths = [Lesson.CSharpCoreSubject] });
        var restState = Engine.Start(fixtureStudy, Raj00, Date, Now, new StudyStartOptions(
            AllowOutsideBudget: true,
            AllowOutsideActivePaths: true,
            LessonPosition: 1));
        Assert.Equal(StudyStage.Lesson, restState.Stage);
        Assert.Equal(1, restState.LessonPosition);
    }

    static StudyProgress New(int minutes = 30)
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = minutes, Paths = [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject] });
        return study;
    }

    static void EndLesson(StudyTopic topic, StudyProgress study)
    {
        for (var i = 0; i < topic.Source.Sessions.Length; i++)
        {
            Engine.Start(study, topic, Date, Now);
            Engine.Submit(topic, study, Date, Now);
        }
    }

    static void SubmitCorrect(StudyTopic topic, StudyProgress study, DateOnly? date = null, DateTimeOffset? now = null)
    {
        var state = study.Topics[topic.Id];
        StudySessionEngine.Draft(topic, state, StudySessionEngine.Questions(topic, state).Select(q => q.Answer).ToArray());
        Assert.True(Engine.Submit(topic, study, date ?? Date, now ?? Now)!.Passed);
    }
}
