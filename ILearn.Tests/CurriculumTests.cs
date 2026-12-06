using System.Text.Json;

namespace ILearn.Tests;

public class CurriculumTests
{
    [Fact]
    public void AChapterWithoutTeachingSessionsIsRejected()
    {
        var curriculum = CurriculumFixture.Load();
        var broken = curriculum.Lessons.Select(l => l.Id == "CSJ00"
            ? new Lesson { Id = l.Id, CourseId = l.CourseId, Title = l.Title, Activities = l.Activities, Sessions = [] }
            : l).ToArray();

        Assert.Throws<InvalidDataException>(() => (curriculum with { Lessons = broken }).Validate());
    }

    [Fact]
    public void CircularPrerequisitesAreRejected()
    {
        var curriculum = CurriculumFixture.Load();
        var broken = curriculum.Lessons.Select(l => l.Id == "CSJ00"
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
                Prerequisites = ["CSJ01"],
                Sessions = l.Sessions,
                Activities = l.Activities
            }
            : l).ToArray();

        Assert.Throws<InvalidDataException>(() => (curriculum with { Lessons = broken }).Validate());
    }

    [Fact]
    public void SparseSessionResumeIndicesMapBidirectionally()
    {
        var csj00 = CurriculumFixture.Load().Lessons.Single(l => l.Id == "CSJ00");
        Assert.Equal(0, csj00.GetSessionResumeIndex(0));
        Assert.Equal(2, csj00.GetSessionResumeIndex(1));
        Assert.Equal(3, csj00.GetSessionResumeIndex(2));
        Assert.Equal(0, csj00.GetSessionPosition(0));
        Assert.Equal(1, csj00.GetSessionPosition(2));
        Assert.Equal(2, csj00.GetSessionPosition(99));
    }

    [Fact]
    public void CurriculumPackWriteAndReadPreserveAllEntities()
    {
        var original = CurriculumFixture.Load();
        using var buffer = new MemoryStream();
        original.WritePack(buffer);
        var restored = CurriculumSnapshot.ReadPack(buffer.ToArray());

        Assert.Equal(original.Courses.Select(c => c.Id), restored.Courses.Select(c => c.Id));
        Assert.Equal(original.Lessons.Select(l => l.Id), restored.Lessons.Select(l => l.Id));
        Assert.Equal(original.StudyAssessments.Keys.Order(), restored.StudyAssessments.Keys.Order());
    }

    [Fact]
    public void ProgressRoundTripPreservesStudyProgressAndCalculableXp()
    {
        var progress = new Progress();
        progress.Study.Topics["CSJ00"] = new() { Mastered = true };

        var restored = JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!;

        Assert.Equal(25, new ExperienceCalculator().Calculate(restored));
        Assert.Equal(25, LearningService.Xp(restored));
    }
}
