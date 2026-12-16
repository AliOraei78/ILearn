using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Orders eligible unlocked and due-review study tasks by learner priority and active progress.</summary>
internal static class CandidatePrioritizer
{
    public static IReadOnlyList<StudyTask> OrderCandidates(
        IReadOnlyList<StudyTopic> catalog,
        IReadOnlyDictionary<string, int> catalogOrder,
        PrerequisiteGraph graph,
        StudyProgress progress,
        DateOnly date,
        double suggestedMaximumMultiplier)
    {
        if (progress.Settings is not { } settings) return [];

        return settings.Paths.SelectMany((path, pathOrder) =>
                catalog.Where(topic => topic.Path == path)
                    .Select(topic => (Topic: topic, PathOrder: pathOrder)))
            .Where(item => graph.Unlocked(item.Topic, progress) ||
                           progress.Topics.GetValueOrDefault(item.Topic.Id) is { Mastered: true } or { WeakReviewPending: true })
            .Select(item => ModularStepSequencer.Next(item.Topic, progress, date, suggestedMaximumMultiplier) is { } task
                ? (Task: task, item.PathOrder)
                : ((StudyTask Task, int PathOrder)?)null)
            .Where(item => item is not null)
            .Select(item => item!.Value)
            .OrderBy(item => ComputeSortKey(item.Task, item.PathOrder, catalogOrder, progress))
            .Select(item => item.Task)
            .ToArray();
    }

    static (int Bucket, int ReviewSubBucket, int DueDayNumber, int PathOrder, int WithinPath, int CatalogOrder) ComputeSortKey(
        StudyTask task,
        int pathOrder,
        IReadOnlyDictionary<string, int> catalogOrder,
        StudyProgress progress)
    {
        var st = progress.Topics.GetValueOrDefault(task.Topic.Id);
        var orderIdx = catalogOrder.GetValueOrDefault(task.Topic.Id, int.MaxValue);
        if (st?.Open == true) return (0, 0, 0, pathOrder, 0, orderIdx);
        if (task.Stage is StudyStage.Review or StudyStage.Recovery)
        {
            var isWeak = st?.WeakReviewPending == true || task.Stage == StudyStage.Recovery;
            var dueDay = st?.ReviewOn?.DayNumber ?? int.MaxValue;
            return (1, isWeak ? 0 : 1, dueDay, pathOrder, 0, orderIdx);
        }
        var hasActiveWork = st is { BriefingCompleted: true } or { SkippedBriefing: true } or { RemedialReturnToInterview: true }
            || st?.RemedialLessonResumeIndices.Count > 0
            || st?.RemedialLabIds.Count > 0
            || st?.SkippedLessonResumeIndices.Count > 0
            || st?.SkippedLabIds.Count > 0
            || st?.Sessions.Any(s => s.Completed || s.CreditedMinutes > 0) == true
            || (task.Stage == StudyStage.PracticalLab && ModularStepSequencer.HasMeaningfulLabProgress(task.Topic, task.LabId, progress));
        var withinPath = hasActiveWork ? 0 : 1;
        return (2, 0, 0, pathOrder, withinPath, orderIdx);
    }
}
