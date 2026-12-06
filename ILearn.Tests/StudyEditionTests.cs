using System.Text.Json;

namespace ILearn.Tests;

public sealed class StudyEditionTests
{
    static readonly CurriculumSnapshot Content = CurriculumFixture.Load();

    [Fact]
    public void OnlyPublishedCurriculumWithCoursesLessonsAndAssessmentsCanBeServed()
    {
        Assert.Throws<InvalidDataException>(() => (Content with { Courses = [] }).RequirePublishedEdition());
        Assert.Throws<InvalidDataException>(() => (Content with { Lessons = [] }).RequirePublishedEdition());
        Assert.Throws<InvalidDataException>(() => (Content with { StudyAssessments = new Dictionary<string, StudyQuestion[][]>() }).Validate());
        Assert.Same(Content, Content.RequirePublishedEdition());
    }

    [Fact]
    public void GuidedDraftsFollowStableSessionIdsAndDoNotGrantMastery()
    {
        var lesson = Content.Lessons.Single(chapter => chapter.Id == "CSJ00");
        var topic = StudyCatalog.FromCurriculum(Content).Single(item => item.Id == lesson.Id);
        var planner = new StudyPlanner([topic]);
        var sessions = new StudySessionEngine(planner);
        var date = new DateOnly(2026, 11, 21);
        var now = new DateTimeOffset(2026, 11, 21, 8, 0, 0, TimeSpan.Zero);
        var progress = new StudyProgress();
        planner.Configure(progress, new() { Paths = [topic.Path], DailyMinutes = 60 });

        var index = Array.FindIndex(lesson.Sessions, section => section.ActivityIds.Contains("trace"));
        progress.Topics[topic.Id] = new() { LessonResumeIndex = lesson.GetSessionResumeIndex(index), LessonPosition = 0 };
        var state = sessions.Start(progress, topic, date, now);
        Assert.Equal(index, state.LessonPosition);

        GuidedResponseValidator.Record(topic, state, "trace", new("", ["2"], true));
        Assert.Throws<InvalidOperationException>(() =>
            GuidedResponseValidator.Record(topic, state, "missing", new("draft", [], true)));

        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(progress))!.Topics[topic.Id];
        Assert.Equal(["2"], restored.GuidedResponses["trace"].Choices);
        Assert.False(restored.Mastered);
    }

    [Fact]
    public void GuidedResponsesRecordTheVersionOfTheQuestionAnswered()
    {
        var lesson = Content.Lessons.Single(chapter => chapter.Id == "CSJ00");
        var activity = lesson.Activities.Single(item => item.Id == "constraints");
        activity.ContentVersion = 2;
        var state = new StudyTopicProgress
        {
            Open = true,
            Stage = StudyStage.Lesson,
            ActiveSince = DateTimeOffset.UtcNow,
            LessonPosition = Array.FindIndex(lesson.Sessions, part => part.ActivityIds.Contains(activity.Id))
        };
        var topic = StudyCatalog.FromCurriculum(Content).Single(item => item.Id == lesson.Id);

        GuidedResponseValidator.Record(topic, state, activity.Id, new("", activity.Answers, true));
        Assert.Equal(2, state.GuidedResponses[activity.Id].ContentVersion);
        Assert.Equal(0, JsonSerializer.Deserialize<StudyGuidedResponse>(
            """{"Draft":"","Choices":["0"],"Checked":true}""")!.ContentVersion);
    }

    [Fact]
    public void PruningUnknownTopicsPreservesValidCoreStudyProgress()
    {
        var study = new StudyProgress
        {
            Settings = new() { Paths = ["legacy-course", Lesson.CSharpCoreSubject], DailyMinutes = 45 }
        };
        study.Topics["CSJ00"] = new() { Mastered = true };
        study.Topics["R001"] = new() { Mastered = true };

        var pruned = StudyScheduleSettings.PruneUnknownContent(
            study,
            [Lesson.CSharpCoreSubject, Lesson.RestApiCoreSubject],
            new HashSet<string>(StringComparer.Ordinal) { "CSJ00", "CSJ01" });

        Assert.True(pruned);
        Assert.Equal([Lesson.CSharpCoreSubject], study.Settings.Paths);
        Assert.True(study.Topics.ContainsKey("CSJ00"));
        Assert.False(study.Topics.ContainsKey("R001"));
    }
}
