namespace ILearn.Application.Learning;

/// <summary>Non-destructively normalizes legacy v1/v2 progress payloads to the v3/v4 curriculum model.</summary>
public static class ProgressMigrator
{
    const string LegacyMigrationPrefix = "[انتقال خودکار از ";

    // Legacy pre-split / pre-shift lab equivalents matched by exact old module path
    // so new v4 learners never receive false completion ticks.
    static readonly (string SourceLabId, string LegacyPathMarker, string TargetLabId)[] LegacyLabEquivalents =
    [
        ("CSJ04-LAB-01", "Orders/Precision/MoneyInvoiceParser.cs", "CSJ04-LAB-02"),
        ("CSJ08-LAB-01", "Orders/Syntax/ReadOnlyStructParamLab.cs", "CSJ08-LAB-02"),
        ("CSJ08-LAB-02", "Orders/Syntax/OrderEventPatternRouter.cs", "CSJ08-LAB-03"),
        ("CSJ11-LAB-01", "Orders/Delegates/ClosureAndStaticLambdaLab.cs", "CSJ11-LAB-02"),
        ("CSJ11-LAB-02", "Orders/Delegates/ResilientOrderEventBus.cs", "CSJ11-LAB-03"),
        ("CSJ12-LAB-01", "Orders/Collections/FastSkuMatcher.cs", "CSJ12-LAB-02"),
        ("CSJ12-LAB-02", "Orders/Collections/FrozenTariffLookup.cs", "CSJ12-LAB-03"),
    ];

    public static Progress NormalizeOnLoad(Progress progress, TimeProvider? timeProvider = null)
    {
        ArgumentNullException.ThrowIfNull(progress);
        var now = (timeProvider ?? TimeProvider.System).GetUtcNow();
        progress.Study ??= new();

        if (progress.Study.Settings is { PassThresholdPercent: < 50 or > 100 } settings)
            settings.PassThresholdPercent = InterviewEvaluationResult.DefaultPassScore;
        if (progress.Study.Settings is { } studySettings)
        {
            studySettings.ReviewMultiplier = StudyScheduleSettings.EffectiveReviewMultiplier(studySettings);
            studySettings.ReviewMaxIntervalDays = StudyScheduleSettings.EffectiveReviewMaxIntervalDays(studySettings);
        }

        progress.Study.Topics ??= [];
        progress.Study.CoursePlacements ??= [];
        progress.Study.Days ??= [];
        progress.Study.Overrides ??= [];
        progress.Study.LabProgress ??= [];
        progress.Study.AssessmentAttempts ??= [];

        progress.Study.LabProgress = NormalizeLabs(progress.Study.LabProgress, now);
        progress.Study.AssessmentAttempts = NormalizeAssessmentAttempts(progress.Study.AssessmentAttempts);
        NormalizeTopicStates(progress.Study);

        progress.Version = Progress.CurrentVersion;
        return progress;
    }

    static Dictionary<string, UserLabProgress> NormalizeLabs(Dictionary<string, UserLabProgress> rawLabs, DateTimeOffset now)
    {
        var normalizedLabs = new Dictionary<string, UserLabProgress>(StringComparer.Ordinal);
        foreach (var (labKey, rawLab) in rawLabs)
        {
            if (rawLab is null || (string.IsNullOrWhiteSpace(rawLab.LabId) && string.IsNullOrWhiteSpace(labKey))) continue;
            var labId = string.IsNullOrWhiteSpace(rawLab.LabId) ? labKey : rawLab.LabId;
            var status = Enum.IsDefined(rawLab.Status) ? rawLab.Status : LabProgressStatus.NotStarted;
            normalizedLabs[labId] = new UserLabProgress
            {
                ChapterId = rawLab.ChapterId ?? "",
                LabId = labId,
                Status = status,
                CurrentStep = Math.Clamp(rawLab.CurrentStep, 0, 6),
                PredictAnswer = rawLab.PredictAnswer ?? "",
                CompletedCheckpoints = rawLab.CompletedCheckpoints is null ? [] : [.. rawLab.CompletedCheckpoints.Where(c => c is not null)],
                SpentSeconds = Math.Max(0, rawLab.SpentSeconds),
                RemainingEstimatedMinutes = Math.Max(0, rawLab.RemainingEstimatedMinutes),
                ReadmeLogDraft = rawLab.ReadmeLogDraft ?? "",
                StartedAt = rawLab.StartedAt,
                CompletedAt = rawLab.CompletedAt,
                UpdatedAt = rawLab.UpdatedAt == default ? now : rawLab.UpdatedAt,
                CompletedOnce = rawLab.CompletedOnce || status == LabProgressStatus.Completed
            };
        }
        MigrateLegacyLabEquivalents(normalizedLabs);
        return normalizedLabs;
    }

    static List<UserAssessmentAttempt> NormalizeAssessmentAttempts(List<UserAssessmentAttempt> rawAttempts)
    {
        var seenAttempts = new HashSet<Guid>();
        var normalizedAttempts = new List<UserAssessmentAttempt>(rawAttempts.Count);
        foreach (var rawAttempt in rawAttempts)
        {
            if (rawAttempt is null) continue;
            var id = rawAttempt.Id == Guid.Empty ? Guid.NewGuid() : rawAttempt.Id;
            if (!seenAttempts.Add(id)) continue;
            var mode = Enum.IsDefined(rawAttempt.AttemptMode) ? rawAttempt.AttemptMode : AssessmentAttemptMode.Official;
            var evalMode = string.Equals(rawAttempt.EvaluationMode, "ai", StringComparison.Ordinal) ? "ai" : "offline-rubric";
            normalizedAttempts.Add(rawAttempt with
            {
                Id = id,
                ChapterId = rawAttempt.ChapterId ?? "",
                ScenarioOrder = Math.Max(0, rawAttempt.ScenarioOrder),
                AttemptMode = mode,
                EvaluationMode = evalMode,
                MainAnswer = rawAttempt.MainAnswer ?? "",
                FollowUpAnswers = rawAttempt.FollowUpAnswers ?? [],
                CheckedRubricIndices = rawAttempt.CheckedRubricIndices ?? [],
                TriggeredRedFlagIndices = rawAttempt.TriggeredRedFlagIndices ?? [],
                Score = Math.Clamp(rawAttempt.Score, 0, 100),
                PassThreshold = rawAttempt.PassThreshold <= 0
                    ? InterviewEvaluationResult.DefaultPassScore
                    : Math.Clamp(rawAttempt.PassThreshold, 50, 100),
                MissedCriteria = rawAttempt.MissedCriteria ?? [],
                RoutedLessonResumeIndices = rawAttempt.RoutedLessonResumeIndices ?? [],
                RoutedLabIds = rawAttempt.RoutedLabIds ?? []
            });
        }
        return normalizedAttempts;
    }

    static void NormalizeTopicStates(StudyProgress study)
    {
        foreach (var (topicId, state) in study.Topics)
        {
            if (state is null) continue;
            if (state.Mastered ||
                state.Attempts.Any(a => a.Passed) ||
                state.InterviewAttempts.Any(a => a.Passed && a.ScenarioIndex == 0) ||
                study.AssessmentAttempts.Any(a =>
                    a.ChapterId == topicId &&
                    a.ScenarioOrder == 0 &&
                    a.Passed &&
                    a.AttemptMode is AssessmentAttemptMode.Official or AssessmentAttemptMode.Review or AssessmentAttemptMode.TestOut))
            {
                state.EverMastered = true;
            }
            if (state.ReviewIntervalDays <= 0 &&
                (state.Mastered || state.EverMastered || state.WeakReviewPending) &&
                (state.ReviewOn is not null || state.Mastered))
            {
                state.ReviewIntervalDays = state.ReviewStep switch
                {
                    <= 0 => 3,
                    1 => 10,
                    2 => 25,
                    _ => 60
                };
            }
            else if (state.ReviewIntervalDays > 0)
            {
                state.ReviewIntervalDays = Math.Clamp(state.ReviewIntervalDays, 1, StudyScheduleSettings.MaxReviewMaxIntervalDays);
            }
            state.SkippedLessonResumeIndices ??= [];
            state.SkippedLabIds ??= [];
            state.RemedialLessonResumeIndices ??= [];
            state.RemedialLabIds ??= [];
            state.Draft ??= [];
            state.WeakSkills ??= [];
            state.Attempts ??= [];
            state.InterviewAttempts ??= [];
            state.Sessions ??= [];
            state.GuidedResponses ??= [];
        }
    }

    static void MigrateLegacyLabEquivalents(Dictionary<string, UserLabProgress> labs)
    {
        foreach (var (sourceLabId, marker, targetLabId) in LegacyLabEquivalents)
        {
            if (labs.ContainsKey(targetLabId)) continue;
            if (!labs.TryGetValue(sourceLabId, out var src)) continue;
            if (src.Status != LabProgressStatus.Completed && !src.CompletedOnce) continue;
            if (src.ReadmeLogDraft.StartsWith(LegacyMigrationPrefix, StringComparison.Ordinal)) continue;
            if (!src.ReadmeLogDraft.Contains(marker, StringComparison.Ordinal)) continue;

            labs[targetLabId] = new UserLabProgress
            {
                ChapterId = src.ChapterId,
                LabId = targetLabId,
                Status = LabProgressStatus.Completed,
                CurrentStep = src.CurrentStep,
                PredictAnswer = src.PredictAnswer,
                CompletedCheckpoints = [.. src.CompletedCheckpoints],
                SpentSeconds = 0, // Avoid double-counting original study duration.
                RemainingEstimatedMinutes = 0,
                ReadmeLogDraft = $"{LegacyMigrationPrefix}{sourceLabId} قدیمی]\n{src.ReadmeLogDraft}",
                StartedAt = src.StartedAt,
                CompletedAt = src.CompletedAt,
                UpdatedAt = src.UpdatedAt,
                CompletedOnce = true
            };
        }
    }

    public static bool IsLabSuggestedOptional(Lesson chapter, StudyProgress progress, string labId)
    {
        var state = progress.Topics.GetValueOrDefault(chapter.Id);
        if (state is null)
            return false;

        if (state.RemedialLabIds.Contains(labId))
            return false;

        return state.EverMastered || state.Mastered;
    }

    public static void ReconcileModularChapterState(Lesson chapter, StudyProgress progress)
    {
        if (!chapter.IsModularV4)
            return;

        if (!progress.Topics.TryGetValue(chapter.Id, out var state))
            return;

        if (state.Mastered)
            state.EverMastered = true;

        // Soft-deprecated Practice/Recovery stages map forward without locking or resetting completed progress.
        if (state.Stage is StudyStage.Practice or StudyStage.Recovery)
        {
            state.Open = false;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.Draft = [];
            state.DraftQuestionVersions = [];

            if (state.Mastered)
            {
                state.Stage = StudyStage.Review;
                state.ActiveLabId = null;
                return;
            }

            var nextLab = FindNextPendingLab(chapter, progress, state);
            if (nextLab is not null)
            {
                state.Stage = StudyStage.PracticalLab;
                state.ActiveLabId = nextLab.Id;
            }
            else
            {
                state.Stage = StudyStage.Assessment;
                state.ActiveLabId = null;
            }
        }
    }

    internal static PracticalLab? FindNextPendingLab(Lesson chapter, StudyProgress progress, StudyTopicProgress? state)
    {
        foreach (var lab in chapter.OrderedPracticalLabs())
        {
            if (IsLabDone(progress, state, lab.Id))
                continue;
            if (IsLabSuggestedOptional(chapter, progress, lab.Id))
                continue;
            return lab;
        }
        return null;
    }

    public static bool IsLabDone(StudyProgress progress, StudyTopicProgress? state, string labId)
    {
        if (state?.SkippedLabIds.Contains(labId) == true)
            return true;
        if (progress.LabProgress.TryGetValue(labId, out var lp))
            return lp.Status is LabProgressStatus.Completed or LabProgressStatus.Skipped;
        return false;
    }
}
