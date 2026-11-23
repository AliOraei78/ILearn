using System.Text.Json;
using ILearn.ContentTool;

namespace ILearn.Tests;

public sealed class StudyEditionTests
{
    static readonly CurriculumSnapshot Content = CurriculumFixture.Load();

    [Fact]
    public void OnlyPublishedCurriculumWithSubjectsAndTemplatesCanBeServed()
    {
        Assert.Throws<InvalidDataException>(() => (Content with { CodeTemplates = [] }).RequirePublishedEdition());
        Assert.Throws<InvalidDataException>(() => (Content with { CodeSubjects = [] }).RequirePublishedEdition());
        Assert.Same(Content, Content.RequirePublishedEdition());
    }

    [Fact]
    public void GuidedDraftsFollowStableSessionIdsAndDoNotGrantMastery()
    {
        var lesson = Content.Lessons.Single(chapter => chapter.Id == "R001");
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
        var lesson = Content.Lessons.Single(chapter => chapter.Id == "R001");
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
    public void ReplacingCurriculumPreservesEarnedExperienceForRemovedActivities()
    {
        var removedLesson = Content.Lessons.Single(l => l.Id == "R003");
        var updated = new CurriculumSnapshot(
            Content.Courses,
            Content.Lessons.Where(l => l.Id != "R003").ToArray(),
            Content.CodeRoomSamples,
            Content.Interviews,
            Content.StudyAssessments.Where(kv => kv.Key != "R003").ToDictionary(kv => kv.Key, kv => kv.Value),
            Content.RetiredActivityXp)
        {
            CodeSubjects = Content.CodeSubjects,
            CodeTemplates = Content.CodeTemplates
        };

        var published = CurriculumPublisher.KeepEarnedRewards(updated, Content);
        var retiredKey = removedLesson.ActivityKey("match-types");
        var progress = new Progress();
        progress.Entries[retiredKey] = new() { Complete = true };
        progress.Entries["csharp/S08/assessment"] = new() { Complete = true };

        var previousCalc = new ExperienceCalculator(Content, Content);
        var updatedCalc = new ExperienceCalculator(published, published);
        Assert.Equal(previousCalc.Calculate(progress), updatedCalc.Calculate(progress));
        Assert.Equal(20, updatedCalc.Calculate(progress));
    }
}
