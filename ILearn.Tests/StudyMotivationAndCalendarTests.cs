using System.Text.Json;

namespace ILearn.Tests;

public class StudyMotivationAndCalendarTests
{
    static readonly DateOnly Date = new(2026, 11, 25);
    static readonly DateTimeOffset Now = new(2026, 11, 25, 10, 0, 0, TimeSpan.Zero);
    static readonly CurriculumSnapshot Content = CurriculumFixture.Load();
    static readonly IReadOnlyList<StudyTopic> Topics = StudyCatalog.FromCurriculum(Content);
    static readonly StudyPlanner Planner = new(Topics);
    static readonly StudySessionEngine Engine = new(Planner);

    static readonly StudyTopic Csj00 = Topics.Single(t => t.Id == "CSJ00");
    static readonly StudyTopic Csj01 = Topics.Single(t => t.Id == "CSJ01");

    [Fact]
    public void EmergencyModeDefaultsToTwoMinutesAdaptsLongLessonsAndRestoresNormalPlan()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });

        Assert.Equal(2, StudyScheduleSettings.EffectiveEmergencyMinutes(study.Settings));
        Assert.False(StudyScheduleSettings.IsEmergencyActive(study, Date));
        var normalPlan = Planner.Plan(study, Date, Now);
        Assert.True(normalPlan[0].Minutes >= 3);

        // Activate default 2-minute emergency mode -> allocates minimum 1 lesson step instead of locking out.
        StudyScheduleSettings.ActivateEmergency(study, Date);
        Assert.True(StudyScheduleSettings.IsEmergencyActive(study, Date));
        Assert.Equal(2, StudyScheduleSettings.Budget(study, Date));

        var emergencyPlan = Planner.Plan(study, Date, Now);
        var allocated = Assert.Single(emergencyPlan);
        Assert.Equal(Csj00, allocated.Topic);
        Assert.True(allocated.Minutes >= 3);
        Assert.Single(Planner.BuildDailyPlan(study, Date).RemainingSteps);
        Assert.Equal(EmptyPlanReason.None, Planner.DiagnoseEmptyPlan(study, Date, Now).Reason);

        var sessionState = Engine.Start(study, Csj00, Date, Now);
        Assert.True(sessionState.Open);
        StudySessionEngine.Pause(sessionState, Now.AddSeconds(30));

        // Customize emergency minutes to 5 min and then 10 min -> updates active day, settings, and allocated steps.
        StudyScheduleSettings.SetEmergencyMinutes(study, Date, 5);
        Assert.Equal(5, study.Settings!.EmergencyMinutes);
        Assert.Equal(5, StudyScheduleSettings.Budget(study, Date));

        StudyScheduleSettings.SetEmergencyMinutes(study, Date, 10);
        Assert.Equal(10, StudyScheduleSettings.Budget(study, Date));
        Assert.True(Planner.BuildDailyPlan(study, Date).TotalPlannedCount >= 3);

        // Deactivate emergency mode ("فعالسازی برنامه عادی") -> restores 30-min budget & full multi-step projection.
        StudyScheduleSettings.DeactivateEmergency(study, Date);
        Assert.False(StudyScheduleSettings.IsEmergencyActive(study, Date));
        Assert.Equal(30, StudyScheduleSettings.Budget(study, Date));
        Assert.True(Planner.BuildDailyPlan(study, Date).RemainingSteps.Count > 1);
    }

    [Fact]
    public void LegacySettingsWithoutEmergencyMinutesDeserializeSafely()
    {
        var legacyJson = """{"Paths":["csharp-core"],"DailyMinutes":20}""";
        var settings = JsonSerializer.Deserialize<StudySettings>(legacyJson)!;
        Assert.Equal(2, StudyScheduleSettings.EffectiveEmergencyMinutes(settings));

        var progress = new StudyProgress();
        Planner.Configure(progress, settings);
        Assert.Equal(2, settings.EmergencyMinutes);
    }

    [Fact]
    public void PersianDatesConvertsNormalLeapAndMonthBoundariesAccurately()
    {
        // 2026-11-25 is 1405/09/04 (4 Azar 1405, Wednesday)
        var shamsi = PersianDates.ToShamsi(new(2026, 11, 25));
        Assert.Equal(new ShamsiDate(1405, 9, 4), shamsi);
        Assert.Equal(new DateOnly(2026, 11, 25), PersianDates.FromShamsi(1405, 9, 4));
        Assert.Equal("۱۴۰۵/۰۹/۰۴", PersianDates.FormatNumeric(new(2026, 11, 25)));
        Assert.Equal("۴ آذر ۱۴۰۵", PersianDates.FormatReadable(new(2026, 11, 25)));
        Assert.Equal("چهارشنبه، ۴ آذر ۱۴۰۵", PersianDates.FormatFull(new(2026, 11, 25)));

        // Leap year 1403 Esfand has 30 days; 1404 Esfand has 29 days.
        Assert.Equal(30, PersianDates.MonthLength(1403, 12));
        Assert.Equal(29, PersianDates.MonthLength(1404, 12));

        var grid = PersianDates.BuildMonthGrid(new(2026, 11, 25), 0);
        Assert.Equal(30, grid.Days.Count);
        Assert.Equal(PersianDates.SaturdayOffset(grid.Days[0].DayOfWeek), grid.LeadingEmptyCells);
        Assert.Equal("آذر ۱۴۰۵", grid.Title);

        // Month boundary crossing Esfand -> Farvardin next year.
        var (nextY, nextM) = PersianDates.AddShamsiMonths(1405, 12, 1);
        Assert.Equal((1406, 1), (nextY, nextM));
    }

    [Fact]
    public void EmergencyCompletionEarnsSameNormalCheckmarkAndTracksDaysStepsAndStreak()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });

        var day1 = Date.AddDays(-2);
        var day2 = Date.AddDays(-1);
        var day3 = Date;

        // Day 1: completed normally (all planned tasks for a 3-min day done).
        StudyScheduleSettings.Override(study, day1, 3);
        Engine.Start(study, Csj00, day1, Now.AddDays(-2));
        Engine.Submit(Csj00, study, day1, Now.AddDays(-2).AddMinutes(5));

        // Day 2: completed via Emergency Mode (1 completed activity).
        StudyScheduleSettings.ActivateEmergency(study, day2);
        Engine.Start(study, Csj00, day2, Now.AddDays(-1));
        Engine.Submit(Csj00, study, day2, Now.AddDays(-1).AddMinutes(2));

        // Day 3 (today): Emergency Mode requires completing the allocated emergency lesson;
        // pausing after >= 2 minutes alone does NOT tick the day.
        StudyScheduleSettings.ActivateEmergency(study, day3);
        var d3State = Engine.Start(study, Csj00, day3, Now);
        StudySessionEngine.Pause(d3State, Now.AddSeconds(125));
        StudyTracker.SyncDayCompletion(study, Planner, day3, day3, Now.AddSeconds(125));
        Assert.False(StudyTracker.DayStatus(study, Planner, day3, day3, Now.AddSeconds(125)).IsCompleted);

        Engine.Start(study, Csj00, day3, Now.AddSeconds(130));
        Engine.Submit(Csj00, study, day3, Now.AddSeconds(160));

        var s1 = StudyTracker.DayStatus(study, Planner, day1, day3, Now.AddMinutes(3));
        var s2 = StudyTracker.DayStatus(study, Planner, day2, day3, Now.AddMinutes(3));
        var s3 = StudyTracker.DayStatus(study, Planner, day3, day3, Now.AddMinutes(3));

        Assert.True(s1.IsCompleted);
        Assert.True(s2.IsCompleted);
        Assert.True(s2.IsEmergency);
        Assert.True(s3.IsCompleted);
        Assert.Equal(155, s3.LoggedSeconds);

        var summary = StudyTracker.Summarize(study, Planner, day3, Now.AddMinutes(3));
        Assert.Equal(3, summary.CompletedDays);
        Assert.Equal(3, summary.CompletedSteps);
        Assert.Equal(3, summary.CurrentStreak);
        Assert.Equal(3, summary.LongestStreak);
        Assert.Equal(3, summary.RecentCompletedDays);
    }

    [Fact]
    public void FreePracticeRequiresCompletedDayOrIntentionalRestDayAndNeverTicksUnconfiguredDays()
    {
        // 1. Unconfigured user (Settings == null): never marked completed, never eligible for extra XP.
        var unconfigured = new StudyProgress();
        Assert.False(StudyTracker.CanAwardExtra(unconfigured, Planner, Date, Now));
        var unconfiguredStatus = StudyTracker.DayStatus(unconfigured, Planner, Date, Date, Now);
        Assert.False(unconfiguredStatus.IsCompleted);
        var unconfiguredExtra = StudyTracker.RecordFreeExtra(unconfigured, Planner, Date, Now, Csj01, StudyFreeMode.Practice, 0);
        Assert.False(unconfiguredExtra.Recorded);
        Assert.Empty(unconfigured.Days);

        // 2. Normal 30-min day before completion: free practice is not rewarded as extra yet.
        var normal = new StudyProgress();
        Planner.Configure(normal, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });
        Assert.False(StudyTracker.CanAwardExtra(normal, Planner, Date, Now));
        var earlyExtra = StudyTracker.RecordFreeExtra(normal, Planner, Date, Now, Csj01, StudyFreeMode.Practice, 0);
        Assert.False(earlyExtra.Recorded);
        Assert.False(StudyTracker.DayStatus(normal, Planner, Date, Date, Now).IsCompleted);

        // 3. Intentional 0-min rest day: free practice earns extra XP and ticks the rest day.
        StudyScheduleSettings.Override(normal, Date, 0);
        Assert.True(StudyTracker.CanAwardExtra(normal, Planner, Date, Now));
        var restExtra = StudyTracker.RecordFreeExtra(normal, Planner, Date, Now, Csj01, StudyFreeMode.Practice, 0);
        Assert.True(restExtra.Recorded);
        Assert.Equal(StudyTracker.FreeExtraXp, restExtra.XpAwarded);
        Assert.True(StudyTracker.DayStatus(normal, Planner, Date, Date, Now).IsCompleted);
    }

    [Fact]
    public void FastLearnerAndCompletionLatchPreserveCheckmarkAndResetWhenReturningToNormalBudget()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 6, Paths = [Lesson.CSharpCoreSubject] });

        var yesterday = Date.AddDays(-1);
        var yNow = Now.AddDays(-1);

        // Complete 2 lesson sections on CSJ00 in only 20 seconds wall-clock each; estimated minutes sum >= 6.
        Engine.Start(study, Csj00, yesterday, yNow);
        Engine.Submit(Csj00, study, yesterday, yNow.AddSeconds(20));
        Planner.SyncDayPlan(study, yesterday);

        Engine.Start(study, Csj00, yesterday, yNow.AddSeconds(30));
        Engine.Submit(Csj00, study, yesterday, yNow.AddSeconds(50));
        Planner.SyncDayPlan(study, yesterday);

        var statusYesterday = StudyTracker.DayStatus(study, Planner, yesterday, Date, Now);
        Assert.True(statusYesterday.IsCompleted);
        Assert.Equal(40, statusYesterday.LoggedSeconds);

        // Emergency completion latches day.Completed once lesson finishes, then DeactivateEmergency clears it when normal plan has remaining lessons.
        StudyScheduleSettings.ActivateEmergency(study, Date);
        Engine.Start(study, Csj00, Date, Now);
        StudySessionEngine.Pause(study.Topics[Csj00.Id], Now.AddSeconds(125));
        StudyTracker.SyncDayCompletion(study, Planner, Date, Date, Now.AddSeconds(125));
        Assert.False(StudyScheduleSettings.Day(study, Date).Completed);
        Assert.False(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddSeconds(125)).IsCompleted);

        Engine.Start(study, Csj00, Date, Now.AddSeconds(130));
        Engine.Submit(Csj00, study, Date, Now.AddSeconds(150));
        StudyTracker.SyncDayCompletion(study, Planner, Date, Date, Now.AddSeconds(150));
        Assert.True(StudyScheduleSettings.Day(study, Date).Completed);
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddSeconds(150)).IsCompleted);

        StudyScheduleSettings.DeactivateEmergency(study, Date);
        StudyTracker.SyncDayCompletion(study, Planner, Date, Date, Now.AddSeconds(150));
        Assert.False(StudyScheduleSettings.Day(study, Date).Completed);
        Assert.False(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddSeconds(150)).IsCompleted);
    }

    [Fact]
    public void StudyTimeWeekExcludesEmergencySessionsAndAttemptsWhileSummaryCountsCompletedEmergencyDays()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });

        var emergencyDay = Date.AddDays(-1);
        var eNow = Now.AddDays(-1);
        StudyScheduleSettings.ActivateEmergency(study, emergencyDay);
        study.Topics[Csj00.Id] = new() { Stage = StudyStage.Assessment };
        var state = Engine.Start(study, Csj00, emergencyDay, eNow);
        var wrongAnswers = Enumerable.Repeat("wrong", StudySessionEngine.Questions(Csj00, state).Length).ToArray();
        StudySessionEngine.Draft(Csj00, state, wrongAnswers);
        var attempt = Engine.Submit(Csj00, study, emergencyDay, eNow.AddSeconds(90));
        Assert.NotNull(attempt);
        Assert.False(attempt!.Passed);
        StudyTracker.SyncDayCompletion(study, Planner, emergencyDay, Date, Now);

        var week = StudyTime.Week(study, Date.AddDays(-6), Date.AddDays(1));
        Assert.Equal(0, week.StudyDays);
        Assert.Equal(0, week.Completed);
        Assert.Equal(0, week.Assessments);

        var summary = StudyTracker.Summarize(study, Planner, Date, Now);
        Assert.Equal(1, summary.CompletedDays);
        Assert.Equal(1, summary.RecentCompletedDays);
    }

    [Fact]
    public void LessonFirstFastCompletionTicksDayImmediatelyAndRewardsNextStepAsExtra()
    {
        var study = new StudyProgress();
        // CSJ00 fixture has 3 lesson parts (9 estimated minutes total); (lessonMinutes + 1) = 10-min budget leaves 1m, so Practice (3m) does not fit.
        var lessonMinutes = Enumerable.Range(0, Csj00.Source.Sessions.Length)
            .Sum(pos => Planner.Task(Csj00, StudyStage.Lesson, pos).Minutes);
        Planner.Configure(study, new() { DailyMinutes = lessonMinutes + 1, Paths = [Lesson.CSharpCoreSubject] });

        for (var i = 0; i < Csj00.Source.Sessions.Length; i++)
        {
            Engine.Start(study, Csj00, Date, Now.AddMinutes(i));
            Engine.Submit(Csj00, study, Date, Now.AddMinutes(i).AddSeconds(15));
        }

        Assert.Empty(Planner.Plan(study, Date, Now.AddMinutes(5)));
        Assert.Equal(EmptyPlanReason.DailyLessonsCompleted, Planner.DiagnoseEmptyPlan(study, Date, Now.AddMinutes(5)).Reason);
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(5)).IsCompleted);

        // Completing the next step on the same day qualifies as Official Extra Practice (+15 XP).
        Engine.Start(study, Csj00, Date, Now.AddMinutes(6), new StudyStartOptions(AllowOutsideBudget: true));
        StudySessionEngine.Draft(Csj00, study.Topics[Csj00.Id], StudySessionEngine.Questions(Csj00, study.Topics[Csj00.Id]).Select(q => q.Answer).ToArray());
        var practice = Engine.Submit(Csj00, study, Date, Now.AddMinutes(7));
        Assert.True(practice!.Passed);
        var bonus = StudyTracker.RecordOfficialExtra(study, Planner, Date, Now.AddMinutes(7), Csj00, StudyStage.Practice);
        Assert.True(bonus.Recorded);
        Assert.Equal(StudyTracker.OfficialExtraXp, bonus.XpAwarded);
    }

    [Fact]
    public void ManualHigherOverrideAndRetiredCatalogTopicsNeverLosePastCheckmarks()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });

        // Scenario 1 (Saturday with retired chapter + CSJ00, PlannedMinutes = 20):
        // 3 retired sessions (4+3+2=9m fallback) + 12m CSJ00 (3 lessons + Practice) = 21m >= 20m -> Completed!
        var saturday = Date.AddDays(-4);
        study.Days[saturday] = new() { PlannedMinutes = 20, Planned = ["retired-topic/Lesson", "CSJ00/Lesson"] };
        study.Topics["retired-topic"] = new()
        {
            Mastered = true,
            Sessions =
            [
                new(StudyStage.Lesson, saturday, true, 40, 0),
                new(StudyStage.Practice, saturday, true, 20, 0),
                new(StudyStage.Assessment, saturday, true, 25, 0)
            ]
        };
        study.Topics[Csj00.Id] = new()
        {
            Stage = StudyStage.Assessment,
            Sessions =
            [
                new(StudyStage.Lesson, saturday, true, 100, 0, 0, 0),
                new(StudyStage.Lesson, saturday, true, 120, 0, 1, 2),
                new(StudyStage.Lesson, saturday, true, 90, 0, 2, 3),
                new(StudyStage.Practice, saturday, true, 80, 0)
            ]
        };
        Assert.True(StudyTracker.DayStatus(study, Planner, saturday, Date, Now).IsCompleted);

        // Scenario 2 (Past day already latched Completed preserves checkmark even with retired/unmatched entries).
        var tuesday = Date.AddDays(-1);
        study.Overrides[tuesday] = 50;
        study.Days[tuesday] = new()
        {
            PlannedMinutes = 50,
            Planned = ["CSJ01/Lesson", "CSJ01/Lesson/1", "CSJ01/Assessment", "CSJ00/Review"],
            Completed = true
        };
        study.Topics[Csj01.Id] = new()
        {
            Mastered = true,
            Sessions =
            [
                new(StudyStage.Lesson, tuesday, true, 400, 0, 0, 0),
                new(StudyStage.Lesson, tuesday, true, 500, 0, 1, 1),
                new(StudyStage.Practice, tuesday, true, 300, 0),
                new(StudyStage.Assessment, tuesday, true, 250, 0)
            ]
        };
        Assert.True(StudyTracker.DayStatus(study, Planner, tuesday, Date, Now).IsCompleted);
    }

    [Fact]
    public void SlowLearnerExceedingDailyMinutesIsNeverLockedOutOrPrematurelyCompleted()
    {
        var study = new StudyProgress();
        var lessonMinutes = Enumerable.Range(0, Csj00.Source.Sessions.Length)
            .Sum(pos => Planner.Task(Csj00, StudyStage.Lesson, pos).Minutes);
        Planner.Configure(study, new() { DailyMinutes = lessonMinutes, Paths = [Lesson.CSharpCoreSubject] });

        var initialDaily = Planner.BuildDailyPlan(study, Date);
        Assert.Equal(Csj00.Source.Sessions.Length, initialDaily.TotalPlannedCount);
        Assert.False(initialDaily.IsCompleted);

        // Learner spends 45 real minutes on Lesson part 0 alone (far exceeding daily allocation parameter).
        var s0 = Engine.Start(study, Csj00, Date, Now);
        StudySessionEngine.Pause(s0, Now.AddMinutes(30));
        Assert.False(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(30)).IsCompleted);
        Assert.Equal(initialDaily.TotalPlannedCount, Planner.BuildDailyPlan(study, Date).TotalPlannedCount);

        Engine.Start(study, Csj00, Date, Now.AddMinutes(31));
        Engine.Submit(Csj00, study, Date, Now.AddMinutes(46));
        Assert.False(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(46)).IsCompleted);

        // Remaining lesson sections stay completely unlocked despite 45+ minutes logged.
        for (var pos = 1; pos < Csj00.Source.Sessions.Length; pos++)
        {
            var part = Engine.Start(study, Csj00, Date, Now.AddMinutes(46 + pos * 20));
            Assert.Equal(pos, part.LessonPosition);
            Engine.Submit(Csj00, study, Date, Now.AddMinutes(46 + pos * 20 + 15));
        }

        var finalStatus = StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(120));
        Assert.True(finalStatus.IsCompleted);
        Assert.Equal(Csj00.Source.Sessions.Length, finalStatus.CompletedPlannedSteps);
        Assert.Equal(Csj00.Source.Sessions.Length, finalStatus.PlannedSteps);
        Assert.True(finalStatus.LoggedMinutes >= 60);
    }

    [Fact]
    public void FastLearnerCompletingAllPlannedLessonsQuicklyTicksDayAndAwardsExtraXp()
    {
        var study = new StudyProgress();
        var lessonMinutes = Enumerable.Range(0, Csj00.Source.Sessions.Length)
            .Sum(pos => Planner.Task(Csj00, StudyStage.Lesson, pos).Minutes);
        Planner.Configure(study, new() { DailyMinutes = lessonMinutes, Paths = [Lesson.CSharpCoreSubject] });

        for (var pos = 0; pos < Csj00.Source.Sessions.Length; pos++)
        {
            Engine.Start(study, Csj00, Date, Now.AddSeconds(pos * 20));
            Engine.Submit(Csj00, study, Date, Now.AddSeconds(pos * 20 + 15));
        }

        var status = StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(2));
        Assert.True(status.IsCompleted);
        Assert.True(status.LoggedSeconds < 120);
        Assert.Equal(EmptyPlanReason.DailyLessonsCompleted, Planner.DiagnoseEmptyPlan(study, Date, Now.AddMinutes(2)).Reason);

        Engine.Start(study, Csj00, Date, Now.AddMinutes(3), new StudyStartOptions(AllowOutsideBudget: true));
        StudySessionEngine.Draft(Csj00, study.Topics[Csj00.Id], StudySessionEngine.Questions(Csj00, study.Topics[Csj00.Id]).Select(q => q.Answer).ToArray());
        Assert.True(Engine.Submit(Csj00, study, Date, Now.AddMinutes(4))!.Passed);
        var officialExtra = StudyTracker.RecordOfficialExtra(study, Planner, Date, Now.AddMinutes(4), Csj00, StudyStage.Practice);
        Assert.True(officialExtra.Recorded);
        Assert.Equal(StudyTracker.OfficialExtraXp, officialExtra.XpAwarded);
    }

    [Fact]
    public void ChangingTodayTimeUpdatesDailyCurriculumAndReevaluatesCompletionBothWays()
    {
        var study = new StudyProgress();
        var part0Minutes = Planner.Task(Csj00, StudyStage.Lesson, 0).Minutes;
        var part1Minutes = Planner.Task(Csj00, StudyStage.Lesson, 1).Minutes;
        Planner.Configure(study, new() { DailyMinutes = part0Minutes, Paths = [Lesson.CSharpCoreSubject] });

        Engine.Start(study, Csj00, Date, Now);
        Engine.Submit(Csj00, study, Date, Now.AddMinutes(2));
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(2)).IsCompleted);
        Assert.True(StudyScheduleSettings.Day(study, Date).Completed);

        // Increase today's time -> daily plan expands and today is no longer completed until new lessons finish.
        StudyScheduleSettings.Override(study, Date, part0Minutes + part1Minutes);
        Planner.SyncDayPlan(study, Date);
        var expanded = Planner.BuildDailyPlan(study, Date);
        Assert.Equal(1, expanded.CompletedPlannedCount);
        Assert.Equal(1, expanded.RemainingCount);
        Assert.False(expanded.IsCompleted);
        Assert.False(StudyScheduleSettings.Day(study, Date).Completed);
        Assert.False(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(2)).IsCompleted);

        // Decrease today's time back to part0Minutes -> already completed lesson satisfies the reduced plan immediately.
        StudyScheduleSettings.Override(study, Date, part0Minutes);
        Planner.SyncDayPlan(study, Date);
        var reduced = Planner.BuildDailyPlan(study, Date);
        Assert.True(reduced.IsCompleted);
        Assert.True(StudyScheduleSettings.Day(study, Date).Completed);
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(2)).IsCompleted);
    }

    [Fact]
    public void OutsideActivePathStudyDoesNotShrinkActiveDailyPlanAndEarnsExtraOnlyAfterCompletion()
    {
        var study = new StudyProgress();
        var part0Minutes = Planner.Task(Csj00, StudyStage.Lesson, 0).Minutes;
        Planner.Configure(study, new() { DailyMinutes = part0Minutes, Paths = [Lesson.CSharpCoreSubject] });
        var raj00 = Topics.Single(t => t.Id == "RAJ00");

        // Official session outside active paths does NOT credit toward C# Core daily plan and does NOT award extra XP before plan completes.
        Engine.Start(study, raj00, Date, Now, new StudyStartOptions(AllowOutsideActivePaths: true));
        Engine.Submit(raj00, study, Date, Now.AddMinutes(5));
        var planAfterOutside = Planner.BuildDailyPlan(study, Date);
        Assert.Equal(0, planAfterOutside.CompletedPlannedCount);
        Assert.Single(planAfterOutside.RemainingSteps);
        Assert.Equal(Csj00, planAfterOutside.RemainingSteps[0].Task.Topic);
        Assert.False(planAfterOutside.IsCompleted);
        Assert.False(StudyTracker.CanAwardExtra(study, Planner, Date, Now.AddMinutes(5)));

        // Complete active-path daily plan -> day ticks complete, now outside-path official step earns Extra XP (+15).
        Engine.Start(study, Csj00, Date, Now.AddMinutes(6));
        Engine.Submit(Csj00, study, Date, Now.AddMinutes(8));
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(8)).IsCompleted);
        Assert.True(StudyTracker.CanAwardExtra(study, Planner, Date, Now.AddMinutes(8)));

        Engine.Start(study, raj00, Date, Now.AddMinutes(9), new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true));
        Engine.Submit(raj00, study, Date, Now.AddMinutes(11));
        var extra = StudyTracker.RecordOfficialExtra(study, Planner, Date, Now.AddMinutes(11), raj00, StudyStage.Lesson);
        Assert.True(extra.Recorded);
        Assert.Equal(StudyTracker.OfficialExtraXp, extra.XpAwarded);
    }

    [Fact]
    public void PositiveBudgetSmallerThanFirstLessonStillAllocatesMinimumOneLesson()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 1, Paths = [Lesson.CSharpCoreSubject] });

        var plan = Planner.BuildDailyPlan(study, Date);
        var step = Assert.Single(plan.RemainingSteps);
        Assert.Equal(Csj00, step.Task.Topic);
        Assert.Equal(EmptyPlanReason.None, Planner.DiagnoseEmptyPlan(study, Date, Now).Reason);

        Engine.Start(study, Csj00, Date, Now);
        Engine.Submit(Csj00, study, Date, Now.AddMinutes(3));
        Assert.True(StudyTracker.DayStatus(study, Planner, Date, Date, Now.AddMinutes(3)).IsCompleted);
    }

    [Fact]
    public void LightenTodayStillWorksAfterWallClockExceedsDailyBudget()
    {
        var study = new StudyProgress();
        Planner.Configure(study, new() { DailyMinutes = 30, Paths = [Lesson.CSharpCoreSubject] });

        var s0 = Engine.Start(study, Csj00, Date, Now);
        StudySessionEngine.Pause(s0, Now.AddMinutes(45));

        var suggestion = StudyTime.LightenToday(study, Planner, Date);
        Assert.NotNull(suggestion);
        Assert.Equal(new StudyTimeSuggestion(15, true), suggestion);
    }

    [Fact]
    public void ExtraPracticesAwardBonusXpBadgesWithoutDuplicationOrMutatingOfficialMastery()
    {
        var progress = new Progress();
        Planner.Configure(progress.Study, new() { DailyMinutes = 3, Paths = [Lesson.CSharpCoreSubject] });

        // Complete today's planned step first.
        Engine.Start(progress.Study, Csj00, Date, Now);
        Engine.Submit(Csj00, progress.Study, Date, Now.AddMinutes(3));
        Assert.True(StudyTracker.DayStatus(progress.Study, Planner, Date, Date, Now.AddMinutes(3)).IsCompleted);

        // Next official step on same day counts as official extra practice (+15 XP).
        Engine.Start(progress.Study, Csj00, Date, Now.AddMinutes(4), new StudyStartOptions(AllowOutsideBudget: true));
        Engine.Submit(Csj00, progress.Study, Date, Now.AddMinutes(6));
        var officialExtra = StudyTracker.RecordOfficialExtra(progress.Study, Planner, Date, Now.AddMinutes(6), Csj00, StudyStage.Lesson);
        Assert.True(officialExtra.Recorded);
        Assert.Equal(StudyTracker.OfficialExtraXp, officialExtra.XpAwarded);
        Assert.Equal("first-extra", officialExtra.NewlyUnlockedBadge?.Id);

        // Passing free practice awards +10 XP once per variant without mutating Topics.
        var free1 = StudyTracker.RecordFreeExtra(progress.Study, Planner, Date, Now.AddMinutes(8), Csj01, StudyFreeMode.Practice, 0);
        Assert.True(free1.Recorded);
        Assert.Equal(StudyTracker.FreeExtraXp, free1.XpAwarded);
        Assert.False(progress.Study.Topics.ContainsKey(Csj01.Id));

        // Submitting same free variant again on same day does not duplicate XP.
        var duplicateFree = StudyTracker.RecordFreeExtra(progress.Study, Planner, Date, Now.AddMinutes(9), Csj01, StudyFreeMode.Practice, 0);
        Assert.False(duplicateFree.Recorded);
        Assert.Equal(0, duplicateFree.XpAwarded);

        // Bonus XP integrates directly into LearningService.Xp & ExperienceCalculator.
        Assert.Equal(25, StudyTracker.TotalBonusXp(progress.Study));
        Assert.Equal(25, LearningService.Xp(progress));
        Assert.Equal(25, new ExperienceCalculator().Calculate(progress));
    }
}
