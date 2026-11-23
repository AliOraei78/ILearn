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
        Assert.InRange(plan.Sum(task => task.Minutes), 0, minutes);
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
