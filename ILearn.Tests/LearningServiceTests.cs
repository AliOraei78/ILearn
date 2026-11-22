using ILearn.Application.Learning;
namespace ILearn.Tests;

public class LearningServiceTests
{
    [Theory]
    [InlineData("choice","درست بود. توضیح قدیمی","درست بود. توضیح جاری")]
    [InlineData("choice","هنوز درست نیست. راهنمای قدیمی","هنوز درست نیست. راهنمای جاری")]
    [InlineData("choice","ابتدا پاسخ را انتخاب کن.","ابتدا پاسخ را انتخاب کن.")]
    [InlineData("workshop","درست بود. بازخورد مدل","درست بود. بازخورد مدل")]
    public void SavedFeedbackUsesCurrentTeachingCopyWithoutChangingStoredWork(string kind,string saved,string expected)
    {
        var activity=new Activity{Kind=kind,Explanation="توضیح جاری",Hint="راهنمای جاری"};
        var entry=new Entry{Feedback=saved,Complete=true,Draft="saved draft"};
        Assert.Equal(expected,LearningService.CurrentFeedback(activity,entry));
        Assert.Equal(saved,entry.Feedback);Assert.True(entry.Complete);Assert.Equal("saved draft",entry.Draft);
    }
    [Fact] public void DetectiveRequiresTwoClues() { var e = new Entry(); LearningService.Check(new Activity { Kind = "detective", Answers = ["0"] }, e, ["0"], 1); Assert.False(e.Complete); }
    [Fact] public void OrderMustMatchExactly() { var e = new Entry(); LearningService.Check(new Activity { Kind = "order", Answers = ["0", "1"] }, e, ["1", "0"], 0); Assert.True(e.NeedsReview); Assert.False(e.Complete); }
    [Fact] public void BlankDraftCannotBeSelfCompleted() { var e = new Entry { Draft = " " }; LearningService.Complete(e); Assert.False(e.Complete); }
    [Fact] public void SelfCompletionReplacesAnEarlierRejectedReview() { var e = new Entry { Draft = "reviewed locally", NeedsReview = true, FeedbackError = true, Feedback = "پاسخ قبلی نیاز به اصلاح دارد." }; LearningService.Complete(e); Assert.True(e.Complete); Assert.False(e.NeedsReview); Assert.False(e.FeedbackError); Assert.Equal("ثبت شخصی", e.Source); Assert.Equal("تکمیل با ارزیابی شخصی ثبت شد.", e.Feedback); }
    [Fact] public void ReviewFindsFirstFlaggedExercise() { var l = new Lesson { Id = "S05", Activities = [new Activity { Id = "a" }] }; var p = new Progress(); p.Entries["csharp/S05/a"] = new Entry { NeedsReview = true }; Assert.Equal(0, LearningService.NextReview([l], p)!.Value.Position); }
    [Fact]
    public void ReviewMovesPastTheCurrentChallengeAndWrapsToEarlierMistakes()
    {
        var first = new Lesson { Id = "R009", Activities = [new() { Id = "a" }, new() { Id = "b" }] };
        var second = new Lesson { Id = "API001", Activities = [new() { Id = "c" }] };
        var progress = new Progress();
        progress.Entries[first.ActivityKey("a")] = new() { NeedsReview = true };
        progress.Entries[first.ActivityKey("b")] = new() { NeedsReview = true };
        progress.Entries[second.ActivityKey("c")] = new() { NeedsReview = true };

        Assert.Equal((first, 1), LearningService.NextReview([first, second], progress, first, 0));
        Assert.Equal((second, 0), LearningService.NextReview([first, second], progress, first, 1));
        progress.Entries[second.ActivityKey("c")].NeedsReview = false;
        Assert.Equal((first, 0), LearningService.NextReview([first, second], progress, second, 0));
        progress.Entries[first.ActivityKey("a")].NeedsReview = false;
        Assert.Null(LearningService.NextReview([first, second], progress, first, 1));
    }
    [Fact] public void MissingInputIsValidationWithoutAReviewMistake() { var e=new Entry();LearningService.Check(new Activity{Answers=["0"]},e,[],0);Assert.True(e.FeedbackError);Assert.False(e.NeedsReview);Assert.False(e.Complete); }
    [Fact] public void CorrectingAnAnswerClearsTheErrorState() { var e=new Entry();var a=new Activity{Answers=["0"]};LearningService.Check(a,e,["1"],0);Assert.True(e.FeedbackError);Assert.True(e.NeedsReview);LearningService.Check(a,e,["0"],0);Assert.False(e.FeedbackError);Assert.False(e.NeedsReview);Assert.True(e.Complete); }
    [Fact]
    public void BudgetFeedbackExplainsWhichRequirementsAndCostNeedCorrection()
    {
        var activity = new Activity
        {
            Kind = "budget", Options = ["خواندن", "نوشتن", "خواندن پرهزینه"],
            Game = new() { Costs = [1, 1, 3], Goals = ["خواندن", "نوشتن"], Covers = [["خواندن"], ["نوشتن"], ["خواندن"]], Limit = 2 },
            Explanation = "طرح پذیرفته شد."
        };
        var entry = new Entry { Answers = ["2"] };
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.True(entry.NeedsReview);
        Assert.Contains("1 واحد از سقف بیشتر است", entry.Feedback);
        Assert.Contains("هنوز پوشش ندارند: نوشتن", LearningService.CurrentFeedback(activity, entry));

        entry.Answers = ["0"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Contains("هنوز پوشش ندارند: نوشتن", entry.Feedback);
        Assert.DoesNotContain("از سقف بیشتر", entry.Feedback);

        entry.Answers = ["0", "1"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);

        entry.Answers = ["2", "2"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Contains("معتبر نیستند", entry.Feedback);
        Assert.False(entry.NeedsReview);
        Assert.True(entry.Complete);
    }
    [Fact]
    public void RowAnswerFeedbackCountsMatchesOnlyAfterEveryRowIsAnswered()
    {
        var activity = new Activity
        {
            Kind = "slots", Rows = ["ردیف اول", "ردیف دوم"],
            Options = ["گزینه اول", "گزینه دوم"], Answers = ["0:0", "1:1"], Hint = "نقش هر ردیف را مرور کن."
        };
        var entry = new Entry { Answers = ["0:0", "0:1"] };
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Contains("همهٔ ردیف‌ها", entry.Feedback);
        Assert.False(entry.NeedsReview);

        entry.Answers = ["0:0", "1:0"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Contains("1 از 2 پاسخ درست است", LearningService.CurrentFeedback(activity, entry));
        Assert.True(entry.NeedsReview);
        Assert.False(entry.Complete);

        entry.Answers = ["1:1", "0:0"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);
    }

    [Fact]
    public void TraceReturnsToTheEarliestStepThatNeedsAttention()
    {
        var activity = new Activity
        {
            Kind = "trace", Rows = ["آغاز", "میانه", "پایان"], Options = ["0", "1"],
            Answers = ["2:0", "0:0", "1:1"], Hint = "مقدار را پس از هر اجرا یادداشت کن."
        };
        var entry = new Entry { Step = 2, Answers = ["2:1", "0:0"] };
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal(1, entry.Step);
        Assert.Contains("قدم 2", entry.Feedback);
        Assert.True(entry.FeedbackError);
        Assert.False(entry.NeedsReview);

        entry.Answers.Add("1:0");
        entry.Step = 2;
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal(1, entry.Step);
        Assert.Contains("1 از 3 پاسخ درست است. ردگیری را از قدم 2", LearningService.CurrentFeedback(activity, entry));
        Assert.Equal(new[] { "2:1", "0:0", "1:0" }, entry.Answers);
        Assert.True(entry.NeedsReview);

        entry.Answers = ["0:0", "1:1", "2:1"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal(2, entry.Step);
        entry.Answers[2] = "2:0";
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);
    }

    [Fact]
    public void IncorrectChoicesReceiveTheirOwnHintsAndSavedFeedbackUsesCurrentCopy()
    {
        var activity = new Activity
        {
            Options = ["درست", "گزینهٔ دوم", "گزینهٔ سوم"], Answers = ["0"],
            OptionHints = ["", "سرنخ دوم", "سرنخ سوم"], Hint = "سرنخ عمومی"
        };
        var entry = new Entry { Answers = ["1"] };
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal("هنوز درست نیست. سرنخ دوم", entry.Feedback);
        Assert.False(entry.Complete);

        activity.OptionHints[1] = "سرنخ دوم ویرایش‌شده";
        Assert.Equal("هنوز درست نیست. سرنخ دوم ویرایش‌شده", LearningService.CurrentFeedback(activity, entry));
        entry.Answers = ["2"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal("هنوز درست نیست. سرنخ سوم", entry.Feedback);

        entry.Answers = ["99"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Equal("هنوز درست نیست. سرنخ عمومی", entry.Feedback);
    }
    [Theory][InlineData("explain")][InlineData("workshop")]
    public void WrittenActivitiesCannotBeGradedWithAnEmptyAnswerKey(string kind) { var e=new Entry();LearningService.Check(new Activity{Kind=kind},e,[],0);Assert.False(e.Complete);Assert.True(e.FeedbackError); }
}
