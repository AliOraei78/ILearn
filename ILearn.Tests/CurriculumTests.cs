using System.Text.Json;

namespace ILearn.Tests;

public class CurriculumTests
{
    [Fact]
    public void AChapterWithoutTeachingSessionsIsRejected()
    {
        var curriculum = CurriculumFixture.Load();
        var broken = curriculum.Lessons.Select(l => l.Id == "R001"
            ? new Lesson { Id = l.Id, CourseId = l.CourseId, Title = l.Title, Activities = l.Activities, Sessions = [] }
            : l).ToArray();

        Assert.Throws<InvalidDataException>(() => (curriculum with { Lessons = broken }).Validate());
    }

    [Fact]
    public void CircularPrerequisitesAreRejected()
    {
        var curriculum = CurriculumFixture.Load();
        var broken = curriculum.Lessons.Select(l => l.Id == "R001"
            ? new Lesson
            {
                Id = l.Id,
                CourseId = l.CourseId,
                Phase = l.Phase,
                PhaseTitle = l.PhaseTitle,
                Title = l.Title,
                Objective = l.Objective,
                Summary = l.Summary,
                Example = l.Example,
                ExampleOutput = l.ExampleOutput,
                Prerequisites = ["R002"],
                Sessions = l.Sessions,
                Activities = l.Activities
            }
            : l).ToArray();

        Assert.Throws<InvalidDataException>(() => (curriculum with { Lessons = broken }).Validate());
    }

    [Fact]
    public void SparseSessionResumeIndicesMapBidirectionally()
    {
        var sql1 = CurriculumFixture.Load().Lessons.Single(l => l.Id == "SQL001");
        Assert.Equal(0, sql1.GetSessionResumeIndex(0));
        Assert.Equal(2, sql1.GetSessionResumeIndex(1));
        Assert.Equal(0, sql1.GetSessionPosition(0));
        Assert.Equal(1, sql1.GetSessionPosition(2));
        Assert.Equal(1, sql1.GetSessionPosition(99));
    }

    [Fact]
    public void CurriculumPackWriteAndReadPreserveAllEntitiesAndDerivedCodeSubjects()
    {
        var original = CurriculumFixture.Load();
        using var buffer = new MemoryStream();
        original.WritePack(buffer);
        var restored = CurriculumSnapshot.ReadPack(buffer.ToArray());

        Assert.Equal(original.Courses.Select(c => c.Id), restored.Courses.Select(c => c.Id));
        Assert.Equal(original.Lessons.Select(l => l.Id), restored.Lessons.Select(l => l.Id));
        Assert.Equal(original.CodeSubjects.Select(s => s.Id), restored.CodeSubjects.Select(s => s.Id));
        Assert.Equal(original.CodeTemplates.Select(t => t.Id), restored.CodeTemplates.Select(t => t.Id));
        Assert.Equal(original.CodeExercises.Select(e => e.Key), restored.CodeExercises.Select(e => e.Key));
        Assert.Equal(original.Interviews.Select(i => i.Id), restored.Interviews.Select(i => i.Id));
        Assert.Equal(original.StudyAssessments.Keys.Order(), restored.StudyAssessments.Keys.Order());
        Assert.Equal(original.RetiredActivityXp, restored.RetiredActivityXp);
    }

    [Fact]
    public void FreshProgressStartsAtOneAndExistingProgressRetainsItsChapter()
    {
        Assert.Equal("R001", new Progress().Lesson);
        var old = JsonSerializer.Deserialize<Progress>("""{"Lesson":"S08","Position":4,"Entries":{"csharp/S08/assessment":{"Complete":true}},"IntroductionsRead":["csharp/S05"]}""")!;
        Assert.Equal("S08", old.Lesson);
        Assert.Equal(4, old.Position);
        Assert.True(old.HasStarted("S08"));
        Assert.True(old.HasStarted("S05"));
        Assert.Empty(old.IntroductionSessions);
        var content = CurriculumFixture.Load();
        Assert.Equal(10, LearningService.Xp(content, old));
    }

    [Fact]
    public void SavingATeachingSessionDoesNotStartTheChallenges()
    {
        var progress = new Progress();
        progress.IntroductionSessions["R001"] = 2;

        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;

        Assert.Equal(2, restored.IntroductionSessions["R001"]);
        Assert.False(restored.HasStarted("R001"));
    }
}
