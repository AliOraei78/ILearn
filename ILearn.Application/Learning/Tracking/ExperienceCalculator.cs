using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Calculates total bonus and study experience points across chapters, interviews, and labs.</summary>
public sealed class ExperienceCalculator(IAcademyCatalog? catalog = null)
{
    public static int TotalBonusXp(StudyProgress progress) =>
        progress.Days.Values.Sum(day => day.ExtraPractices.Sum(e => e.Xp));

    public static int TotalStudyXp(StudyProgress progress, IAcademyCatalog? catalog = null)
    {
        var xp = 0;
        foreach (var state in progress.Topics.Values)
        {
            xp += state.GuidedResponses.Count(kv => kv.Value.Checked) * 5;
            if (state.EverMastered || state.Mastered) xp += 25;
            var passedScenarios = state.InterviewAttempts
                .Where(a => a.Passed)
                .Select(a => a.ScenarioIndex)
                .Distinct();
            foreach (var idx in passedScenarios)
                xp += idx == 0 ? 20 : 15;
        }

        foreach (var labProgress in progress.LabProgress.Values)
        {
            if (labProgress.Status != LabProgressStatus.Completed && !labProgress.CompletedOnce) continue;
            var tier = catalog?.Lessons
                .FirstOrDefault(l => string.Equals(l.Id, labProgress.ChapterId, StringComparison.Ordinal))?
                .FindLab(labProgress.LabId)?.LabTier;
            xp += tier == LabTier.CrisisLab ? 25 : 15;
        }

        return xp;
    }

    public static int Xp(Progress progress, IAcademyCatalog? catalog = null) =>
        TotalBonusXp(progress.Study) + TotalStudyXp(progress.Study, catalog);

    public int Calculate(Progress progress) => Xp(progress, catalog);
}
