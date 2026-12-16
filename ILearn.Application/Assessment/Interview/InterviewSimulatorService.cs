using ILearn.Application.Curriculum;
using ILearn.Application.Learning;

namespace ILearn.Application.Assessment;

/// <summary>Application facade coordinating official interview evaluations, rubric grading, remedial routing, test-outs, and blind mocks.</summary>
public sealed class InterviewSimulatorService(
    StudyPlanner planner,
    int passScore = InterviewEvaluationResult.DefaultPassScore,
    TimeProvider? timeProvider = null)
{
    readonly TimeProvider timeProvider = timeProvider ?? TimeProvider.System;

    public int PassScore { get; } = passScore;

    public bool IsPassed(int score, string[] detectedRedFlags, StudySettings? settings = null) =>
        InterviewEvaluationResult.IsPassed(score, detectedRedFlags,
            settings is not null ? StudyScheduleSettings.EffectivePassThreshold(settings) : PassScore);

    public IReadOnlyList<StudyTopic> UnmetPrerequisitesForTestOut(StudyTopic topic, StudyProgress progress) =>
        planner.Graph.AllUnmetPrerequisites(topic, progress);

    public int ApplyTestOutPrerequisiteSkip(StudyTopic topic, StudyProgress progress, DateOnly date) =>
        TestOutService.ApplyPrerequisiteSkip(planner, topic, progress, date);

    public static int SelectReviewScenarioIndex(Lesson lesson, StudyTopicProgress? state) =>
        BlindMockInterviewService.SelectReviewScenarioIndex(lesson, state);

    public static bool IsOfficialAttempt(
        StudyTopicProgress? state,
        int scenarioIndex,
        bool isTestOut,
        bool countAsOfficialReview) =>
        scenarioIndex == 0 ||
        isTestOut ||
        (countAsOfficialReview && state is { Stage: StudyStage.Review } or { WeakReviewPending: true } or { RemedialReturnToInterview: true });

    public static bool CanJumpToInterviewSimulator(Lesson lesson, StudyTopicProgress? state, bool testOut = false) =>
        TestOutService.CanJumpToInterviewSimulator(lesson, state, testOut);

    public void JumpToInterviewSimulator(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        bool testOut = false) =>
        TestOutService.JumpToInterviewSimulator(planner, topic, progress, date, now, testOut);

    public static (int Score, string[] MetCriteria, string[] MissedCriteria, string[] TriggeredRedFlags, string Summary, string NextHint) GradeOfflineRubric(
        InterviewChallenge challenge,
        bool[] metMask,
        bool[] redFlagMask,
        bool isPrimaryScenario = true,
        bool repeatFoundationPractice = false,
        int passScore = InterviewEvaluationResult.DefaultPassScore) =>
        OfflineRubricGrader.Grade(challenge, metMask, redFlagMask, isPrimaryScenario, repeatFoundationPractice, passScore);

    public InterviewSimulationRecord SubmitInterviewSimulation(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        string mainAnswer,
        string[] followUpAnswers,
        int score,
        string evaluationMode,
        string summary,
        string[] metCriteria,
        string[] missedCriteria,
        string[] detectedRedFlags,
        string nextHint,
        int scenarioIndex = 0,
        int elapsedSeconds = 0,
        bool countAsOfficialReview = false,
        bool isTestOut = false) =>
        SubmitInterviewSimulationWithSchedule(
            topic, progress, date, now, mainAnswer, followUpAnswers, score, evaluationMode,
            summary, metCriteria, missedCriteria, detectedRedFlags, nextHint,
            scenarioIndex, elapsedSeconds, countAsOfficialReview, isTestOut).Record;

    public (InterviewSimulationRecord Record, ReviewScheduleUpdate? ScheduleUpdate) SubmitInterviewSimulationWithSchedule(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        string mainAnswer,
        string[] followUpAnswers,
        int score,
        string evaluationMode,
        string summary,
        string[] metCriteria,
        string[] missedCriteria,
        string[] detectedRedFlags,
        string nextHint,
        int scenarioIndex = 0,
        int elapsedSeconds = 0,
        bool countAsOfficialReview = false,
        bool isTestOut = false)
    {
        var interviews = topic.Source.JobReady?.AllInterviews ?? [];
        if (interviews.Count == 0 || scenarioIndex < 0 || scenarioIndex >= interviews.Count)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این سناریو تعریف نشده است.");
        var existingState = progress.Topics.GetValueOrDefault(topic.Id);
        var lockedRemedialOrWeak = existingState is { RemedialReturnToInterview: true } or { WeakReviewPending: true } or { Mastered: true };
        if (!isTestOut && !lockedRemedialOrWeak && !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, existingState, isTestOut))
            throw new InvalidOperationException("ابتدا بخش‌های آموزش و تمرین مقدمات را کامل کن.");
        if (string.IsNullOrWhiteSpace(mainAnswer))
            throw new ArgumentException("ابتدا پاسخ خود به سؤال سناریوی مصاحبه را بنویس.");

        var effectivePassScore = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : PassScore;
        var clampedScore = Math.Clamp(score, 0, 100);
        if (detectedRedFlags.Length > 0)
            clampedScore = Math.Min(clampedScore, Math.Max(0, effectivePassScore - 6));
        var passed = InterviewEvaluationResult.IsPassed(clampedScore, detectedRedFlags, effectivePassScore);

        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var wasPreviouslyMastered = state.EverMastered || state.Mastered;
        var wasWeakRemedial = wasPreviouslyMastered && state.WeakReviewPending;
        var cleanFollowUps = followUpAnswers.Select(a => (a ?? "").Trim()).ToArray();
        var record = new InterviewSimulationRecord(
            date,
            mainAnswer.Trim(),
            cleanFollowUps,
            clampedScore,
            passed,
            evaluationMode,
            summary,
            metCriteria,
            missedCriteria,
            detectedRedFlags,
            nextHint,
            scenarioIndex);

        state.InterviewAttempts.Add(record);

        var challenge = interviews[scenarioIndex];
        var (checkedIndices, flagIndices) = OfflineRubricGrader.MapRubricIndices(challenge, metCriteria, detectedRedFlags);
        var isOfficialAttempt = IsOfficialAttempt(state, scenarioIndex, isTestOut, countAsOfficialReview);
        var mode = !isOfficialAttempt
            ? AssessmentAttemptMode.Practice
            : isTestOut && !(wasPreviouslyMastered && state.Stage == StudyStage.Review)
                ? AssessmentAttemptMode.TestOut
                : state.Stage == StudyStage.Review
                    ? AssessmentAttemptMode.Review
                    : AssessmentAttemptMode.Official;

        var durationSeconds = Math.Clamp(elapsedSeconds > 0 ? elapsedSeconds : 60, 1, 3600);

        if (!isOfficialAttempt)
        {
            progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
                Guid.NewGuid(),
                topic.Id,
                scenarioIndex,
                mode,
                evaluationMode,
                mainAnswer.Trim(),
                cleanFollowUps,
                checkedIndices,
                flagIndices,
                clampedScore,
                effectivePassScore,
                passed,
                missedCriteria,
                [],
                [],
                now,
                StudyDate: date));
            return (record, null);
        }

        state.ActiveSince ??= now.AddSeconds(-durationSeconds);
        state.ActiveOn ??= date;

        var attemptStage = state.Stage == StudyStage.Review ? StudyStage.Review : StudyStage.Assessment;
        state.WeakSkills = missedCriteria.Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();

        var (next, scheduleUpdate) = ApplyOfficialAttemptOutcome(
            topic, progress, state, challenge, passed, isTestOut, wasPreviouslyMastered, wasWeakRemedial,
            attemptStage, missedCriteria, detectedRedFlags, date, now);

        progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
            Guid.NewGuid(),
            topic.Id,
            scenarioIndex,
            mode,
            evaluationMode,
            mainAnswer.Trim(),
            cleanFollowUps,
            checkedIndices,
            flagIndices,
            clampedScore,
            effectivePassScore,
            passed,
            missedCriteria,
            [.. state.RemedialLessonResumeIndices.OrderBy(x => x)],
            [.. state.RemedialLabIds],
            now,
            StudyDate: date));

        var countsForDailyBudget = !isTestOut || passed;
        var creditedInterviewMinutes = countsForDailyBudget ? planner.Task(topic, attemptStage).Minutes : 0;
        StudySessionEngine.Finish(
            state,
            date,
            now,
            next,
            creditedMinutes: creditedInterviewMinutes,
            completeSession: countsForDailyBudget,
            countsTowardDailyBudget: countsForDailyBudget);

        ApplyPostFinishStateCursor(topic, state, next);
        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return (record, scheduleUpdate);
    }

    public void RecordMockInterviewOutcome(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        InterviewSimulationRecord record,
        int elapsedSeconds = 120,
        DateTimeOffset? now = null) =>
        BlindMockInterviewService.RecordOutcome(
            planner, PassScore, timeProvider, topic, progress, date, record, now, batchFailedTopics: null, syncPlan: true);

    public int RecordMockInterviewBatch(
        StudyProgress progress,
        DateOnly date,
        IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results,
        int elapsedSeconds = 120,
        DateTimeOffset? now = null) =>
        BlindMockInterviewService.RecordBatch(planner, PassScore, timeProvider, progress, date, results, now);

    public List<InterviewMockCandidate> SelectBlindMockCandidates(
        StudyProgress data,
        string courseScope,
        string selectedScope,
        int count) =>
        BlindMockInterviewService.SelectCandidates(planner, data, courseScope, selectedScope, count);

    (StudyStage NextStage, ReviewScheduleUpdate? ScheduleUpdate) ApplyOfficialAttemptOutcome(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        InterviewChallenge challenge,
        bool passed,
        bool isTestOut,
        bool wasPreviouslyMastered,
        bool wasWeakRemedial,
        StudyStage attemptStage,
        string[] missedCriteria,
        string[] detectedRedFlags,
        DateOnly date,
        DateTimeOffset now)
    {
        var reviewOptions = StudyScheduleSettings.CreateReviewOptions(progress.Settings);
        if (passed)
        {
            state.Mastered = true;
            state.EverMastered = true;
            state.Skipped = false;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            state.RemedialLessonResumeIndices.Clear();
            state.RemedialLabIds.Clear();
            state.RemedialReturnToInterview = false;
            var update = SpacedRepetitionScheduler.RecordPass(topic, state, date, wasPreviouslyMastered, wasWeakRemedial, reviewOptions, progress);
            return (StudyStage.Review, update);
        }

        if (topic.Source.JobReady?.IsFoundationPrimer == true && !topic.Source.IsModularV4 && attemptStage == StudyStage.Assessment && !wasPreviouslyMastered && !isTestOut)
            return (StudyStage.Practice, null);

        RemedialTargetRouter.PopulateRemedialTargets(topic, progress, state, challenge, missedCriteria, detectedRedFlags, now);
        if (wasPreviouslyMastered)
            state.EverMastered = true;
        state.Mastered = false;
        state.RemedialReturnToInterview = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0;

        var lockedUnmasteredFlow = !wasPreviouslyMastered && (isTestOut || !planner.Unlocked(topic, progress));
        if (lockedUnmasteredFlow)
        {
            state.WeakReviewPending = false;
            state.ReviewOn = null;
            return (RemedialTargetRouter.NextRemedialOrFallbackStage(topic, state), null);
        }

        if (topic.Source.IsModularV4 && !wasPreviouslyMastered)
        {
            AssignFallbackModularRemedialTargetIfEmpty(topic, state);
            state.WeakReviewPending = false;
            state.ReviewOn = null;
            var nextStage = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0
                ? RemedialTargetRouter.NextRemedialOrFallbackStage(topic, state)
                : StudyStage.Assessment;
            return (nextStage, null);
        }

        var lapseUpdate = SpacedRepetitionScheduler.RecordLapse(state, date, reviewOptions, scheduleRelearn: true);
        return (StudyStage.Review, lapseUpdate);
    }

    static void AssignFallbackModularRemedialTargetIfEmpty(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0)
            return;

        if (topic.Source.OrderedPracticalLabs().FirstOrDefault()?.Id is { } firstLabId)
        {
            state.RemedialLabIds.Add(firstLabId);
            state.RemedialReturnToInterview = true;
            return;
        }

        var firstActivePos = Enumerable.Range(0, topic.Source.Sessions.Length)
            .FirstOrDefault(i => !topic.Source.Sessions[i].IsDeprecated, -1);
        if (firstActivePos >= 0)
        {
            state.RemedialLessonResumeIndices.Add(topic.Source.GetSessionResumeIndex(firstActivePos));
            state.RemedialReturnToInterview = true;
        }
    }

    static void ApplyPostFinishStateCursor(StudyTopic topic, StudyTopicProgress state, StudyStage next)
    {
        if (next == StudyStage.Lesson && state.RemedialLessonResumeIndices.Count > 0)
        {
            var firstResume = state.RemedialLessonResumeIndices.OrderBy(x => x).First();
            state.LessonPosition = topic.Source.GetSessionPosition(firstResume);
            state.LessonResumeIndex = firstResume;
        }
        else if (next == StudyStage.Lesson && !topic.Source.IsModularV4 &&
                 !state.Sessions.Any(s => s.Completed && s.Stage == StudyStage.Lesson))
        {
            state.LessonPosition = 0;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(0);
        }
        else if (next == StudyStage.PracticalLab && state.RemedialLabIds.Count > 0)
        {
            state.ActiveLabId = RemedialTargetRouter.FirstOrderedLabId(topic.Source, state.RemedialLabIds);
        }
    }
}
