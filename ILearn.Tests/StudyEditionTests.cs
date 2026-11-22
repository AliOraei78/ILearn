using System.Text.Json;
using ILearn.Application.Learning;
using ILearn.ContentTool;
using ILearn.Infrastructure.Learning;

namespace ILearn.Tests;

public sealed class StudyEditionTests
{
    static readonly CurriculumSnapshot Previous = CurriculumFixture.Load();
    static readonly CurriculumSnapshot Content = StudyEdition.FromLegacy(Previous);

    [Fact]
    public void OnlyTheStudyEditionWithDatabaseTemplatesCanBeServed()
    {
        Assert.Throws<InvalidDataException>(() => Previous.RequirePublishedEdition());
        Assert.Throws<InvalidDataException>(() => (Content with { CodeTemplates = [] }).RequirePublishedEdition());
        Assert.Same(Content, Content.RequirePublishedEdition());
    }

    [Fact]
    public void EveryActiveChapterKeepsItsSessionsAndIndependentAssessmentBank()
    {
        Assert.True(Content.UsesStudyRoutine);
        Assert.Equal(Previous.Lessons.Where(chapter => !chapter.Legacy).Select(chapter => chapter.Id),
            Content.Lessons.Select(chapter => chapter.Id));
        foreach (var (old, chapter) in Previous.Lessons.Where(chapter => !chapter.Legacy).Zip(Content.Lessons))
        {
            Assert.Equal(old.Sessions.Select((_, position) => old.GetSessionResumeIndex(position)),
                chapter.Sessions.Select((_, position) => chapter.GetSessionResumeIndex(position)));
            Assert.Equal(old.Activities.Count, chapter.Activities.Count);
            Assert.Same(Previous.StudyAssessments[chapter.Id], Content.StudyAssessments[chapter.Id]);
            Assert.All(chapter.Activities, activity =>
            {
                Assert.Null(activity.Game);
                Assert.Null(activity.Puzzle);
                Assert.Contains(activity.Kind, new[] { "choice", "explain", "workshop" });
            });
        }
        var converted = Content.Lessons.Single(chapter => chapter.Id == "R001").Activities.Single(activity => activity.Id == "guided-constraints");
        Assert.Contains("dotnet build", converted.Prompt);
        Assert.Contains("وابستگی", converted.Prompt);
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
        var index = Array.FindIndex(lesson.Sessions, section => section.ActivityIds.Contains("guided-constraints"));
        progress.Topics[topic.Id] = new() { LessonResumeIndex = lesson.GetSessionResumeIndex(index), LessonPosition = 0 };
        var state = sessions.Start(progress, topic, date, now);
        Assert.Equal(index, state.LessonPosition);
        StudySessionEngine.RecordGuidedResponse(topic, state, "guided-constraints", new("ساخت و اجرا در پوشهٔ پروژه", [], true));
        Assert.Throws<InvalidOperationException>(() => StudySessionEngine.RecordGuidedResponse(topic, state, "missing", new("draft", [], true)));
        var restored = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(progress))!.Topics[topic.Id];
        Assert.Equal("ساخت و اجرا در پوشهٔ پروژه", restored.GuidedResponses["guided-constraints"].Draft);
        Assert.False(restored.Mastered);
    }

    [Fact]
    public void GuidedResponsesRecordTheVersionOfTheQuestionAnswered()
    {
        var edition = StudyEdition.FromLegacy(Previous);
        var lesson = edition.Lessons.Single(chapter => chapter.Id == "R009");
        var activity = lesson.Activities.Single(item => item.Id == "observe");
        activity.ContentVersion = 1;
        var state = new StudyTopicProgress
        {
            Open = true,
            Stage = StudyStage.Lesson,
            ActiveSince = DateTimeOffset.UtcNow,
            LessonPosition = Array.FindIndex(lesson.Sessions, part => part.ActivityIds.Contains(activity.Id))
        };
        var topic = StudyCatalog.FromCurriculum(edition).Single(item => item.Id == lesson.Id);

        StudySessionEngine.RecordGuidedResponse(topic, state, activity.Id, new("", activity.Answers, true));
        Assert.Equal(1, state.GuidedResponses[activity.Id].ContentVersion);
        Assert.Equal(0, JsonSerializer.Deserialize<StudyGuidedResponse>(
            """{"Draft":"","Choices":["0"],"Checked":true}""")!.ContentVersion);
    }

    [Fact]
    public void GuidedPromptsCarryTheInputsPreviouslyShownByTheGame()
    {
        foreach (var chapter in Previous.Lessons.Where(chapter => !chapter.Legacy))
        {
            var migrated = Content.Lessons.Single(lesson => lesson.Id == chapter.Id);
            foreach (var game in chapter.Activities.Where(activity => activity.Kind is "spectrum" or "domino" or "budget" or "concept"))
            {
                var prompt = migrated.Activities.Single(activity => activity.Id == "guided-" + game.Id).Prompt;
                if (game.Kind == "spectrum" && game.Puzzle is { } spectrum)
                {
                    var criterion = chapter.Id == "R065" ? "تعداد شروع بدنهٔ iterator را بشمار." : spectrum.Criterion;
                    Assert.Contains(criterion, prompt);
                    Assert.All(spectrum.Anchors, anchor => Assert.Contains(anchor, prompt));
                }
                else if (game.Kind == "domino" && game.Puzzle is { } domino)
                {
                    Assert.Contains($"آغاز از «{game.Options[domino.Start]}»", prompt);
                    Assert.Contains($"مقصد «{game.Options[domino.Target]}»", prompt);
                }
                else if (game.Kind == "budget") Assert.Contains($"بودجهٔ تمرین {game.Game!.Limit} واحد است.", prompt);
                else Assert.DoesNotContain("در چهار حدس", prompt);
            }
        }
        var observations = Content.Lessons.Single(lesson => lesson.Id == "API011").Activities.Single(activity => activity.Id == "guided-experiment");
        Assert.DoesNotContain("باز کن", observations.Prompt);
        Assert.Contains("مشاهدهٔ مشخص", observations.Prompt);
    }

    [Theory]
    [InlineData("R004", "guided-counterexample", "n=3 — 1", "طبق ادعا: 1.5؛ نتیجهٔ واقعی: 1")]
    [InlineData("R007", "guided-repair", "جایگاه قابل تغییر — >", "تعداد 10: بیست")]
    [InlineData("R014", "guided-mission", "بلیت صندلی ۰ را ثبت کن", "صندلی ۰ را پس از تبدیل موفق ثبت کن")]
    [InlineData("R116", "guided-concept", "شیوهٔ ساخت: تنظیم گام‌به‌گام یک محصول", "Builder")]
    [InlineData("R013", "guided-experiment", "دست‌کم 3 مشاهدهٔ مشخص", "عنوان خالی")]
    [InlineData("R020", "guided-budget", "بودجهٔ تمرین 3 واحد است", "این نمونه 3 واحد هزینه دارد")]
    public void ConvertedExerciseKeepsItsDecisionEvidenceAndWorkedResult(
        string chapter, string activityId, string promptEvidence, string workedResult)
    {
        var activity = Content.Lessons.Single(lesson => lesson.Id == chapter).Activities.Single(item => item.Id == activityId);
        Assert.Contains(promptEvidence, activity.Prompt);
        Assert.Contains(workedResult, activity.Solution);
    }

    [Theory]
    [InlineData("API041", "guided-simulation", "یک 204 و یک 412 دیده شد")]
    [InlineData("API040", "guided-simulation", "ثبت دوم 409 گرفت")]
    [InlineData("R003", "guided-simulation", "points = 5 · saved = 4")]
    [InlineData("R065", "guided-spectrum", "Count و ToArray هر کدام query را یک بار می‌پیمایند")]
    public void WorkedOutcomesAreOnlyShownInTheReference(string chapter, string activityId, string outcome)
    {
        var activity = Content.Lessons.Single(lesson => lesson.Id == chapter).Activities.Single(item => item.Id == activityId);
        Assert.DoesNotContain(outcome, activity.Prompt);
        Assert.Contains(outcome, activity.Solution);
    }

    [Fact]
    public void ReplacedGamesAndArchivedChaptersKeepEarnedExperience()
    {
        var retiredGame = Previous.Lessons.Single(chapter => chapter.Id == "R001").ActivityKey("constraints");
        var archive = Previous.Lessons.First(chapter => chapter.Legacy);
        var archivedActivity = archive.ActivityKey(archive.Activities[0].Id);
        var progress = new Progress();
        progress.Entries[retiredGame] = new() { Complete = true };
        progress.Entries[archivedActivity] = new() { Complete = true };
        Assert.Equal(LearningService.Xp(Previous, progress), LearningService.Xp(Content, progress));
        Assert.True(LearningService.Xp(Content, progress) > 0);
    }
}
