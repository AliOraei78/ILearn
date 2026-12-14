using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Handles practical lab checkpoints, reopening, completion, and explicit lab skipping.</summary>
internal static class PracticalLabProgressService
{
    static readonly string[] DefaultLabCheckpoints = ["predict", "run", "investigate", "modify", "make"];

    public static UserLabProgress Reopen(StudyTopic topic, string labId, UserLabProgress existing, DateTimeOffset now)
    {
        var baseline = topic.Source.FindLab(labId)?.EstimatedMinutes is > 0 and var m ? m : 15;
        var reopenMinutes = existing.Status == LabProgressStatus.Skipped && existing.RemainingEstimatedMinutes > 0
            ? Math.Min(baseline, existing.RemainingEstimatedMinutes)
            : baseline;
        return BuildRecord(
            existing.ChapterId,
            existing.LabId,
            LabProgressStatus.InProgress,
            existing.CurrentStep,
            existing.PredictAnswer,
            existing.CompletedCheckpoints,
            existing.SpentSeconds,
            reopenMinutes,
            existing.ReadmeLogDraft,
            existing.StartedAt,
            existing.CompletedAt,
            now,
            existing.CompletedOnce || existing.Status == LabProgressStatus.Completed);
    }

    public static UserLabProgress SaveCheckpoint(
        StudyPlanner planner,
        StudyTopic topic,
        StudyProgress progress,
        string labId,
        int currentStep,
        string? predictAnswer,
        IReadOnlyList<string>? completedCheckpoints,
        string? readmeLogDraft,
        int minutesWorkedToday,
        DateOnly effectiveDate,
        DateTimeOffset effectiveNow,
        bool pauseForToday)
    {
        var lab = topic.Source.FindLab(labId)
            ?? throw new InvalidOperationException("آزمایشگاه انتخاب‌شده یافت نشد.");

        progress.LabProgress.TryGetValue(labId, out var existing);
        var baselineMinutes = lab.EstimatedMinutes > 0 ? lab.EstimatedMinutes : 15;
        var currentRemaining = existing is not null &&
                               existing.Status == LabProgressStatus.InProgress &&
                               existing.RemainingEstimatedMinutes >= 0 &&
                               (existing.RemainingEstimatedMinutes > 0 || existing.SpentSeconds > 0 || existing.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(existing.PredictAnswer) || !string.IsNullOrWhiteSpace(existing.ReadmeLogDraft) || existing.StartedAt is not null)
            ? Math.Min(baselineMinutes, existing.RemainingEstimatedMinutes)
            : baselineMinutes;

        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new() { Stage = StudyStage.PracticalLab, ActiveLabId = labId };

        var elapsedSec = pauseForToday && state.ActiveSince is not null ? StudySessionEngine.Elapsed(state, effectiveNow) : 0;
        var hasMeaningfulTime = pauseForToday && (minutesWorkedToday > 0 || elapsedSec >= 30);
        if (pauseForToday && minutesWorkedToday <= 0 && elapsedSec >= 30)
            minutesWorkedToday = Math.Max(1, (int)Math.Round(elapsedSec / 60.0));

        var credited = hasMeaningfulTime && currentRemaining > 0
            ? Math.Clamp(minutesWorkedToday, 1, currentRemaining)
            : 0;
        var newRemaining = Math.Max(0, currentRemaining - credited);

        var preserveCompleted = existing?.Status == LabProgressStatus.Completed && !state.RemedialLabIds.Contains(labId);
        var completedOnce = preserveCompleted || existing?.CompletedOnce == true;
        var cleanPredict = predictAnswer ?? existing?.PredictAnswer ?? "";
        var cleanCheckpoints = completedCheckpoints ?? existing?.CompletedCheckpoints ?? [];
        var cleanReadme = readmeLogDraft ?? existing?.ReadmeLogDraft ?? "";
        var totalSpent = (existing?.SpentSeconds ?? 0) + (pauseForToday ? elapsedSec : 0);
        var hasAnyProgress = preserveCompleted ||
                             existing?.Status == LabProgressStatus.InProgress ||
                             credited > 0 ||
                             totalSpent >= 30 ||
                             !string.IsNullOrWhiteSpace(cleanPredict) ||
                             cleanCheckpoints.Count > 0 ||
                             !string.IsNullOrWhiteSpace(cleanReadme);

        var updated = BuildRecord(
            topic.Id,
            labId,
            preserveCompleted
                ? LabProgressStatus.Completed
                : hasAnyProgress ? LabProgressStatus.InProgress : LabProgressStatus.NotStarted,
            Math.Max(0, currentStep),
            cleanPredict,
            cleanCheckpoints,
            totalSpent,
            preserveCompleted ? 0 : newRemaining,
            cleanReadme,
            hasAnyProgress ? (existing?.StartedAt ?? effectiveNow) : existing?.StartedAt,
            preserveCompleted ? (existing!.CompletedAt ?? effectiveNow) : existing?.CompletedAt,
            effectiveNow,
            completedOnce);

        if (hasAnyProgress)
            progress.LabProgress[labId] = updated;

        var countsTowardDailyBudget = !state.RemedialLabIds.Contains(labId) &&
            !ProgressMigrator.IsLabSuggestedOptional(topic.Source, progress, labId)
            ? true
            : state.RemedialLabIds.Contains(labId);

        if (pauseForToday && state.Open && state.Stage == StudyStage.PracticalLab && state.ActiveLabId == labId)
        {
            if (credited > 0 && !preserveCompleted)
            {
                state.Sessions.Add(new StudySession(
                    StudyStage.PracticalLab,
                    state.ActiveOn ?? effectiveDate,
                    Completed: false,
                    elapsedSec,
                    state.Help,
                    0,
                    null,
                    LabId: labId,
                    CreditedMinutes: credited,
                    CountsTowardDailyBudget: countsTowardDailyBudget));
            }
            state.Help = 0;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.Open = false;
            if (state.Mastered && !state.WeakReviewPending)
            {
                state.Stage = StudyStage.Review;
                state.ActiveLabId = null;
            }
            else if (!hasAnyProgress && topic.Source.IsModularV4)
            {
                ChapterSkipService.AdvanceModularStateCursor(planner, topic, progress, state, effectiveDate);
            }
        }

        if (pauseForToday && progress.Settings is not null)
            planner.SyncDayPlan(progress, effectiveDate);

        return updated;
    }

    public static void SkipLab(
        StudyPlanner planner,
        StudyTopic topic,
        StudyProgress progress,
        string labId,
        DateOnly date,
        DateTimeOffset now)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.SkippedLabIds.Add(labId);
        state.RemedialLabIds.Remove(labId);

        progress.LabProgress.TryGetValue(labId, out var existing);
        progress.LabProgress[labId] = BuildRecord(
            topic.Id,
            labId,
            LabProgressStatus.Skipped,
            existing?.CurrentStep ?? 0,
            existing?.PredictAnswer ?? "",
            existing?.CompletedCheckpoints ?? [],
            existing?.SpentSeconds ?? 0,
            0,
            existing?.ReadmeLogDraft ?? "",
            existing?.StartedAt ?? now,
            now,
            now,
            existing?.CompletedOnce == true);

        ChapterSkipService.CloseOpenWithoutCompletion(state);
        ChapterSkipService.AdvanceModularStateCursor(planner, topic, progress, state, date);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public static void CompleteLab(
        StudyPlanner planner,
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        DateOnly date,
        DateTimeOffset now)
    {
        var labId = state.ActiveLabId ?? topic.Source.OrderedPracticalLabs().FirstOrDefault()?.Id;
        var isOptionalSuggestedLab = !string.IsNullOrWhiteSpace(labId) &&
            !state.RemedialLabIds.Contains(labId) &&
            ProgressMigrator.IsLabSuggestedOptional(topic.Source, progress, labId);
        var creditedMinutes = 0;
        if (!string.IsNullOrWhiteSpace(labId))
        {
            var lab = topic.Source.FindLab(labId);
            progress.LabProgress.TryGetValue(labId, out var existing);
            var hadSavedProgress = existing is { Status: LabProgressStatus.InProgress, RemainingEstimatedMinutes: 0 } &&
                (existing.SpentSeconds > 0 || existing.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(existing.PredictAnswer) || !string.IsNullOrWhiteSpace(existing.ReadmeLogDraft) || existing.StartedAt is not null);
            creditedMinutes = existing?.RemainingEstimatedMinutes > 0
                ? existing.RemainingEstimatedMinutes
                : hadSavedProgress
                    ? 1
                    : lab?.EstimatedMinutes > 0 ? lab.EstimatedMinutes : 15;

            progress.LabProgress[labId] = BuildRecord(
                topic.Id,
                labId,
                LabProgressStatus.Completed,
                existing?.CurrentStep ?? 0,
                existing?.PredictAnswer ?? "",
                existing?.CompletedCheckpoints is { Count: > 0 } cp ? cp : DefaultLabCheckpoints,
                (existing?.SpentSeconds ?? 0) + StudySessionEngine.Elapsed(state, now),
                0,
                existing?.ReadmeLogDraft ?? "",
                existing?.StartedAt ?? now,
                existing?.CompletedAt ?? now,
                now,
                completedOnce: true);

            state.RemedialLabIds.Remove(labId);
        }

        StudySessionEngine.Finish(state, date, now, state.Mastered ? StudyStage.Review : StudyStage.PracticalLab, labId, creditedMinutes, countsTowardDailyBudget: !isOptionalSuggestedLab);
        if (!state.Mastered)
            ChapterSkipService.AdvanceModularStateCursor(planner, topic, progress, state, date);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    static UserLabProgress BuildRecord(
        string chapterId,
        string labId,
        LabProgressStatus status,
        int currentStep,
        string predictAnswer,
        IEnumerable<string> completedCheckpoints,
        int spentSeconds,
        int remainingEstimatedMinutes,
        string readmeLogDraft,
        DateTimeOffset? startedAt,
        DateTimeOffset? completedAt,
        DateTimeOffset updatedAt,
        bool completedOnce) => new()
    {
        ChapterId = chapterId,
        LabId = labId,
        Status = status,
        CurrentStep = currentStep,
        PredictAnswer = predictAnswer,
        CompletedCheckpoints = [.. completedCheckpoints],
        SpentSeconds = spentSeconds,
        RemainingEstimatedMinutes = remainingEstimatedMinutes,
        ReadmeLogDraft = readmeLogDraft,
        StartedAt = startedAt,
        CompletedAt = completedAt,
        UpdatedAt = updatedAt,
        CompletedOnce = completedOnce
    };
}
