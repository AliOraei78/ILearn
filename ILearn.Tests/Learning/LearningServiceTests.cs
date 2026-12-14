namespace ILearn.Tests;

public class LearningServiceTests
{
    [Fact]
    public void ExperienceCalculatorCombinesStudyMasteryGuidedInterviewAndBonusWithoutDuplicates()
    {
        var calc = new ExperienceCalculator();
        var today = new DateOnly(2026, 11, 20);
        var progress = new Progress();
        progress.Study.Topics["CSJ01"] = new()
        {
            Mastered = true,
            GuidedResponses = { ["memory-choice"] = new("", ["0"], true) },
            InterviewAttempts =
            [
                new(today, "main", ["follow"], 92, true, "offline-rubric", "ok", ["c0"], [], [], "hint", 0),
                new(today, "bonus", ["follow"], 95, true, "offline-rubric", "ok", ["c1"], [], [], "hint", 1)
            ]
        };
        progress.Study.Days[today] = new() { Completed = true, ExtraPractices = [new("free/bonus", "free", "CSJ01", "تمرین آزاد", 15)] };

        var expected = 25 + 5 + 20 + 15 + 15;
        Assert.Equal(expected, calc.Calculate(progress));
        Assert.Equal(expected, ExperienceCalculator.Xp(progress));
    }

    [Fact]
    public void GuidedChoiceBugLineOrderMatchAndFillBlankEvaluateAccurately()
    {
        var choice = new Activity { Kind = "choice", Options = ["الف", "ب"], Answers = ["0"] };
        Assert.True(ActivityEvaluation.Check(choice, new("", ["0"], true)));
        Assert.False(ActivityEvaluation.Check(choice, new("", ["1"], true)));

        var fillBlank = new Activity
        {
            Kind = "fill-blank",
            AnswerFormat = "sql",
            Solution = "SELECT id FROM t WHERE c = 'Abc'",
            AcceptedAnswers = ["select id from t where c='Abc'"]
        };
        Assert.True(ActivityEvaluation.Check(fillBlank, new("select  id  from  t  where  c = 'Abc'", [], true)));
        Assert.False(ActivityEvaluation.Check(fillBlank, new("select id from t where c = 'abc'", [], true)));
    }
}
