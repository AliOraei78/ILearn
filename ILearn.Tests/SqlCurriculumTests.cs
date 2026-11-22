using System.Text.Json;
using ILearn.Application.Learning;

namespace ILearn.Tests;

public sealed class SqlCurriculumTests
{
    [Theory]
    [InlineData(Lesson.SqlSubject, "SQL", "000", 36)]
    [InlineData(Lesson.PostgreSqlSubject, "PG", "00", 27)]
    public void DatabaseLessonsPlayAndRestoreInTrainingWithoutEnteringTheCodeRoom(
        string subject, string prefix, string numberFormat, int count)
    {
        var curriculum = CurriculumFixture.Load();
        var lessons = curriculum.Lessons.Where(lesson => lesson.Subject == subject).ToArray();
        var expectedIds = Enumerable.Range(1, count).Select(number => prefix +
            number.ToString(numberFormat, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        Assert.Equal(expectedIds, lessons.Select(lesson => lesson.Id));
        var postgres = subject == Lesson.PostgreSqlSubject;
        int[] phaseSizes = postgres ? [6, 7, 4, 6, 4] : [5, 5, 4, 5, 5, 5, 4, 3];
        Assert.Equal(phaseSizes, lessons.GroupBy(lesson => lesson.Phase).Select(phase => phase.Count()));
        Assert.Equal(postgres ? ["SQL036"] : Array.Empty<string>(), lessons[0].Prerequisites);
        for (var index = 1; index < lessons.Length; index++)
            Assert.Equal([expectedIds[index - 1]], lessons[index].Prerequisites);
        Assert.DoesNotContain(curriculum.CodeExercises, exercise => exercise.LessonId.StartsWith(prefix, StringComparison.Ordinal));
        if (postgres)
        {
            string[] evidenceUnits = ["PG01", "PG14", "PG15", "PG16", "PG18", "PG19", "PG23", "PG27"];
            Assert.All(lessons.Where(lesson => evidenceUnits.Contains(lesson.Id)), lesson =>
                Assert.NotEmpty(lesson.Activities.Single(activity => activity.Kind == "workshop").ReferenceFiles));
        }
        var progress = JsonSerializer.Deserialize<Progress>("""
            {"Lesson":"R002","Entries":{"csharp/R001/workshop":{"Complete":true},"rest-api/API001/workshop":{"Complete":true}}}
            """)!;
        if (postgres)
            progress.Entries["sql-fundamentals/SQL036/workshop"] = new Entry { Complete = true };
        var previousXp = LearningService.Xp(curriculum.Lessons, progress);

        foreach (var lesson in lessons)
        {
            Assert.False(lesson.Legacy);
            Assert.False(progress.HasStarted(lesson.Id));
            Assert.Equal(2, lesson.Sessions.Length);
            Assert.All(lesson.Sessions, session =>
            {
                Assert.NotNull(session.Practice);
                Assert.Contains("```sql", session.Text);
                Assert.Single(lesson.Activities, activity => !activity.IsAi && session.ActivityIds.Contains(activity.Id));
            });
            Assert.Single(lesson.Activities, activity => activity.Kind == "workshop");
            LearningService.Start(progress, lesson.Id);

            foreach (var activity in lesson.Activities)
            {
                var entry = CSharpV2Tests.Solve(activity);
                var key = lesson.ActivityKey(activity.Id);
                Assert.StartsWith(subject + "/", key);
                progress.Entries[key] = entry;
                if (activity.IsAi)
                {
                    Assert.Equal(activity.ReferenceFiles.Count == 0, activity.MatchesReference(activity.SolutionCode));
                    LearningService.Complete(entry);
                }
                else
                {
                    LearningService.Check(activity, entry, entry.Answers, 0);
                    LearningService.Check(activity, entry, entry.Answers, 0);
                }
                Assert.True(entry.Complete, $"{key} · {entry.Feedback}");
            }
        }

        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;
        Assert.All(lessons, lesson => Assert.True(restored.HasStarted(lesson.Id)));
        Assert.True(restored.HasStarted("R001"));
        Assert.True(restored.HasStarted("API001"));
        if (postgres)
            Assert.True(restored.HasStarted("SQL036"));
        Assert.Equal(previousXp + lessons.SelectMany(lesson => lesson.Activities).Sum(activity => activity.Xp),
            LearningService.Xp(curriculum.Lessons, restored));
        var first = lessons[0];
        restored.Entries[first.ActivityKey(first.Activities[0].Id)].NeedsReview = true;
        Assert.Same(first, LearningService.NextReview(curriculum.Lessons, restored)!.Value.Lesson);
    }
}
