using ILearn.Application.Academy;

namespace ILearn.Application.Progression;

public static class LearningService
{
    public static int Xp(Progress progress, IAcademyCatalog? catalog = null) =>
        StudyTracker.TotalBonusXp(progress.Study) +
        StudyTracker.TotalStudyXp(progress.Study, catalog);
}

public sealed class ExperienceCalculator(IAcademyCatalog? catalog = null)
{
    public int Calculate(Progress progress) => LearningService.Xp(progress, catalog);
}
