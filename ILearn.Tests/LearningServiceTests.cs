namespace ILearn.Tests;

public class LearningServiceTests
{
    [Fact]
    public void BlankDraftCannotBeSelfCompleted()
    {
        var entry = new Entry { Draft = " " };
        LearningService.Complete(entry);
        Assert.False(entry.Complete);
    }

    [Fact]
    public void SelfCompletionReplacesAnEarlierRejectedReview()
    {
        var entry = new Entry
        {
            Draft = "reviewed locally",
            NeedsReview = true,
            FeedbackError = true,
            Feedback = "پاسخ قبلی نیاز به اصلاح دارد."
        };
        LearningService.Complete(entry);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);
        Assert.False(entry.FeedbackError);
        Assert.Equal("ثبت شخصی", entry.Source);
        Assert.Equal("تکمیل با ارزیابی شخصی ثبت شد.", entry.Feedback);
    }

    [Fact]
    public void ExperienceCalculatorCombinesAcademyCodeRoomAndRetiredXpWithoutDuplicates()
    {
        var content = CurriculumFixture.Load();
        var calc = new ExperienceCalculator(content, content);
        var lesson = content.Lessons.First(l => l.Id == "R001");
        var workshop = lesson.Activities.Single(a => a.Id == "workshop");
        var roomExercise = content.CodeExercises.First(e => e.Subject == "redis");

        var progress = new Progress();
        progress.Entries[lesson.ActivityKey(workshop.Id)] = new Entry { Complete = true };
        progress.Entries[roomExercise.Key] = new Entry { Complete = true };
        progress.Entries["csharp/S08/assessment"] = new Entry { Complete = true };

        var expected = workshop.Xp + roomExercise.Xp + content.RetiredActivityXp["csharp/S08/assessment"];
        Assert.Equal(expected, calc.Calculate(progress));
        Assert.Equal(expected, LearningService.Xp(content, progress));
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
