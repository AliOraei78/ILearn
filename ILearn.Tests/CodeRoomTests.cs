using System.Text.Json;

namespace ILearn.Tests;

public sealed class CodeRoomTests
{
    static CurriculumSnapshot Load() => CurriculumFixture.Load();

    [Fact]
    public void AllTemplatesHaveAuthoredExercisesAndEveryChapterWorkshopIsExposed()
    {
        var curriculum = Load();
        Assert.NotEmpty(curriculum.CodeSubjects);
        Assert.Equal(curriculum.CodeTemplates.Select(template => template.Id).Order(), curriculum.CodeExercises.Select(exercise => exercise.Template).Distinct().Order());
        Assert.Equal(curriculum.CodeExercises.Count, curriculum.CodeExercises.Select(exercise => exercise.Key).Distinct().Count());
        var subjects = curriculum.CodeExercises.Select(exercise => exercise.Subject).Distinct().ToHashSet();
        Assert.Contains(Lesson.CSharpSubject, subjects);
        Assert.Contains(Lesson.GitSubject, subjects);
        Assert.Contains(Lesson.RestApiSubject, subjects);
        Assert.Contains(Lesson.SqlSubject, subjects);
        Assert.Contains(Lesson.PostgreSqlSubject, subjects);
        Assert.Contains(Lesson.SqlServerSubject, subjects);
        Assert.Contains(Lesson.EfCoreSubject, subjects);
        Assert.Contains(Lesson.DapperSubject, subjects);
        Assert.Contains(Lesson.AuthSecuritySubject, subjects);
        Assert.Contains(Lesson.DockerSubject, subjects);
        Assert.Contains(Lesson.DiTestingTddSubject, subjects);
        Assert.Contains(Lesson.ArchitecturePatternsSubject, subjects);
        Assert.Contains("redis", subjects);

        var coreSubjects = curriculum.Courses.Where(c => c.IsCore).Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        foreach (var lesson in curriculum.Lessons.Where(l => !coreSubjects.Contains(l.Subject)))
        {
            var practice = Assert.Single(curriculum.CodeExercises,
                exercise => exercise.Subject == lesson.Subject && exercise.LessonId == lesson.Id && exercise.Activity.Id == "workshop");
            Assert.Same(lesson.Activities.Single(activity => activity.Id == "workshop"), practice.Activity);
            Assert.Equal(string.IsNullOrWhiteSpace(practice.Activity.CodeRoomTemplate) ? "implement" : practice.Activity.CodeRoomTemplate, practice.Template);
            foreach (var stage in lesson.Activities.Where(activity => activity.Kind == "workshop"))
                Assert.Contains(curriculum.CodeExercises, exercise => ReferenceEquals(exercise.Activity, stage));
        }

        Assert.All(curriculum.CodeExercises, exercise =>
        {
            Assert.NotEmpty(exercise.Activity.Prompt);
            Assert.NotEmpty(exercise.Activity.Explanation);
            Assert.NotEmpty(exercise.Activity.Solution);
            Assert.Contains(curriculum.CodeTemplates, template => template.Id == exercise.Template);
            Assert.Contains(curriculum.CodeSubjects, subject => subject.Id == exercise.Subject);
        });
    }

    [Fact]
    public void RoomProgressAndXpStaySeparateFromTrainingAndSurviveSerialization()
    {
        var curriculum = Load();
        var calc = new ExperienceCalculator(curriculum, curriculum);
        var practice = curriculum.CodeExercises.First(exercise => exercise.LessonId == "R001");
        var progress = new Progress { Lesson = "R002", Position = 2, CodeRoomExercise = practice.Key };
        progress.Entries[practice.Key] = new Entry { Complete = true, Draft = "saved code", Source = "بررسی مدل" };

        Assert.Equal(practice.Xp, calc.Calculate(progress));
        Assert.False(progress.HasStarted(practice.LessonId));
        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;
        Assert.Equal("R002", restored.Lesson);
        Assert.Equal(2, restored.Position);
        Assert.Equal(practice.Key, restored.CodeRoomExercise);
        Assert.Equal("saved code", restored.Entries[practice.Key].Draft);
        Assert.Equal(practice.Xp, calc.Calculate(restored));

        restored.Entries[$"csharp/{practice.LessonId}/{practice.Activity.Id}"] = new Entry { Complete = true };
        Assert.Equal(practice.Xp + practice.Activity.Xp, calc.Calculate(restored));
    }

    [Fact]
    public void OldSaveHasNoRoomSelectionOrUnexpectedXp()
    {
        var curriculum = Load();
        var calc = new ExperienceCalculator(curriculum, curriculum);
        var progress = JsonSerializer.Deserialize<Progress>("""{"Lesson":"R002","Position":1,"Entries":{"csharp/R001/workshop":{"Complete":true}}}""")!;
        Assert.Empty(progress.CodeRoomExercise);
        Assert.Equal(30, calc.Calculate(progress));
    }
}
