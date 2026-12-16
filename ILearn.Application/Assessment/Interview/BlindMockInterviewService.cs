using ILearn.Application.Curriculum;
using ILearn.Application.Learning;

namespace ILearn.Application.Assessment;

public sealed record InterviewMockCandidate(StudyTopic Topic, int ScenarioIndex, InterviewChallenge Challenge);

/// <summary>Selects blind-mock interview candidates and records standalone or batched mock outcomes.</summary>
internal static class BlindMockInterviewService
{
    public static int SelectReviewScenarioIndex(Lesson lesson, StudyTopicProgress? state)
    {
        var challenges = lesson.JobReady?.AllInterviews ?? [];
        if (challenges.Count <= 1 || state is null || state.InterviewAttempts.Count == 0)
            return 0;

        var passedIndices = state.InterviewAttempts
            .Where(a => a.Passed)
            .Select(a => a.ScenarioIndex)
            .ToHashSet();

        for (var i = 0; i < challenges.Count; i++)
        {
            if (!passedIndices.Contains(i))
                return i;
        }

        return Enumerable.Range(0, challenges.Count)
            .OrderBy(i => state.InterviewAttempts
                .Where(a => a.ScenarioIndex == i)
                .Select(a => (DateOnly?)a.Date)
                .DefaultIfEmpty(DateOnly.MinValue)
                .Max())
            .ThenBy(i => i)
            .First();
    }

    public static void RecordOutcome(
        StudyPlanner planner,
        int defaultPassScore,
        TimeProvider timeProvider,
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        InterviewSimulationRecord record,
        DateTimeOffset? now,
        HashSet<string>? batchFailedTopics,
        bool syncPlan,
        HashSet<string>? topicsWithAnyFailure = null)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var effectiveNow = now ?? timeProvider.GetUtcNow();
        var effectivePass = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : defaultPassScore;

        var challenge = topic.Source.JobReady?.AllInterviews.ElementAtOrDefault(record.ScenarioIndex);
        var metCriteria = record.MetCriteria ?? [];
        var missedCriteria = record.MissedCriteria ?? [];
        var detectedRedFlags = record.DetectedRedFlags ?? [];
        var cleanFollowUps = (record.FollowUpAnswers ?? []).Select(a => (a ?? "").Trim()).ToArray();
        var (checkedIndices, flagIndices) = challenge is not null
            ? OfflineRubricGrader.MapRubricIndices(challenge, metCriteria, detectedRedFlags)
            : ([], []);

        var clampedScore = Math.Clamp(record.Score, 0, 100);
        if (detectedRedFlags.Length > 0)
            clampedScore = Math.Min(clampedScore, Math.Max(0, effectivePass - 6));
        var normalizedPassed = record.Passed && InterviewEvaluationResult.IsPassed(clampedScore, detectedRedFlags, effectivePass);

        var wasPreviouslyMastered = state.EverMastered || state.Mastered;
        var wasWeakRemedial = wasPreviouslyMastered && state.WeakReviewPending;
        var normalizedRecord = record with
        {
            MainAnswer = (record.MainAnswer ?? "").Trim(),
            FollowUpAnswers = cleanFollowUps,
            Score = clampedScore,
            Passed = normalizedPassed
        };
        state.InterviewAttempts.Add(normalizedRecord);

        var routedLessons = Array.Empty<int>();
        var routedLabs = Array.Empty<string>();

        var reviewOptions = StudyScheduleSettings.CreateReviewOptions(progress.Settings);
        var hasSiblingBatchFailure = topicsWithAnyFailure?.Contains(topic.Id) == true;

        if (normalizedPassed && !hasSiblingBatchFailure && (state.Mastered || wasWeakRemedial || wasPreviouslyMastered))
        {
            var isDueReview = state.ReviewOn is { } due && due <= date;
            state.Mastered = true;
            state.EverMastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            state.RemedialLessonResumeIndices.Clear();
            state.RemedialLabIds.Clear();
            state.RemedialReturnToInterview = false;
            state.Stage = StudyStage.Review;
            state.Open = false;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.ActiveLabId = null;
            if (wasWeakRemedial || isDueReview || state.ReviewOn is null)
                SpacedRepetitionScheduler.RecordPass(topic, state, date, wasPreviouslyMastered: true, wasWeakRemedial, reviewOptions, progress);
        }
        else if (!normalizedPassed && wasPreviouslyMastered)
        {
            var mergeRemedials = batchFailedTopics is not null && !batchFailedTopics.Add(topic.Id);
            if (challenge is not null)
                RemedialTargetRouter.PopulateRemedialTargets(topic, progress, state, challenge, missedCriteria, detectedRedFlags, effectiveNow, mergeRemedials);

            state.EverMastered = true;
            state.Mastered = false;
            state.RemedialReturnToInterview = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0;
            state.Open = false;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.ActiveLabId = null;

            if (!mergeRemedials)
            {
                SpacedRepetitionScheduler.RecordLapse(state, date, reviewOptions, scheduleRelearn: true);
                state.WeakSkills = missedCriteria.Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();
            }
            else
            {
                state.WeakSkills = state.WeakSkills.Concat(missedCriteria).Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();
            }

            if (state.RemedialLessonResumeIndices.Count > 0)
            {
                var firstResume = state.RemedialLessonResumeIndices.OrderBy(x => x).First();
                state.Stage = StudyStage.Lesson;
                state.LessonPosition = topic.Source.GetSessionPosition(firstResume);
                state.LessonResumeIndex = firstResume;
            }
            else if (state.RemedialLabIds.Count > 0)
            {
                state.Stage = StudyStage.PracticalLab;
                state.ActiveLabId = RemedialTargetRouter.FirstOrderedLabId(topic.Source, state.RemedialLabIds);
            }
            else
            {
                state.Stage = StudyStage.Review;
            }

            routedLessons = [.. state.RemedialLessonResumeIndices.OrderBy(x => x)];
            routedLabs = [.. state.RemedialLabIds];
        }

        progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
            Guid.NewGuid(),
            topic.Id,
            record.ScenarioIndex,
            AssessmentAttemptMode.BlindMock,
            string.IsNullOrWhiteSpace(record.EvaluationMode) ? "offline-rubric" : record.EvaluationMode,
            normalizedRecord.MainAnswer,
            cleanFollowUps,
            checkedIndices,
            flagIndices,
            clampedScore,
            effectivePass,
            normalizedPassed,
            missedCriteria,
            routedLessons,
            routedLabs,
            effectiveNow,
            StudyDate: date));

        if (syncPlan && progress.Settings is not null)
            planner.SyncDayPlan(progress, date);
    }

    public static int RecordBatch(
        StudyPlanner planner,
        int defaultPassScore,
        TimeProvider timeProvider,
        StudyProgress progress,
        DateOnly date,
        IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results,
        DateTimeOffset? now)
    {
        ArgumentNullException.ThrowIfNull(progress);
        ArgumentNullException.ThrowIfNull(results);
        if (results.Count == 0) return 0;

        var timestamp = now ?? timeProvider.GetUtcNow();
        var effectivePass = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : defaultPassScore;
        var topicsWithAnyFailure = results
            .Where(r => !IsEffectivePass(effectivePass, r.Record))
            .Select(r => r.Topic.Id)
            .ToHashSet(StringComparer.Ordinal);
        var batchFailedTopics = new HashSet<string>(StringComparer.Ordinal);
        // Record passes before failures so a sibling scenario pass on the same chapter never erases a failure's WeakReviewPending;
        // topicsWithAnyFailure prevents a sibling pass from advancing the review interval before a failure halves it.
        foreach (var (topic, rec) in results.OrderBy(r => IsEffectivePass(effectivePass, r.Record) ? 0 : 1))
            RecordOutcome(planner, defaultPassScore, timeProvider, topic, progress, date, rec, timestamp, batchFailedTopics, syncPlan: false, topicsWithAnyFailure);

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return results
            .Select(r => r.Topic.Id)
            .Distinct(StringComparer.Ordinal)
            .Count(id => progress.Topics.GetValueOrDefault(id)?.WeakReviewPending == true);
    }

    public static List<InterviewMockCandidate> SelectCandidates(
        StudyPlanner planner,
        StudyProgress data,
        string courseScope,
        string selectedScope,
        int count)
    {
        var allCore = planner.Catalog
            .Where(t => t.Source.JobReady?.AllInterviews is { Count: > 0 } &&
                        (courseScope == "all-core" || string.Equals(t.Path, courseScope, StringComparison.Ordinal)))
            .ToArray();

        StudyTopic[] filtered = selectedScope switch
        {
            "mastered" => allCore.Where(t => data.Topics.GetValueOrDefault(t.Id)?.Mastered == true).ToArray(),
            "p1" => allCore.Where(t => t.Source.Phase == 1).ToArray(),
            "p2" => allCore.Where(t => t.Source.Phase == 2).ToArray(),
            "p3" => allCore.Where(t => t.Source.Phase == 3).ToArray(),
            "p4" => allCore.Where(t => t.Source.Phase == 4).ToArray(),
            "unlocked" => allCore.Where(t => planner.Unlocked(t, data) || data.Topics.ContainsKey(t.Id)).ToArray(),
            _ => allCore
        };

        if (filtered.Length == 0 && selectedScope == "unlocked")
            filtered = allCore;

        if (filtered.Length == 0)
            return [];

        var shuffled = filtered.OrderBy(_ => Random.Shared.Next()).ToArray();
        var picked = new List<InterviewMockCandidate>();
        foreach (var topic in shuffled)
        {
            if (picked.Count >= count) break;
            var scIdx = SelectReviewScenarioIndex(topic.Source, data.Topics.GetValueOrDefault(topic.Id));
            picked.Add(new(topic, scIdx, topic.Source.JobReady!.AllInterviews[scIdx]));
        }

        if (picked.Count < count)
        {
            foreach (var topic in shuffled)
            {
                var all = topic.Source.JobReady!.AllInterviews;
                for (var idx = 0; idx < all.Count && picked.Count < count; idx++)
                {
                    if (picked.Any(p => p.Topic.Id == topic.Id && p.ScenarioIndex == idx)) continue;
                    picked.Add(new(topic, idx, all[idx]));
                }
            }
        }

        return picked;
    }

    static bool IsEffectivePass(int effectivePass, InterviewSimulationRecord record)
    {
        var redFlags = record.DetectedRedFlags ?? [];
        var clampedScore = Math.Clamp(record.Score, 0, 100);
        if (redFlags.Length > 0)
            clampedScore = Math.Min(clampedScore, Math.Max(0, effectivePass - 6));
        return record.Passed && InterviewEvaluationResult.IsPassed(clampedScore, redFlags, effectivePass);
    }
}
