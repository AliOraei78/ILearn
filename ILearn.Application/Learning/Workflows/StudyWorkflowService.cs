using System.Text.Json;
using ILearn.Application.Assessment;
using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

public enum StudySkipTarget { Briefing, Lesson, Lab }

public sealed record StudyLabDraftInput(
    string LabId,
    int CurrentStep,
    string PredictAnswer,
    IReadOnlyList<string> CompletedCheckpoints,
    string ReadmeLogDraft);

public sealed record StudyInterviewInput(
    string MainAnswer,
    string[] FollowUpAnswers,
    int Score,
    string EvaluationMode,
    string Summary,
    string[] MetCriteria,
    string[] MissedCriteria,
    string[] DetectedRedFlags,
    string NextHint,
    int ScenarioIndex,
    int ElapsedSeconds,
    bool CountAsOfficialReview,
    bool ActiveIsTestOut,
    bool IsActiveSessionReview);

public sealed record StudySubmitOutcome(
    StudyAttempt? Attempt,
    StudyExtraRewardResult? ExtraReward,
    bool TodayCompletedNow,
    bool SessionStillOpen,
    StudyStage? ResultingStage);

public sealed record StudyLabCompleteOutcome(
    StudyExtraRewardResult? ExtraReward,
    bool ContinuedInSession,
    bool HasNextStepForTopic,
    bool TodayCompletedNow);

public sealed record StudySkipOutcome(
    bool ContinuedInSession,
    StudyStage? ResultingStage);

public sealed record StudyInterviewOutcome(
    InterviewSimulationRecord Record,
    bool IsOfficialAttempt,
    bool IsTestOutAttempt,
    bool HasUnmetPrerequisites,
    StudyExtraRewardResult? ExtraReward,
    bool TodayCompletedNow,
    ReviewScheduleUpdate? ReviewUpdate = null);

/// <summary>Orchestrates multi-step study session workflows cleanly outside Presentation components.</summary>
public sealed class StudyWorkflowService(
    IAcademyCatalog catalog,
    StudyPlanner planner,
    StudySessionEngine sessions,
    InterviewSimulatorService interviews,
    TimeProvider? timeProvider = null)
{
    readonly TimeProvider timeProvider = timeProvider ?? TimeProvider.System;

    public static StudyProgress CloneStudyProgress(StudyProgress source)
    {
        ArgumentNullException.ThrowIfNull(source);
        return JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(source))
            ?? throw new InvalidOperationException("Failed to clone study progress.");
    }

    public bool PrepareLoadedProgress(
        Progress loaded,
        DateOnly today,
        IReadOnlyList<string> validPaths,
        IReadOnlySet<string> validTopicIds)
    {
        ArgumentNullException.ThrowIfNull(loaded);

        // Restored tabs resume saved drafts without counting idle time as study.
        foreach (var state in loaded.Study.Topics.Values.Where(state => state.ActiveSince is not null))
            StudySessionEngine.Pause(state, state.ActiveSince!.Value);

        foreach (var lesson in catalog.Lessons.Where(l => l.IsModularV4))
            ProgressMigrator.ReconcileModularChapterState(lesson, loaded.Study);

        if (!StudyScheduleSettings.PruneUnknownContent(loaded.Study, validPaths, validTopicIds))
            return false;

        planner.SyncDayPlan(loaded.Study, today);
        return true;
    }

    public void PauseActiveSession(
        StudyProgress data,
        StudyTopic topic,
        DateOnly today,
        DateTimeOffset now,
        StudyLabDraftInput? labDraft,
        string[] answers,
        string[]? interviewDraft)
    {
        var state = data.Topics[topic.Id];
        if (state.Stage == StudyStage.PracticalLab &&
            labDraft is not null &&
            string.Equals(labDraft.LabId, state.ActiveLabId, StringComparison.Ordinal))
        {
            sessions.SaveLabCheckpoint(
                topic,
                data,
                labDraft.LabId,
                labDraft.CurrentStep,
                labDraft.PredictAnswer,
                labDraft.CompletedCheckpoints,
                labDraft.ReadmeLogDraft,
                minutesWorkedToday: 0,
                date: today,
                now: now,
                pauseForToday: false);
        }

        StudySessionEngine.Draft(topic, state, answers);
        if (topic.Source.IsModularV4 &&
            state.Stage is StudyStage.Assessment or StudyStage.Review &&
            interviewDraft is { Length: >= 2 })
        {
            state.Draft = [.. interviewDraft];
        }

        var elapsedBeforePause = StudySessionEngine.Elapsed(state, now);
        var hadMeaningfulWork = elapsedBeforePause >= 30 ||
                                (state.Stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(state.ActiveLabId) &&
                                 StudyPlanner.HasMeaningfulLabProgress(topic, state.ActiveLabId, data)) ||
                                (state.Stage is StudyStage.Assessment or StudyStage.Review &&
                                 (interviewDraft?.Any(s => !string.IsNullOrWhiteSpace(s)) == true ||
                                  state.Draft.Any(s => !string.IsNullOrWhiteSpace(s))));

        var activeStage = state.Stage;
        var activePos = state.LessonPosition;
        var activeLab = state.ActiveLabId;

        StudySessionEngine.Pause(state, now);
        if (!hadMeaningfulWork && topic.Source.IsModularV4 && !state.Mastered)
        {
            var savedOpen = state.Open;
            var savedLabId = state.ActiveLabId;
            state.Open = false;
            state.ActiveLabId = null;
            var canonicalNext = planner.Next(topic, data, today);
            var isCanonicalStep = canonicalNext is not null &&
                canonicalNext.Stage == activeStage &&
                (activeStage != StudyStage.Lesson || canonicalNext.LessonPosition == activePos) &&
                (activeStage != StudyStage.PracticalLab || string.Equals(canonicalNext.LabId, activeLab, StringComparison.Ordinal));
            if (isCanonicalStep)
            {
                state.Open = savedOpen;
                state.ActiveLabId = savedLabId;
            }
            else
            {
                sessions.AdvanceModularStateCursor(topic, data, state, today);
            }
        }

        StudyTracker.SyncDayCompletion(data, planner, today, today, now);
    }

    public StudySubmitOutcome SubmitActiveStep(
        StudyProgress data,
        StudyTopic topic,
        DateOnly today,
        DateTimeOffset now,
        string[] answers)
    {
        var state = data.Topics[topic.Id];
        var submittedStage = state.Stage;
        var wasCompletedBefore = StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;
        var wasRestDay = data.Settings is not null && StudyScheduleSettings.Budget(data, today) == 0;

        StudySessionEngine.Draft(topic, state, answers);
        var result = sessions.Submit(topic, data, today, now);
        var succeededStep = result is null || result.Passed;

        StudyExtraRewardResult? extraReward = null;
        if (succeededStep && (wasCompletedBefore || wasRestDay))
            extraReward = StudyTracker.RecordOfficialExtra(data, planner, today, now, topic, submittedStage);

        if (result is null && topic.Source.IsModularV4 && submittedStage is StudyStage.ChapterBriefing or StudyStage.Lesson)
            TryAutoAdvanceWithinChapter(data, topic, today, now, allowSameChapterLesson: submittedStage == StudyStage.ChapterBriefing);

        StudyTracker.SyncDayCompletion(data, planner, today, today, now);
        var todayCompletedNow = !wasCompletedBefore &&
            StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;
        var current = data.Topics.GetValueOrDefault(topic.Id);
        return new(result, extraReward, todayCompletedNow, current?.Open == true, current?.Stage);
    }

    public StudyLabCompleteOutcome CompletePracticalLab(
        StudyProgress data,
        StudyTopic topic,
        DateOnly today,
        DateTimeOffset now,
        StudyLabDraftInput labDraft)
    {
        var wasCompletedBefore = StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;
        var wasRestDay = data.Settings is not null && StudyScheduleSettings.Budget(data, today) == 0;

        if (data.LabProgress.TryGetValue(labDraft.LabId, out var existing))
        {
            existing.CurrentStep = labDraft.CurrentStep;
            existing.PredictAnswer = labDraft.PredictAnswer;
            existing.CompletedCheckpoints = [.. labDraft.CompletedCheckpoints];
            existing.ReadmeLogDraft = labDraft.ReadmeLogDraft;
        }
        else
        {
            var lab = topic.Source.FindLab(labDraft.LabId);
            data.LabProgress[labDraft.LabId] = new UserLabProgress
            {
                ChapterId = topic.Id,
                LabId = labDraft.LabId,
                Status = LabProgressStatus.InProgress,
                CurrentStep = labDraft.CurrentStep,
                PredictAnswer = labDraft.PredictAnswer,
                CompletedCheckpoints = [.. labDraft.CompletedCheckpoints],
                ReadmeLogDraft = labDraft.ReadmeLogDraft,
                RemainingEstimatedMinutes = lab?.EstimatedMinutes ?? 15,
                StartedAt = now,
                UpdatedAt = now
            };
        }

        sessions.Submit(topic, data, today, now);

        StudyExtraRewardResult? extraReward = null;
        if (wasCompletedBefore || wasRestDay)
            extraReward = StudyTracker.RecordOfficialExtra(data, planner, today, now, topic, StudyStage.PracticalLab);

        StudyTracker.SyncDayCompletion(data, planner, today, today, now);
        var continued = TryAutoAdvanceWithinChapter(data, topic, today, now);
        if (continued)
            StudyTracker.SyncDayCompletion(data, planner, today, today, now);

        var todayCompletedNow = !wasCompletedBefore &&
            StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;
        var hasNextStep = planner.Next(topic, data, today) is not null;
        return new(extraReward, continued, hasNextStep, todayCompletedNow);
    }

    public StudySkipOutcome SkipAndAdvance(
        StudyProgress data,
        StudyTopic topic,
        DateOnly today,
        DateTimeOffset now,
        StudySkipTarget target,
        int lessonPosition = 0,
        string? labId = null,
        bool autoContinue = true)
    {
        switch (target)
        {
            case StudySkipTarget.Briefing:
                sessions.SkipBriefing(topic, data, today);
                break;
            case StudySkipTarget.Lesson:
                sessions.SkipLesson(topic, data, lessonPosition, today);
                break;
            case StudySkipTarget.Lab:
                sessions.SkipLab(topic, data, labId ?? "", today);
                break;
            default:
                throw new ArgumentOutOfRangeException(nameof(target));
        }

        var continued = false;
        var nextAfterSkip = planner.Next(topic, data, today);
        var skipDaily = planner.BuildDailyPlan(data, today);
        if (autoContinue &&
            nextAfterSkip is not null &&
            !skipDaily.IsRestDay &&
            skipDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextAfterSkip.Key))
        {
            sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: false, AllowOutsideActivePaths: true));
            continued = true;
        }

        StudyTracker.SyncDayCompletion(data, planner, today, today, now);
        return new(continued, data.Topics.GetValueOrDefault(topic.Id)?.Stage);
    }

    public StudyInterviewOutcome SubmitInterview(
        StudyProgress data,
        StudyTopic topic,
        DateOnly today,
        DateTimeOffset now,
        StudyInterviewInput input)
    {
        var wasCompletedBefore = StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;
        var wasRestDay = StudyScheduleSettings.Budget(data, today) == 0;

        var topicStateBefore = data.Topics.GetValueOrDefault(topic.Id);
        var isTestOutAttempt = (input.ActiveIsTestOut && topicStateBefore is not { EverMastered: true }) ||
            (!planner.Unlocked(topic, data) &&
             topicStateBefore is not { EverMastered: true } &&
             (topicStateBefore is { RemedialReturnToInterview: true } or { WeakReviewPending: true }));
        var countAsOfficialReview = input.CountAsOfficialReview &&
            (input.IsActiveSessionReview || topicStateBefore is { WeakReviewPending: true } or { RemedialReturnToInterview: true });
        var isOfficialAttempt = InterviewSimulatorService.IsOfficialAttempt(topicStateBefore, input.ScenarioIndex, isTestOutAttempt, countAsOfficialReview);

        var (record, scheduleUpdate) = interviews.SubmitInterviewSimulationWithSchedule(
            topic,
            data,
            today,
            now,
            input.MainAnswer,
            input.FollowUpAnswers,
            input.Score,
            input.EvaluationMode,
            input.Summary,
            input.MetCriteria,
            input.MissedCriteria,
            input.DetectedRedFlags,
            input.NextHint,
            input.ScenarioIndex,
            input.ElapsedSeconds,
            countAsOfficialReview,
            isTestOutAttempt);

        if (data.Topics.TryGetValue(topic.Id, out var topicStateAfterSubmit))
        {
            topicStateAfterSubmit.Draft = [];
            topicStateAfterSubmit.DraftQuestionVersions = [];
        }

        StudyExtraRewardResult? extraReward = null;
        if (isOfficialAttempt)
        {
            if (record.Passed && (wasCompletedBefore || wasRestDay))
            {
                var rewardStage = topicStateBefore?.Stage == StudyStage.Review || countAsOfficialReview ? StudyStage.Review : StudyStage.Assessment;
                extraReward = StudyTracker.RecordOfficialExtra(data, planner, today, now, topic, rewardStage);
            }
            StudyTracker.SyncDayCompletion(data, planner, today, today, now);
        }

        var hasUnmetPrereqs = record.Passed && isTestOutAttempt && interviews.UnmetPrerequisitesForTestOut(topic, data).Count > 0;
        var todayCompletedNow = isOfficialAttempt && record.Passed && !wasCompletedBefore &&
            StudyTracker.DayStatus(data, planner, today, today, now).IsCompleted;

        return new(record, isOfficialAttempt, isTestOutAttempt, hasUnmetPrereqs, extraReward, todayCompletedNow, scheduleUpdate);
    }

    public DateTimeOffset UtcNow() => timeProvider.GetUtcNow();

    bool TryAutoAdvanceWithinChapter(StudyProgress data, StudyTopic topic, DateOnly today, DateTimeOffset now, bool allowSameChapterLesson = false)
    {
        var freshDaily = planner.BuildDailyPlan(data, today);
        var stAfter = data.Topics.GetValueOrDefault(topic.Id);
        var isLockedOrRemedial = stAfter is not null &&
            (!planner.Unlocked(topic, data) || stAfter.RemedialLessonResumeIndices.Count > 0 || stAfter.RemedialLabIds.Count > 0 || stAfter.RemedialReturnToInterview);
        var isOutsideActivePath = data.Settings?.Paths.Contains(topic.Path) != true;
        if (planner.Next(topic, data, today) is not { } nextStep || nextStep.Topic.Id != topic.Id)
            return false;

        var canStart = isLockedOrRemedial ||
            (allowSameChapterLesson && nextStep.Stage == StudyStage.Lesson) ||
            (isOutsideActivePath
                ? !freshDaily.IsRestDay && nextStep.Minutes <= freshDaily.RemainingBudgetMinutes
                : freshDaily.RemainingSteps.Any(s => s.ActionableNow && s.Task.Key == nextStep.Key));
        if (!canStart)
            return false;

        sessions.Start(data, topic, today, now, new StudyStartOptions(AllowOutsideBudget: true, AllowOutsideActivePaths: true));
        return true;
    }
}
