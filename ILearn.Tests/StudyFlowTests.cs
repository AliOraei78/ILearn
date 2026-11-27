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

    static readonly StudyTopic R001 = Topics.Single(t => t.Id == "R001");
    static readonly StudyTopic R002 = Topics.Single(t => t.Id == "R002");
    static readonly StudyTopic R003 = Topics.Single(t => t.Id == "R003");
    static readonly StudyTopic Sql1 = Topics.Single(t => t.Id == "SQL001");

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
        else if (minutes < 3) Assert.Equal([R001], plan.Select(task => task.Topic));
        else Assert.InRange(plan.Sum(task => task.Minutes), 0, minutes);
        Assert.DoesNotContain(plan, task => task.Topic == R002 || task.Topic == R003);
        if (minutes >= 30) Assert.Equal([R001, Sql1], plan.Select(task => task.Topic));
    }

    [Fact]
    public void WeeklyBudgetOverridePriorityAndMissedDaysPreserveDraftAndOldProgress()
    {
        var data = new Progress { Lesson = "R003" };
        data.Entries["old"] = new() { Complete = true };
        Planner.Configure(data.Study, new()
        {
            Paths = [Lesson.SqlSubject, Lesson.CSharpSubject],
            DailyMinutes = 30,
            WeekdayMinutes = new() { [Date.DayOfWeek] = 4 }
        });
        Assert.Equal(Sql1, Assert.Single(Planner.Plan(data.Study, Date, Now)).Topic);
        StudyPlanner.Override(data.Study, Date, 8);
        Assert.Equal(2, Planner.ProjectDay(data.Study, Date, Now).Count);
        StudyPlanner.Override(data.Study, Date, 18);
        Assert.Equal([Sql1, R001], Planner.Plan(data.Study, Date, Now).Select(task => task.Topic));

        EndLesson(R001, data.Study);
        var practice = Engine.Start(data.Study, R001, Date, Now);
        StudySessionEngine.Draft(R001, practice, ["0", ""]);
        StudySessionEngine.Pause(practice, Now.AddSeconds(35));
        StudyPlanner.Override(data.Study, Date, 0);
        Assert.Empty(Planner.Plan(data.Study, Date, Now.AddMinutes(1)));

        var stored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(data))!;
        var nextDate = Date.AddDays(2);
        Assert.Equal(30, StudyPlanner.Budget(stored.Study, nextDate));
        Assert.Equal(R001, Planner.Plan(stored.Study, nextDate, Now.AddDays(2))[0].Topic);
        Assert.Equal(["0", ""], Engine.Start(stored.Study, R001, nextDate, Now.AddDays(2)).Draft);
        Assert.True(stored.Entries["old"].Complete);
        Assert.Equal("R003", stored.Lesson);
        Assert.Empty(JsonSerializer.Deserialize<Progress>("{}")!.Study.Topics);
    }

    [Fact]
    public void PlacementWithTooLittleTimeDoesNotOverrideRestDay()
    {
        var study = New(0);
        Assert.Throws<InvalidOperationException>(() => Engine.Start(study, R001, Date, Now, placement: true));
        Assert.Empty(study.Topics);
        StudyPlanner.Override(study, Date, 2);
        var state = Engine.Start(study, R001, Date, Now, placement: true);
        Assert.Equal(StudyStage.Placement, state.Stage);
        Assert.Single(study.Days[Date].Planned);
        SubmitCorrect(R001, study);
        Assert.True(state.Mastered);
        Assert.True(Planner.Unlocked(R002, study));
    }

    [Fact]
    public void ResumingRevisedAssessmentKeepsOnlyAnswersToUnchangedQuestions()
    {
        var study = New();
        var original = Engine.Start(study, R001, Date, Now, placement: true);
        var answers = StudySessionEngine.Questions(R001, original).Select(q => q.Answer).ToArray();
        StudySessionEngine.Draft(R001, original, answers);
        original.DraftQuestionVersions = [];
        StudySessionEngine.Pause(original, Now);
        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(study))!;
        var revised = R001 with
        {
            Questions = seed =>
            {
                var questions = R001.Questions(seed);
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
        EndLesson(R001, study);
        var state = Engine.Start(study, R001, Date, Now);
        var practice = StudySessionEngine.Questions(R001, state);
        for (int i = 0; i < 5; i++) StudySessionEngine.Help(R001, state);
        StudySessionEngine.Help(R001, state, model: true);
        SubmitCorrect(R001, study);
        Assert.Equal(6, state.Sessions.Last().Help);
        Assert.False(state.Mastered);
        Assert.False(Planner.Unlocked(R002, study));
        Assert.Throws<InvalidOperationException>(() => Engine.Start(study, R002, Date, Now));

        Engine.Start(study, R001, Date, Now);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.Help(R001, state, model: true));
        Assert.NotEqual(practice[1].Prompt, StudySessionEngine.Questions(R001, state)[1].Prompt);
        StudySessionEngine.Draft(R001, state, StudySessionEngine.Questions(R001, state).Select(q => q.Answer).ToArray());
        var result = Engine.Submit(R001, study, Date, Now.AddSeconds(10))!;
        Assert.Equal(100, result.Score);
        Assert.True(state.Mastered);
        Assert.Equal(Date.AddDays(1), state.ReviewOn);
        Assert.True(Planner.Unlocked(R002, study));
        Assert.Contains(Planner.Plan(study, Date, Now.AddSeconds(10)), task => task.Topic == R002);
    }

    [Fact]
    public void AssessedWeakSkillGetsTargetedRecoveryFreshRetryAndEvidenceBasedAppeal()
    {
        var study = New();
        EndLesson(R001, study);
        Engine.Start(study, R001, Date, Now);
        SubmitCorrect(R001, study);
        var state = Engine.Start(study, R001, Date, Now);
        var first = StudySessionEngine.Questions(R001, state);
        StudySessionEngine.Draft(R001, state, [first[0].Answer, "999"]);
        var fail = Engine.Submit(R001, study, Date, Now)!;
        Assert.Equal(50, fail.Score);
        Assert.Equal([first[1].Skill], fail.WeakSkills);
        Assert.False(state.Mastered);

        var appeal = AssessmentGrader.Appeal(state, 0, "گام دوم را دوباره بررسی کن");
        Assert.Contains(first[1].Feedback, appeal.AppealResult);
        Assert.Equal(50, appeal.Score);

        Engine.Start(study, R001, Date, Now);
        Assert.Equal(StudyStage.Recovery, state.Stage);
        Assert.Equal(first[1].Skill, Assert.Single(StudySessionEngine.Questions(R001, state)).Skill);
        StudySessionEngine.Draft(R001, state, ["0"]);
        Engine.Submit(R001, study, Date, Now);
        Assert.Empty(state.Draft);
        SubmitCorrect(R001, study);
        Assert.False(state.Mastered);

        Engine.Start(study, R001, Date, Now);
        Assert.NotEqual(first[1].Prompt, StudySessionEngine.Questions(R001, state)[1].Prompt);
        SubmitCorrect(R001, study);
        Assert.True(state.Mastered);
    }

    [Fact]
    public void MissedReviewIsRescheduledAndFailureBlocksTransitiveDependencies()
    {
        var study = New();
        var state = Engine.Start(study, R001, Date, Now, placement: true);
        SubmitCorrect(R001, study);
        Engine.Start(study, R002, Date, Now, placement: true);
        SubmitCorrect(R002, study);
        Assert.True(Planner.Unlocked(R003, study));
        Assert.DoesNotContain(Planner.Plan(study, Date, Now), task => task.Stage == StudyStage.Review);

        var late = Date.AddDays(4);
        var later = Now.AddDays(4);
        Assert.Equal(StudyStage.Review, Planner.Plan(study, late, later)[0].Stage);
        Engine.Start(study, R001, late, later);
        SubmitCorrect(R001, study, late, later);
        Assert.Equal(late.AddDays(6), state.ReviewOn);

        Engine.Start(study, R001, late.AddDays(6), later.AddDays(6));
        StudySessionEngine.Draft(R001, state, ["wrong", "-99"]);
        Engine.Submit(R001, study, late.AddDays(6), later.AddDays(6));
        Assert.False(state.Mastered);
        Assert.Null(state.ReviewOn);
        Assert.False(Planner.Unlocked(R003, study));
    }

    [Fact]
    public void OpenSessionCanAlwaysResumeAfterShortOrPartialPauseWithinBudget()
    {
        // Case 1: 2-minute placement paused after 10 seconds on a 2-minute budget can still resume.
        var placementStudy = New(2);
        var placementState = Engine.Start(placementStudy, R001, Date, Now, placement: true);
        StudySessionEngine.Pause(placementState, Now.AddSeconds(10));
        Assert.Equal(1, StudyPlanner.RemainingMinutes(placementStudy, Date, Now.AddSeconds(10)));
        var resumedPlacement = Engine.Start(placementStudy, R001, Date, Now.AddSeconds(15));
        Assert.Equal(StudyStage.Placement, resumedPlacement.Stage);

        // Case 2: Lesson part paused partway through on an exact-fit budget still fits and resumes.
        var partMinutes = Planner.Task(R001, StudyStage.Lesson, 0).Minutes;
        var lessonStudy = new StudyProgress();
        Planner.Configure(lessonStudy, new() { DailyMinutes = partMinutes, Paths = [R001.Path] });
        var lessonState = Engine.Start(lessonStudy, R001, Date, Now);
        StudySessionEngine.Pause(lessonState, Now.AddSeconds(90));
        var plan = Planner.Plan(lessonStudy, Date, Now.AddSeconds(95));
        Assert.Single(plan);
        Assert.Equal(R001, plan[0].Topic);
        var resumedLesson = Engine.Start(lessonStudy, R001, Date, Now.AddSeconds(95));
        Assert.Equal(StudyStage.Lesson, resumedLesson.Stage);

        // Case 3: Pausing even after 60 real minutes on an exact-fit budget never locks out resuming or submitting.
        StudySessionEngine.Pause(resumedLesson, Now.AddMinutes(60));
        Assert.Single(Planner.Plan(lessonStudy, Date, Now.AddMinutes(61)));
        var resumedAfterHour = Engine.Start(lessonStudy, R001, Date, Now.AddMinutes(61));
        Assert.Equal(StudyStage.Lesson, resumedAfterHour.Stage);
    }

    [Fact]
    public void ProjectDayFillsBudgetPriorityFirstAcrossChapterStepsAndPaths()
    {
        // Single path with 30-minute budget projects all R001 parts + Practice + Assessment (+ R002 part 1).
        var single = new StudyProgress();
        Planner.Configure(single, new() { DailyMinutes = 30, Paths = [Lesson.CSharpSubject] });
        var singleSteps = Planner.ProjectDay(single, Date, Now);
        Assert.True(singleSteps.Count >= R001.Source.Sessions.Length + 2);
        Assert.True(singleSteps[0].ActionableNow);
        Assert.Equal(R001, singleSteps[0].Task.Topic);
        Assert.Contains(singleSteps, s => s.Task.Topic == R001 && s.Task.Stage == StudyStage.Practice);
        Assert.Contains(singleSteps, s => s.Task.Topic == R001 && s.Task.Stage == StudyStage.Assessment);
        Assert.InRange(singleSteps.Sum(s => s.Task.Minutes), 15, 30);

        // Two paths with priority [sql-fundamentals, csharp] chains SQL001 first, then moves to R001.
        var multi = new StudyProgress();
        Planner.Configure(multi, new() { DailyMinutes = 30, Paths = [Lesson.SqlSubject, Lesson.CSharpSubject] });
        var multiSteps = Planner.ProjectDay(multi, Date, Now);
        var lastSqlIndex = multiSteps.ToList().FindLastIndex(s => s.Task.Topic == Sql1);
        var firstCSharpIndex = multiSteps.ToList().FindIndex(s => s.Task.Topic == R001);
        Assert.True(lastSqlIndex >= 0 && firstCSharpIndex > lastSqlIndex);
        Assert.True(multiSteps[firstCSharpIndex].ActionableNow);
    }

    [Fact]
    public void DiagnoseEmptyPlanExplainsBlockedCoursesSmallBudgetAndRestDay()
    {
        // PostgreSQL alone is blocked by SQL036 (sql-fundamentals).
        var pgOnly = new StudyProgress();
        Planner.Configure(pgOnly, new() { DailyMinutes = 30, Paths = [Lesson.PostgreSqlSubject] });
        Assert.Empty(Planner.Plan(pgOnly, Date, Now));
        var blockedDiag = Planner.DiagnoseEmptyPlan(pgOnly, Date, Now);
        Assert.Equal(EmptyPlanReason.BlockedByPrerequisites, blockedDiag.Reason);
        Assert.Contains(blockedDiag.BlockedCourses!, info => info.CourseId == Lesson.PostgreSqlSubject && info.RequiredCourseIds.Contains(Lesson.SqlSubject));

        // Positive budget smaller than first task still guarantees minimum 1 actionable lesson.
        var tinyBudget = New(2);
        var tinyPlan = Planner.Plan(tinyBudget, Date, Now);
        Assert.Single(tinyPlan);
        Assert.Equal(R001, tinyPlan[0].Topic);
        var tinyDiag = Planner.DiagnoseEmptyPlan(tinyBudget, Date, Now);
        Assert.Equal(EmptyPlanReason.None, tinyDiag.Reason);
        Assert.Equal(R001, tinyDiag.NextTask?.Topic);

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
        realPlanner.Configure(study, new() { DailyMinutes = 0, Paths = [Lesson.CSharpSubject] });
        foreach (var chapter in realTopics.Where(t => t.Path == Lesson.CSharpSubject).Take(10))
            study.Topics[chapter.Id] = new() { Mastered = true };

        var frontier = realPlanner.ChaptersNear(study, focus: null);
        Assert.DoesNotContain(frontier, t => t.Id == "R001");
        Assert.Contains(frontier, t => t.Id == "R011");

        // Starting an unlocked chapter outside active paths & outside budget works with explicit StudyStartOptions.
        var fixtureStudy = new StudyProgress();
        Planner.Configure(fixtureStudy, new() { DailyMinutes = 0, Paths = [Lesson.CSharpSubject] });
        var sqlState = Engine.Start(fixtureStudy, Sql1, Date, Now, new StudyStartOptions(
            AllowOutsideBudget: true,
            AllowOutsideActivePaths: true,
            LessonPosition: 1));
        Assert.Equal(StudyStage.Lesson, sqlState.Stage);
        Assert.Equal(1, sqlState.LessonPosition);

        // Opening a lesson without taking an assessment still allows switching to Placement.
        StudySessionEngine.Pause(sqlState, Now);
        Assert.True(Engine.CanStartPlacement(Sql1, fixtureStudy, Date));
        var placement = Engine.Start(fixtureStudy, Sql1, Date, Now, new StudyStartOptions(
            Placement: true,
            AllowOutsideBudget: true,
            AllowOutsideActivePaths: true));
        Assert.Equal(StudyStage.Placement, placement.Stage);
    }

    static StudyProgress New(int minutes = 30)
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = minutes, Paths = [Lesson.CSharpSubject, Lesson.SqlSubject] });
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
