namespace ILearn.Tests;

public class StudyTimeTests
{
    static readonly DateOnly Today = new(2026, 11, 20);
    static readonly StudyTime Engine = new();
    static readonly StudyPlanner Planner = new([
        new StudyTopic("CSJ01", Lesson.CSharpCoreSubject, "حافظه", "هدف", [], _ => [new("s1", "p1", "0", "f1", ["a", "b"])], new()
        {
            Id = "CSJ01",
            CourseId = Lesson.CSharpCoreSubject,
            Title = "حافظه",
            Sessions = Enumerable.Range(0, 6)
                .Select(i => new LessonSession { ResumeIndex = i, Title = $"بخش {i + 1}", Text = new string('آ', 3200), EstimatedMinutes = 10, Practice = new("تمرین", "معیار") })
                .ToArray(),
            Activities = []
        }, 1)
    ]);

    [Fact]
    public void NewLearnerAndFastCompletionAloneDoNotProduceIncrease()
    {
        Assert.Null(Engine.Suggest(New(15), Today));
        var data = Stable(60, sessionMinutes: 5);
        Assert.Null(Engine.Suggest(data, Today));
    }

    [Fact]
    public void IncreaseRequiresAcceptanceAndPreservesWeekdayBudgetsAndProgress()
    {
        var data = Stable(60, 35);
        data.Settings!.WeekdayMinutes[DayOfWeek.Saturday] = 20;
        var proposal = Engine.Suggest(data, Today);
        Assert.Equal(new StudyTimeSuggestion(66, false), proposal);
        Assert.Equal(60, data.Settings.DailyMinutes);
        Assert.Throws<InvalidOperationException>(() => Engine.Decide(data, Today, StudyTimeDecision.Accept, 65));
        Assert.Equal(60, data.Settings.DailyMinutes);
        Engine.Decide(data, Today, StudyTimeDecision.Accept, proposal!.Minutes);
        Assert.Equal(66, data.Settings.DailyMinutes);
        Assert.Equal(20, data.Settings.WeekdayMinutes[DayOfWeek.Saturday]);
        Assert.Equal(6, data.Topics["topic"].Attempts.Count);
        Assert.Null(Engine.Suggest(data, Today.AddDays(1)));
    }

    [Fact]
    public void HeavyScheduleCanBeReducedNowAndPersistentFatigueProposesSmallerDefault()
    {
        var data = Stable(90, 60);
        data.Days[Today.AddDays(-1)].Feeling = StudyFeeling.Hard;
        data.Days[Today.AddDays(-3)].Feeling = StudyFeeling.Exhausted;
        Assert.Equal(new StudyTimeSuggestion(68, false), Engine.Suggest(data, Today));
        var proposal = StudyTime.LightenToday(data, Planner, Today)!;
        Assert.Equal(new StudyTimeSuggestion(45, true), proposal);
        StudyScheduleSettings.Override(data, Today, proposal.Minutes);
        Assert.Equal(45, StudyScheduleSettings.Budget(data, Today));
        Assert.Equal(90, StudyScheduleSettings.Budget(data, Today.AddDays(1)));
        Engine.Decide(data, Today, StudyTimeDecision.Keep);
        Assert.Equal(90, data.Settings!.DailyMinutes);
    }

    [Fact]
    public void LongBudgetRequiresPersonalGrowthLimitAndOffersSmallChange()
    {
        var data = Stable(360, 200);
        Assert.Null(Engine.Suggest(data, Today));
        data.Settings!.GrowthLimit = 363;
        Assert.Equal(new StudyTimeSuggestion(363, false), Engine.Suggest(data, Today));
        Engine.Decide(data, Today, StudyTimeDecision.Disable);
        Assert.False(data.Settings.Suggestions);
        Assert.Null(Engine.Suggest(data, Today.AddDays(20)));
    }

    [Fact]
    public void MissingFeedbackPoorMasteryAndExcessHelpBlockGrowth()
    {
        var data = Stable(60, 35);
        foreach (var day in data.Days.Values) day.Feeling = null;
        Assert.Null(Engine.Suggest(data, Today));
        data = Stable(60, 35);
        var state = data.Topics["topic"];
        for (var i = 0; i < state.Sessions.Count; i++)
            state.Sessions[i] = state.Sessions[i] with { Help = 3 };
        Assert.Null(Engine.Suggest(data, Today));
        for (var i = 0; i < state.Attempts.Count; i++)
            state.Attempts[i] = state.Attempts[i] with { WeakSkills = ["شرط مرزی"], Score = 50 };
        Assert.Equal(new StudyTimeSuggestion(45, false), Engine.Suggest(data, Today));
    }

    [Fact]
    public void SuggestionsPauseWhenEveryWeekdayHasCustomBudgetOverride()
    {
        var data = Stable(60, 35);
        foreach (var day in Enum.GetValues<DayOfWeek>())
            data.Settings!.WeekdayMinutes[day] = 45;
        Assert.Null(Engine.Suggest(data, Today));
    }

    [Fact]
    public void LightenTodayWorksEvenWhenElapsedWallClockExceedsDailyBudget()
    {
        var data = New(30);
        data.Topics["CSJ01"] = new()
        {
            Open = true,
            Stage = StudyStage.Lesson,
            ActiveOn = Today,
            ActiveSince = DateTimeOffset.UtcNow.AddMinutes(-50)
        };
        var suggestion = StudyTime.LightenToday(data, Planner, Today);
        Assert.Equal(new StudyTimeSuggestion(15, true), suggestion);
    }

    static StudyProgress New(int minutes) => new()
    {
        Settings = new() { DailyMinutes = minutes, Paths = [Lesson.CSharpCoreSubject] }
    };

    static StudyProgress Stable(int budget, int sessionMinutes)
    {
        var data = New(budget);
        var state = data.Topics["topic"] = new() { Mastered = true };
        foreach (var offset in new[] { -13, -11, -9, -6, -3, -1 })
        {
            var day = Today.AddDays(offset);
            data.Days[day] = new() { PlannedMinutes = budget, Planned = ["topic/Assessment"], Feeling = StudyFeeling.Good };
            state.Sessions.Add(new(StudyStage.Assessment, day, true, sessionMinutes * 60, 0));
            state.Attempts.Add(new(StudyStage.Assessment, day, ["1", "2"], 100, []));
        }
        return data;
    }
}
