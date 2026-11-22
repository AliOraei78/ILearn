using System.Text.Json;
using ILearn.Application.Learning;

namespace ILearn.Tests;

public class StudyFlowTests
{
    static readonly DateOnly Date = new(2026, 11, 20);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 8, 15, 0, TimeSpan.Zero);
    static readonly IReadOnlyList<StudyTopic> Foundations =
        [.. CurriculumFixture.Load().StudyFoundations.Select(foundation => new StudyTopic(
            foundation.Id, foundation.Path, foundation.Title, foundation.Goal, foundation.Why,
            foundation.Prerequisites, foundation.Lesson, foundation.Example, foundation.Output,
            foundation.CommonMistake, foundation.Hints, FoundationQuestions.For(foundation.Id)))];
    static readonly StudyPlanner Planner = new(Foundations);
    static readonly StudySessionEngine Engine = new(Planner);
    static readonly StudyTopic Arithmetic = Foundations.Single(t => t.Id == "cs-arithmetic");
    static readonly StudyTopic Branch = Foundations.Single(t => t.Id == "cs-branch");
    static readonly StudyTopic Loop = Foundations.Single(t => t.Id == "cs-loop");
    static readonly StudyTopic Sql = Foundations.Single(t => t.Id == "sql-filter");

    [Fact]
    public void CatalogHasOrderedPrerequisitesMeasurableSkillsAndIndependentVariants()
    {
        var seen = new HashSet<string>();
        foreach (var topic in Foundations)
        {
            Assert.All(topic.Prerequisites, id => Assert.Contains(id, seen));
            Assert.True(seen.Add(topic.Id));
            Assert.All(new[] { topic.Title, topic.Goal, topic.Why, topic.Lesson, topic.Example, topic.Output, topic.CommonMistake },
                text => Assert.False(string.IsNullOrWhiteSpace(text)));
            Assert.Equal(5, topic.Hints.Length);
            var skills = topic.Questions(0).Select(q => q.Skill).ToArray();
            Assert.Equal(2, skills.Distinct().Count());
            for (var seed = 0; seed < 64; seed++)
            {
                var questions = topic.Questions(seed);
                Assert.Equal(skills, questions.Select(q => q.Skill));
                Assert.All(questions, q => Assert.False(string.IsNullOrWhiteSpace(q.Feedback)));
                Assert.All(questions.Where(q => q.Options is not null),
                    q => Assert.InRange(int.Parse(q.Answer), 0, q.Options!.Length - 1));
            }
            var prompts = new[] { 0, 1, 2, 3, 11 }.SelectMany(seed => topic.Questions(seed).Select(q => q.Prompt)).ToArray();
            Assert.Equal(prompts.Length, prompts.Distinct().Count());
            Assert.False(topic.Questions(0).Select(q => q.Answer).SequenceEqual(topic.Questions(3).Select(q => q.Answer)));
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
        Assert.DoesNotContain(plan, task => task.Topic == Branch || task.Topic == Loop);
        if (minutes >= 15) Assert.Equal([Arithmetic, Sql], plan.Select(task => task.Topic));
    }

    [Fact]
    public void WeeklyBudgetOverridePriorityAndMissedDaysPreserveDraftAndOldProgress()
    {
        var data = new Progress { Lesson = "R008" };
        data.Entries["old"] = new() { Complete = true };
        Planner.Configure(data.Study, new()
        {
            Paths = [Lesson.SqlSubject, Lesson.CSharpSubject], DailyMinutes = 15,
            WeekdayMinutes = new() { [Date.DayOfWeek] = 4 }
        });
        Assert.Equal(Sql, Assert.Single(Planner.Plan(data.Study, Date, Now)).Topic);
        StudyPlanner.Override(data.Study, Date, 8);
        Assert.Equal([Sql, Arithmetic], Planner.Plan(data.Study, Date, Now).Select(task => task.Topic));
        EndLesson(Arithmetic, data.Study);
        var practice = Engine.Start(data.Study, Arithmetic, Date, Now);
        StudySessionEngine.Draft(Arithmetic, practice, ["۱۲", ""]);
        StudySessionEngine.Pause(practice, Now.AddSeconds(35));
        StudyPlanner.Override(data.Study, Date, 0);
        Assert.Empty(Planner.Plan(data.Study, Date, Now.AddMinutes(1)));
        var stored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(data))!;
        var nextDate = Date.AddDays(2);
        Assert.Equal(15, StudyPlanner.Budget(stored.Study, nextDate));
        Assert.Equal(Arithmetic, Planner.Plan(stored.Study, nextDate, Now.AddDays(2))[0].Topic);
        Assert.Equal(["۱۲", ""], Engine.Start(stored.Study, Arithmetic, nextDate, Now.AddDays(2)).Draft);
        Assert.True(stored.Entries["old"].Complete);
        Assert.Equal("R008", stored.Lesson);
        Assert.Empty(JsonSerializer.Deserialize<Progress>("{}")!.Study.Topics);
    }

    [Fact]
    public void PlacementWithTooLittleTimeDoesNotOverrideRestDay()
    {
        var study = New(0);
        Assert.Throws<InvalidOperationException>(() => Engine.Start(study, Arithmetic, Date, Now, placement: true));
        Assert.Empty(study.Topics);
        StudyPlanner.Override(study, Date, 2);
        var state = Engine.Start(study, Arithmetic, Date, Now, placement: true);
        Assert.Equal(StudyStage.Placement, state.Stage);
        Assert.Single(study.Days[Date].Planned);
        SubmitCorrect(Arithmetic, study);
        Assert.True(state.Mastered);
        Assert.True(Planner.Unlocked(Branch, study));
    }

    [Fact]
    public void ResumingRevisedAssessmentKeepsOnlyAnswersToUnchangedQuestions()
    {
        var study = New();
        var original = Engine.Start(study, Arithmetic, Date, Now, placement: true);
        var answers = StudySessionEngine.Questions(Arithmetic, original).Select(q => q.Answer).ToArray();
        StudySessionEngine.Draft(Arithmetic, original, answers);
        original.DraftQuestionVersions = [];
        StudySessionEngine.Pause(original, Now);
        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(study))!;
        var revised = Arithmetic with
        {
            Questions = seed =>
            {
                var questions = Arithmetic.Questions(seed);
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
        EndLesson(Arithmetic, study);
        var state = Engine.Start(study, Arithmetic, Date, Now);
        var practice = StudySessionEngine.Questions(Arithmetic, state);
        for (int i = 0; i < 5; i++) StudySessionEngine.Help(Arithmetic, state);
        StudySessionEngine.Help(Arithmetic, state, model: true);
        SubmitCorrect(Arithmetic, study);
        Assert.Equal(6, state.Sessions.Last().Help);
        Assert.False(state.Mastered);
        Assert.False(Planner.Unlocked(Branch, study));
        Assert.Throws<InvalidOperationException>(() => Engine.Start(study, Branch, Date, Now));
        Engine.Start(study, Arithmetic, Date, Now);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.Help(Arithmetic, state, model: true));
        Assert.Contains("points = points + points", StudySessionEngine.Questions(Arithmetic, state)[1].Prompt);
        Assert.NotEqual(practice[1].Prompt, StudySessionEngine.Questions(Arithmetic, state)[1].Prompt);
        StudySessionEngine.Draft(Arithmetic, state, ["۱۸", " ٢٨ "]);
        var result = Engine.Submit(Arithmetic, study, Date, Now.AddSeconds(10))!;
        Assert.Equal(100, result.Score);
        Assert.True(state.Mastered);
        Assert.Equal(Date.AddDays(1), state.ReviewOn);
        Assert.True(Planner.Unlocked(Branch, study));
        Assert.Contains(Planner.Plan(study, Date, Now.AddSeconds(10)), task => task.Topic == Branch);
    }

    [Fact]
    public void AssessedWeakSkillGetsTargetedRecoveryFreshRetryAndEvidenceBasedAppeal()
    {
        var study = New();
        EndLesson(Arithmetic, study);
        Engine.Start(study, Arithmetic, Date, Now);
        SubmitCorrect(Arithmetic, study);
        var state = Engine.Start(study, Arithmetic, Date, Now);
        var first = StudySessionEngine.Questions(Arithmetic, state);
        StudySessionEngine.Draft(Arithmetic, state, [first[0].Answer, "0"]);
        var fail = Engine.Submit(Arithmetic, study, Date, Now)!;
        Assert.Equal(50, fail.Score);
        Assert.Equal([first[1].Skill], fail.WeakSkills);
        Assert.False(state.Mastered);
        var appeal = StudySessionEngine.Appeal(state, 0, "گام دوم را دوباره بررسی کن");
        Assert.Contains(first[1].Feedback, appeal.AppealResult);
        Assert.Equal(50, appeal.Score);
        Engine.Start(study, Arithmetic, Date, Now);
        Assert.Equal(StudyStage.Recovery, state.Stage);
        Assert.Equal(first[1].Skill, Assert.Single(StudySessionEngine.Questions(Arithmetic, state)).Skill);
        StudySessionEngine.Draft(Arithmetic, state, ["0"]);
        Engine.Submit(Arithmetic, study, Date, Now);
        Assert.Empty(state.Draft);
        SubmitCorrect(Arithmetic, study);
        Assert.False(state.Mastered);
        Engine.Start(study, Arithmetic, Date, Now);
        Assert.NotEqual(first[1].Prompt, StudySessionEngine.Questions(Arithmetic, state)[1].Prompt);
        SubmitCorrect(Arithmetic, study);
        Assert.True(state.Mastered);
    }

    [Fact]
    public void MissedReviewIsRescheduledAndFailureBlocksTransitiveDependencies()
    {
        var study = New();
        var state = Engine.Start(study, Arithmetic, Date, Now, placement: true);
        SubmitCorrect(Arithmetic, study);
        Engine.Start(study, Branch, Date, Now, placement: true);
        SubmitCorrect(Branch, study);
        Assert.True(Planner.Unlocked(Loop, study));
        Assert.DoesNotContain(Planner.Plan(study, Date, Now), task => task.Stage == StudyStage.Review);
        var late = Date.AddDays(4);
        var later = Now.AddDays(4);
        Assert.Equal(StudyStage.Review, Planner.Plan(study, late, later)[0].Stage);
        Engine.Start(study, Arithmetic, late, later);
        SubmitCorrect(Arithmetic, study, late, later);
        Assert.Equal(late.AddDays(6), state.ReviewOn);
        Engine.Start(study, Arithmetic, late.AddDays(6), later.AddDays(6));
        StudySessionEngine.Draft(Arithmetic, state, ["-1", "-1"]);
        Engine.Submit(Arithmetic, study, late.AddDays(6), later.AddDays(6));
        Assert.False(state.Mastered);
        Assert.Null(state.ReviewOn);
        Assert.False(Planner.Unlocked(Loop, study));
    }

    [Theory]
    [InlineData("۹")]
    [InlineData("99")]
    [InlineData("{\"variant\":2}")]
    [InlineData("answer = 2")]
    public void UnexpectedModelOutputKeepsAuthoredPracticePlayable(string output)
    {
        var study = New();
        EndLesson(Arithmetic, study);
        var state = Engine.Start(study, Arithmetic, Date, Now);
        var before = StudySessionEngine.Questions(Arithmetic, state);
        Assert.Throws<ArgumentException>(() => StudySessionEngine.SetPracticeVariation(Arithmetic, state, output));
        Assert.Equal(before.Select(q => q.Prompt), StudySessionEngine.Questions(Arithmetic, state).Select(q => q.Prompt));
        SubmitCorrect(Arithmetic, study);
        Assert.Equal(StudyStage.Assessment, state.Stage);
    }

    [Fact]
    public void ModelVariationRendersTrustedExerciseAndCannotBeAppliedInAssessment()
    {
        var study = New();
        EndLesson(Sql, study);
        var state = Engine.Start(study, Sql, Date, Now);
        var before = StudySessionEngine.Questions(Sql, state);
        StudySessionEngine.SetPracticeVariation(Sql, state, "2");
        Assert.NotEqual(before[1].Prompt, StudySessionEngine.Questions(Sql, state)[1].Prompt);
        SubmitCorrect(Sql, study);
        Engine.Start(study, Sql, Date, Now);
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.SetPracticeVariation(Sql, state, "2"));
        Assert.False(state.Mastered);
    }

    [Fact]
    public void SqlTransferChecksProjectionAndRowsAboveAndAtTheThreshold()
    {
        var study = New();
        var state = Engine.Start(study, Sql, Date, Now, placement: true);
        var questions = StudySessionEngine.Questions(Sql, state);
        Assert.Equal("SELECT order_id FROM orders WHERE total >= 7", questions[0].Options![int.Parse(questions[0].Answer)]);
        Assert.DoesNotContain("orders", questions[1].Prompt);
        StudySessionEngine.Draft(Sql, state, [questions[0].Answer, "۱۶ ، ۱۷"]);
        Assert.True(Engine.Submit(Sql, study, Date, Now)!.Passed);
    }

    [Fact]
    public void FirstIndependentVariantsExerciseNewBranchesAndInclusiveLoopBounds()
    {
        var branch = Branch.Questions(3);
        Assert.Equal("speed > 9", branch[0].Options![int.Parse(branch[0].Answer)]);
        Assert.Equal("1", branch[1].Answer);
        var loop = Loop.Questions(3);
        Assert.Equal("3", loop[0].Answer);
        Assert.Equal("22", loop[1].Answer);
        var sql = Sql.Questions(3);
        Assert.Equal("20,21", sql[1].Answer);
    }

    static StudyProgress New(int minutes = 15)
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = minutes, Paths = [Lesson.CSharpSubject, Lesson.SqlSubject] });
        return study;
    }

    static void EndLesson(StudyTopic topic, StudyProgress study)
    {
        Engine.Start(study, topic, Date, Now);
        Engine.Submit(topic, study, Date, Now);
    }

    static void SubmitCorrect(StudyTopic topic, StudyProgress study, DateOnly? date = null, DateTimeOffset? now = null)
    {
        var state = study.Topics[topic.Id];
        StudySessionEngine.Draft(topic, state, StudySessionEngine.Questions(topic, state).Select(q => q.Answer).ToArray());
        Assert.True(Engine.Submit(topic, study, date ?? Date, now ?? Now)!.Passed);
    }
}
