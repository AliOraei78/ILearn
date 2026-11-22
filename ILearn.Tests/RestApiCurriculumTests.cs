using System.Text.Json;
using ILearn.Application.Learning;

namespace ILearn.Tests;

public sealed class RestApiCurriculumTests
{
    static CurriculumSnapshot Load() => CurriculumFixture.Load();

    [Fact]
    public void EveryRestApiSessionHasItsOwnPracticeAndPlayableChallenge()
    {
        var lessons = Load().Lessons.Where(l => l.Subject == Lesson.RestApiSubject).ToArray();
        Assert.Equal(Enumerable.Range(1, 42).Select(i => $"API{i:000}"), lessons.Select(l => l.Id));
        Assert.Equal(Enumerable.Range(1, 8), lessons.Select(l => l.Phase).Distinct());
        Assert.Equal(new[] { 6, 6, 6, 5, 5, 5, 5, 4 }, lessons.GroupBy(l => l.Phase).Select(group => group.Count()));
        var games = lessons.SelectMany(l => l.Activities).Where(a => !a.IsAi).ToArray();
        Assert.True(games.Select(a => a.Kind).Distinct().Count() >= 15);
        Assert.Equal(games.Length, games.Select(a => a.Prompt).Distinct().Count());
        foreach (var lesson in lessons)
        {
            Assert.Equal(3, lesson.Sessions.Length);
            Assert.Single(lesson.Activities, a => a.Kind == "workshop");
            Assert.Equal(lesson.Sessions.Length, lesson.Activities.Count(a => !a.IsAi));
            foreach (var session in lesson.Sessions)
            {
                Assert.NotNull(session.Practice);
                Assert.Contains("```", session.Text);
                Assert.Single(lesson.Activities, a => !a.IsAi && session.ActivityIds.Contains(a.Id));
            }
        }
    }

    [Fact]
    public void RestApiGamesAndWorkshopsAwardXpOnceAndRestoreWithExistingCSharpProgress()
    {
        var curriculum = Load();
        var lessons = curriculum.Lessons.Where(l => l.Subject == Lesson.RestApiSubject).ToArray();
        var progress = JsonSerializer.Deserialize<Progress>("""{"Lesson":"R002","Entries":{"csharp/R001/workshop":{"Complete":true}},"IntroductionsRead":["csharp/R001"]}""")!;
        Assert.Equal(30, LearningService.Xp(curriculum.Lessons, progress));
        foreach (var lesson in lessons)
        {
            Assert.False(progress.HasStarted(lesson.Id));
            LearningService.Start(progress, lesson.Id);
            foreach (var activity in lesson.Activities)
            {
                var entry = CSharpV2Tests.Solve(activity);
                progress.Entries[lesson.ActivityKey(activity.Id)] = entry;
                if (activity.IsAi)
                    LearningService.Complete(entry);
                else
                {
                    LearningService.Check(activity, entry, entry.Answers, activity.Clues.Length);
                    LearningService.Check(activity, entry, entry.Answers, activity.Clues.Length);
                }
                Assert.True(entry.Complete, $"{lesson.Id}/{activity.Id} · {entry.Feedback}");
            }
        }

        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;
        Assert.All(lessons, lesson => Assert.True(restored.HasStarted(lesson.Id)));
        Assert.True(restored.HasStarted("R001"));
        Assert.Equal(30 + lessons.SelectMany(l => l.Activities).Sum(a => a.Xp), LearningService.Xp(curriculum.Lessons, restored));
        var first = lessons[0];
        restored.Entries[first.ActivityKey(first.Activities[0].Id)].NeedsReview = true;
        Assert.Same(first, LearningService.NextReview(curriculum.Lessons, restored)!.Value.Lesson);
    }
}
