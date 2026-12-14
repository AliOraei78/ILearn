namespace ILearn.Tests;

public sealed class AssessmentModuleUnitTests
{
    static readonly CurriculumSnapshot Snapshot = CurriculumSnapshot.ReadPack(
        File.ReadAllBytes(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
    static readonly Lesson ModularLesson = Snapshot.Lessons.First(l => l.JobReady?.Interview is not null && l.PracticalLabs.Length > 0);
    static readonly IReadOnlyList<StudyTopic> Catalog = StudyCatalog.FromCurriculum(Snapshot);
    static readonly DateTimeOffset Now = new(2026, 11, 20, 10, 0, 0, TimeSpan.Zero);

    [Fact]
    public void OfflineRubricGraderComputesWeightsRedFlagCapsAndPersianDigits()
    {
        var rubric = new[]
        {
            new InterviewRubricItem("توضیح چرخه عمر سرویس", 60, RedFlagHint: "استفاده از Singleton برای DbContext", LinkedLessonResumeIndex: 0),
            new InterviewRubricItem("مدیریت خطا و لاگ", 40, RedFlagHint: "بلعیدن Exception بدون ثبت")
        };
        var challenge = new InterviewChallenge("سناریوی DI", "تفاوت طول عمر سرویس‌ها چیست؟", "", ["چرا؟"], "مدل پاسخ", rubric);

        var pass = OfflineRubricGrader.Grade(
            challenge,
            [true, true],
            [false, false],
            isPrimaryScenario: true,
            repeatFoundationPractice: false,
            passScore: 70);
        Assert.Equal(100, pass.Score);
        Assert.Empty(pass.MissedCriteria);
        Assert.Empty(pass.TriggeredRedFlags);
        Assert.DoesNotMatch("[0-9]", pass.Summary);

        var flagged = OfflineRubricGrader.Grade(
            challenge,
            [true, true],
            [true, false],
            isPrimaryScenario: true,
            repeatFoundationPractice: false,
            passScore: 70);
        Assert.True(flagged.Score <= 64);
        Assert.Equal(["استفاده از Singleton برای DbContext"], flagged.TriggeredRedFlags);
        Assert.Contains("دام مصاحبه", flagged.Summary);
        Assert.DoesNotMatch("[0-9]", flagged.Summary);
    }

    [Fact]
    public void RemedialTargetRouterMapsMissedCriteriaAndFlagsToValidLessonsAndLabs()
    {
        var topic = Catalog.Single(t => t.Id == ModularLesson.Id);
        var lab = ModularLesson.PracticalLabs[0];
        var activeLessonResumeIdx = ModularLesson.GetSessionResumeIndex(0);
        var challenge = new InterviewChallenge(
            "سناریو",
            "پرسش",
            "",
            [],
            "پاسخ",
            [
                new("معیار درس اول", 50, RedFlagHint: "اشتباه رایج درس", LinkedLessonResumeIndex: activeLessonResumeIdx),
                new("معیار آزمایشگاه", 50, RedFlagHint: "نبود تست آزمایشگاه", LinkedLabId: lab.Id)
            ]);

        var progress = new StudyProgress();
        var state = new StudyTopicProgress();
        progress.Topics[topic.Id] = state;

        RemedialTargetRouter.PopulateRemedialTargets(
            topic,
            progress,
            state,
            challenge,
            missedCriteria: ["معیار درس اول"],
            detectedRedFlags: ["نبود تست آزمایشگاه"],
            now: Now);

        Assert.Contains(activeLessonResumeIdx, state.RemedialLessonResumeIndices);
        Assert.Contains(lab.Id, state.RemedialLabIds);
    }
}
