using ILearn.Application.Academy;

namespace ILearn.Application.Progression;

public static class LearningService
{
    public static int Xp(Progress progress) =>
        StudyTracker.TotalBonusXp(progress.Study) +
        StudyTracker.TotalStudyXp(progress.Study);
}

public sealed class ExperienceCalculator
{
    public int Calculate(Progress progress) => LearningService.Xp(progress);
}
