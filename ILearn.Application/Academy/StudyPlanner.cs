namespace ILearn.Application.Academy;

public sealed record StudyTask(
    StudyTopic Topic,
    StudyStage Stage,
    int Minutes,
    int SuggestedMaximum,
    int LessonPosition = 0,
    string? LabId = null,
    bool IsPartialLabBlock = false,
    int TotalRemainingMinutes = 0)
{
    public string Key => ProgressKey(Topic.Id, Stage, Stage == StudyStage.Lesson
        ? Topic.Source.GetSessionResumeIndex(LessonPosition)
        : LessonPosition, LabId);

    public static string ProgressKey(string id, StudyStage stage, int position, string? labId = null) =>
        stage == StudyStage.PracticalLab && !string.IsNullOrWhiteSpace(labId)
            ? $"{id}/{stage}/{labId}"
            : stage == StudyStage.Lesson && position > 0
                ? $"{id}/{stage}/{position}"
                : $"{id}/{stage}";
}

public sealed record StudyPlannedStep(StudyTask Task, bool ActionableNow, string Reason);

public sealed record StudyCompletedStep(
    string Key,
    StudyTopic? Topic,
    StudyStage Stage,
    int LessonPosition,
    int EstimatedMinutes,
    int LoggedSeconds,
    string Title,
    bool IsPartial = false,
    string? LabId = null);

public sealed record StudyDailyPlan(
    DateOnly Date,
    int BudgetMinutes,
    bool IsEmergency,
    IReadOnlyList<StudyCompletedStep> CompletedSteps,
    IReadOnlyList<StudyPlannedStep> RemainingSteps,
    int ExtraOfficialStepsCount,
    int TotalCreditedMinutes = 0)
{
    public int CompletedPlannedCount => CompletedSteps.Count;
    public int RemainingCount => RemainingSteps.Count;
    public int TotalPlannedCount => CompletedSteps.Count + RemainingSteps.Count;
    public int CompletedEstimatedMinutes => CompletedSteps.Sum(s => s.EstimatedMinutes);
    public int RemainingEstimatedMinutes => RemainingSteps.Sum(s => s.Task.Minutes);
    public int TotalEstimatedMinutes => CompletedEstimatedMinutes + RemainingEstimatedMinutes;
    public int EffectiveCreditedMinutes => Math.Max(TotalCreditedMinutes, CompletedEstimatedMinutes);
    public int RemainingBudgetMinutes => Math.Max(0, BudgetMinutes - EffectiveCreditedMinutes);
    public bool IsRestDay => BudgetMinutes <= 0;
    public bool IsCompleted =>
        !IsRestDay &&
        CompletedPlannedCount >= 1 &&
        RemainingCount == 0 &&
        (CompletedSteps.Any(s => !s.IsPartial) || EffectiveCreditedMinutes >= BudgetMinutes);
}

public sealed record CourseReadinessInfo(
    string CourseId,
    int TotalChapters,
    int MasteredChapters,
    int UnlockedChapters,
    int AvailableChapters,
    IReadOnlyList<string> RequiredCourseIds,
    StudyTopic? FirstBlockedChapter,
    IReadOnlyList<StudyTopic> BlockingPrerequisites,
    IReadOnlyList<StudyTopic> RootPrerequisites);

public enum EmptyPlanReason
{
    None,
    NotConfigured,
    RestDay,
    BudgetExhausted,
    DailyLessonsCompleted,
    NextTaskExceedsBudget,
    BlockedByPrerequisites,
    AllMasteredWaitingReview,
    AllCompleted
}

public sealed record StudyDayDiagnosis(
    EmptyPlanReason Reason,
    int BudgetMinutes,
    int RemainingMinutes,
    StudyTask? NextTask = null,
    IReadOnlyList<CourseReadinessInfo>? BlockedCourses = null,
    DateOnly? NextReviewDate = null,
    StudyTopic? NextReviewTopic = null);

public sealed class StudyPlanner(IReadOnlyList<StudyTopic> catalog, int pathLimit = 4, double suggestedMaximumMultiplier = 1.5)
{
    readonly PrerequisiteGraph graph = new(catalog);
    readonly IReadOnlyDictionary<string, int> catalogOrder = catalog
        .Select((topic, index) => (topic.Id, index))
        .ToDictionary(item => item.Id, item => item.index, StringComparer.Ordinal);

    public int PathLimit { get; } = pathLimit;
    public IReadOnlyList<StudyTopic> Catalog => graph.Catalog;
    public PrerequisiteGraph Graph => graph;

    public StudyTopic? Find(string id) => graph.Find(id);

    public void Configure(StudyProgress progress, StudySettings settings) =>
        StudyScheduleSettings.Configure(progress, settings, Catalog, PathLimit);

    public bool Unlocked(StudyTopic topic, StudyProgress progress) =>
        graph.Unlocked(topic, progress);

    public IReadOnlyList<StudyTopic> BlockingPrerequisites(StudyTopic topic, StudyProgress progress) =>
        graph.BlockingPrerequisites(topic, progress);

    public IReadOnlyList<StudyTopic> RootPrerequisites(StudyTopic topic, StudyProgress progress) =>
        graph.RootPrerequisites(topic, progress);

    public CourseReadinessInfo CourseReadiness(string courseId, StudyProgress progress) =>
        graph.CourseReadiness(courseId, progress);

    public StudyDailyPlan BuildDailyPlan(StudyProgress progress, DateOnly date, int maxSteps = 24)
    {
        if (progress.Settings is not { } settings)
            return new(date, 0, false, [], [], 0);

        var emergency = StudyScheduleSettings.IsEmergencyActive(progress, date);
        var budget = StudyScheduleSettings.Budget(progress, date);
        var activePaths = settings.Paths.ToHashSet(StringComparer.Ordinal);
        var day = progress.Days.GetValueOrDefault(date);
        var priorPlanned = day?.Planned ?? [];
        var priorPlannedOrder = new Dictionary<string, int>(StringComparer.Ordinal);
        for (var i = 0; i < priorPlanned.Count; i++)
            priorPlannedOrder.TryAdd(priorPlanned[i], i);

        var creditedByKey = new Dictionary<string, (StudyCompletedStep Step, int PriorIndex, int PathIndex, int CatalogIndex, int StageOrder, int Sequence)>(StringComparer.Ordinal);
        var restDayKeys = new HashSet<string>(StringComparer.Ordinal);
        var sequence = 0;

        foreach (var (topicId, state) in progress.Topics)
        {
            var topic = Find(topicId);
            var inActivePath = topic is not null && activePaths.Contains(topic.Path);
            var pathIndex = topic is not null ? Array.IndexOf(settings.Paths, topic.Path) : int.MaxValue;
            if (pathIndex < 0) pathIndex = int.MaxValue;
            var topicCatalogIdx = catalogOrder.GetValueOrDefault(topicId, int.MaxValue);

            foreach (var session in state.Sessions)
            {
                if (!session.CountsTowardDailyBudget) continue;
                var isCredited = session.Completed ||
                                 (session.Stage == StudyStage.PracticalLab && session.CreditedMinutes > 0);
                if (session.Date != date || !isCredited) continue;

                var pos = PrerequisiteGraph.SessionPosition(topic, session);
                var key = PrerequisiteGraph.SessionProgressKey(topicId, topic, session);
                restDayKeys.Add(key);

                var priorIdx = priorPlannedOrder.TryGetValue(key, out var idx) ? idx : int.MaxValue;
                if (!inActivePath && priorIdx == int.MaxValue)
                {
                    sequence++;
                    continue;
                }

                var estimatedMinutes = session.CreditedMinutes > 0
                    ? session.CreditedMinutes
                    : topic is not null
                        ? Task(topic, session.Stage, pos, session.LabId).Minutes
                        : StudyScheduleSettings.FallbackStageMinutes(session.Stage);
                var stageOrder = StageSortOrder(topic, session.Stage, pos, session.LabId);
                var seq = sequence++;

                if (creditedByKey.TryGetValue(key, out var existing))
                {
                    var mergedStep = existing.Step with
                    {
                        EstimatedMinutes = existing.Step.EstimatedMinutes + estimatedMinutes,
                        LoggedSeconds = existing.Step.LoggedSeconds + session.Seconds,
                        IsPartial = existing.Step.IsPartial && !session.Completed
                    };
                    creditedByKey[key] = (
                        mergedStep,
                        Math.Min(existing.PriorIndex, priorIdx),
                        Math.Min(existing.PathIndex, pathIndex),
                        Math.Min(existing.CatalogIndex, topicCatalogIdx),
                        Math.Min(existing.StageOrder, stageOrder),
                        Math.Min(existing.Sequence, seq));
                }
                else
                {
                    var step = new StudyCompletedStep(
                        key,
                        topic,
                        session.Stage,
                        session.Stage == StudyStage.Lesson ? pos : 0,
                        estimatedMinutes,
                        session.Seconds,
                        topic?.Title ?? topicId,
                        IsPartial: !session.Completed,
                        LabId: session.LabId);
                    creditedByKey[key] = (step, priorIdx, pathIndex, topicCatalogIdx, stageOrder, seq);
                }
            }
        }

        if (budget <= 0)
            return new(date, 0, emergency, [], [], restDayKeys.Count, 0);

        var credited = creditedByKey.Values.ToList();
        credited.Sort((a, b) =>
        {
            var c = a.PriorIndex.CompareTo(b.PriorIndex);
            if (c != 0) return c;
            c = a.PathIndex.CompareTo(b.PathIndex);
            if (c != 0) return c;
            c = a.CatalogIndex.CompareTo(b.CatalogIndex);
            if (c != 0) return c;
            c = a.StageOrder.CompareTo(b.StageOrder);
            return c != 0 ? c : a.Sequence.CompareTo(b.Sequence);
        });

        var completedPlanned = new List<StudyCompletedStep>();
        var allocatedPlannedMinutes = 0;
        var totalCreditedMinutes = 0;
        var extraOfficialCount = 0;

        foreach (var item in credited)
        {
            var est = item.Step.EstimatedMinutes;
            totalCreditedMinutes += est;
            if (completedPlanned.Count == 0 || allocatedPlannedMinutes + est <= budget)
            {
                completedPlanned.Add(item.Step);
                allocatedPlannedMinutes += est;
            }
            else
            {
                extraOfficialCount++;
            }
        }

        var remainingAllocation = Math.Max(0, budget - totalCreditedMinutes);
        var remainingSteps = new List<StudyPlannedStep>();
        var candidates = OrderedCandidates(progress, date);
        var projectedTopics = new HashSet<string>(StringComparer.Ordinal);
        var projectedMastered = new HashSet<string>(StringComparer.Ordinal);

        if (remainingAllocation > 0)
        {
            foreach (var firstTask in candidates)
            {
                if (remainingAllocation <= 0 || remainingSteps.Count >= maxSteps) break;
                if (firstTask.Minutes > remainingAllocation)
                {
                    var isInProgressLab = firstTask.Stage == StudyStage.PracticalLab &&
                        HasMeaningfulLabProgress(firstTask.Topic, firstTask.LabId, progress);
                    if (firstTask.Stage == StudyStage.PracticalLab &&
                        (remainingAllocation >= 10 || isInProgressLab))
                    {
                        var partial = MakePartialLabBlock(firstTask, remainingAllocation);
                        var partialReason = emergency && completedPlanned.Count == 0 && remainingSteps.Count == 0
                            ? "گام اضطراری برای حفظ استمرار امروز"
                            : PrimaryReason(partial, progress);
                        remainingSteps.Add(new(partial, ActionableNow: true, partialReason));
                        remainingAllocation = 0;
                        projectedTopics.Add(firstTask.Topic.Id);
                    }
                    // Either minimum 1-step fallback will run below (when nothing is planned/completed yet),
                    // or we intentionally stop here instead of leaking 5-9m into another chapter's briefing.
                    projectedTopics.Add(firstTask.Topic.Id);
                    break;
                }

                remainingSteps.Add(new(firstTask, ActionableNow: true, PrimaryReason(firstTask, progress)));
                remainingAllocation -= firstTask.Minutes;
                projectedTopics.Add(firstTask.Topic.Id);

                ChainChapter(firstTask, progress, date, ref remainingAllocation, remainingSteps, maxSteps, projectedMastered);
                if (!projectedMastered.Contains(firstTask.Topic.Id))
                    break;
            }

            while (remainingAllocation > 0 && remainingSteps.Count < maxSteps && projectedMastered.Count > 0)
            {
                var nextTopic = settings.Paths
                    .SelectMany(path => Catalog.Where(topic => topic.Path == path))
                    .FirstOrDefault(topic =>
                        !projectedTopics.Contains(topic.Id) &&
                        progress.Topics.GetValueOrDefault(topic.Id) is not { Mastered: true } and not { Skipped: true } and not { WeakReviewPending: true } &&
                        topic.CanAssess(progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0) &&
                        graph.Unlocked(topic, progress, projectedMastered));

                if (nextTopic is null) break;

                var startTask = Next(nextTopic, progress, date) ?? Task(nextTopic,
                    nextTopic.Source.IsModularV4 ? StudyStage.ChapterBriefing : StudyStage.Lesson, 0);
                if (startTask.Minutes > remainingAllocation)
                {
                    if (startTask.Stage == StudyStage.PracticalLab && remainingAllocation >= 10)
                    {
                        var partial = MakePartialLabBlock(startTask, remainingAllocation);
                        projectedTopics.Add(nextTopic.Id);
                        remainingSteps.Add(new(partial, ActionableNow: false, "ادامه آزمایشگاه پس از تسلط بر فصل پیش‌نیاز"));
                        remainingAllocation = 0;
                    }
                    projectedTopics.Add(nextTopic.Id);
                    break;
                }

                projectedTopics.Add(nextTopic.Id);
                remainingSteps.Add(new(startTask, ActionableNow: false, "پس از تسلط بر فصل پیش‌نیاز"));
                remainingAllocation -= startTask.Minutes;
                ChainChapter(startTask, progress, date, ref remainingAllocation, remainingSteps, maxSteps, projectedMastered);
                if (!projectedMastered.Contains(nextTopic.Id))
                    break;
            }
        }

        // Minimum 1-lesson guarantee for any positive daily time allocation (including emergency mode).
        if (completedPlanned.Count == 0 && remainingSteps.Count == 0 && maxSteps > 0 && candidates.Count > 0)
        {
            var fallback = candidates[0];
            if (fallback.Stage == StudyStage.PracticalLab && remainingAllocation > 0 && fallback.Minutes > remainingAllocation)
                fallback = MakePartialLabBlock(fallback, remainingAllocation);

            var reason = emergency
                ? "گام اضطراری برای حفظ استمرار امروز"
                : PrimaryReason(fallback, progress);
            remainingSteps.Add(new(fallback, ActionableNow: true, reason));
        }

        return new(date, budget, emergency, completedPlanned, remainingSteps, extraOfficialCount, totalCreditedMinutes);
    }

    public StudyDailyPlan SyncDayPlan(StudyProgress progress, DateOnly date)
    {
        var daily = BuildDailyPlan(progress, date);
        if (progress.Settings is null) return daily;

        var day = StudyScheduleSettings.Day(progress, date);
        day.PlannedMinutes = daily.BudgetMinutes;
        day.Planned =
        [
            .. daily.CompletedSteps.Select(s => s.Key)
                .Concat(daily.RemainingSteps.Select(s => s.Task.Key))
                .Distinct(StringComparer.Ordinal)
        ];

        if (daily.IsRestDay)
        {
            var anyCompleted = progress.Topics.Values.Any(t => t.Sessions.Any(s => s.Date == date && (s.Completed || s.CreditedMinutes > 0)));
            day.Completed = anyCompleted || day.ExtraPractices.Count > 0;
        }
        else
        {
            day.Completed = daily.IsCompleted;
        }

        return daily;
    }

    public IReadOnlyList<StudyTask> Plan(StudyProgress progress, DateOnly date, DateTimeOffset now, StudyTask? selected = null)
    {
        if (progress.Settings is null) return [];
        var daily = BuildDailyPlan(progress, date);
        if (selected is null)
            return [.. daily.RemainingSteps.Where(step => step.ActionableNow).Select(step => step.Task)];

        if (daily.IsRestDay) return [];

        var state = progress.Topics.GetValueOrDefault(selected.Topic.Id);
        var isOpenMatch = state is { Open: true } && state.Stage == selected.Stage &&
                          (selected.Stage != StudyStage.Lesson || state.LessonPosition == selected.LessonPosition) &&
                          (selected.Stage != StudyStage.PracticalLab || string.IsNullOrWhiteSpace(selected.LabId) || state.ActiveLabId == selected.LabId);
        var isPlanned = daily.RemainingSteps.Any(step => step.ActionableNow && step.Task.Key == selected.Key);
        var remainingAllocation = daily.RemainingBudgetMinutes;
        var fitsRemaining = selected.Minutes <= remainingAllocation;

        if (!isOpenMatch && !isPlanned && !fitsRemaining && daily.CompletedPlannedCount > 0 && !daily.IsCompleted)
            return [];

        var result = new List<StudyTask> { selected };
        var remaining = Math.Max(0, remainingAllocation - selected.Minutes);
        foreach (var task in OrderedCandidates(progress, date))
        {
            if (task.Topic.Id == selected.Topic.Id) continue;
            if (task.Minutes > remaining) continue;
            result.Add(task);
            remaining -= task.Minutes;
        }
        return result;
    }

    public StudyDayDiagnosis DiagnoseEmptyPlan(StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        if (progress.Settings is not { } settings)
            return new(EmptyPlanReason.NotConfigured, 0, 0);

        var daily = BuildDailyPlan(progress, date);
        var budget = daily.BudgetMinutes;
        var remaining = daily.RemainingBudgetMinutes;
        var candidates = OrderedCandidates(progress, date);

        if (daily.IsRestDay)
            return new(EmptyPlanReason.RestDay, budget, remaining, NextTask: candidates.FirstOrDefault());

        if (daily.RemainingSteps.Count > 0)
            return new(EmptyPlanReason.None, budget, remaining, NextTask: daily.RemainingSteps[0].Task);

        if (daily.IsCompleted)
            return new(EmptyPlanReason.DailyLessonsCompleted, budget, remaining, NextTask: candidates.FirstOrDefault());

        if (candidates.Count > 0)
            return new(EmptyPlanReason.NextTaskExceedsBudget, budget, remaining, NextTask: candidates[0]);

        var blocked = settings.Paths
            .Select(path => CourseReadiness(path, progress))
            .Where(info => info.AvailableChapters == 0 && info.FirstBlockedChapter is not null)
            .ToArray();

        if (blocked.Length > 0)
            return new(EmptyPlanReason.BlockedByPrerequisites, budget, remaining, BlockedCourses: blocked);

        var nextReview = settings.Paths
            .SelectMany(path => Catalog.Where(topic => topic.Path == path))
            .Select(topic => (Topic: topic, Date: progress.Topics.GetValueOrDefault(topic.Id)?.ReviewOn))
            .Where(item => item.Date is { } due && due > date)
            .OrderBy(item => item.Date!.Value)
            .FirstOrDefault();

        if (nextReview.Date is { } upcoming)
            return new(EmptyPlanReason.AllMasteredWaitingReview, budget, remaining,
                NextReviewDate: upcoming, NextReviewTopic: nextReview.Topic);

        return new(EmptyPlanReason.AllCompleted, budget, remaining);
    }

    public IReadOnlyList<StudyTopic> ChaptersNear(StudyProgress progress, StudyTopic? focus = null, int count = 4)
    {
        var path = focus?.Path ?? progress.Settings?.Paths.FirstOrDefault();
        if (string.IsNullOrWhiteSpace(path)) return [];
        var chapters = Catalog.Where(topic => topic.Path == path).ToArray();
        if (chapters.Length == 0) return [];

        int position;
        if (focus is not null)
        {
            position = Array.FindIndex(chapters, topic => topic.Id == focus.Id);
        }
        else
        {
            position = Array.FindIndex(chapters, topic => progress.Topics.GetValueOrDefault(topic.Id)?.Open == true);
            if (position < 0)
                position = Array.FindIndex(chapters, topic =>
                    progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true && Unlocked(topic, progress));
            if (position < 0)
                position = Array.FindIndex(chapters, topic =>
                    progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true);
            if (position < 0)
                position = chapters.Length - 1;
        }

        var start = Math.Clamp(position - 1, 0, Math.Max(0, chapters.Length - count));
        return chapters.Skip(start).Take(count).ToArray();
    }

    public StudyTask? Next(StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        var state = progress.Topics.GetValueOrDefault(topic.Id);
        var availableAssessment = topic.CanAssess(state?.Attempts.Count ?? 0);
        if (!availableAssessment) return null;

        if (topic.Source.IsModularV4)
            return NextModularV4(topic, progress, state, date);

        if (state is { Skipped: true, WeakReviewPending: false }) return null;
        if (state is { WeakReviewPending: true, ReviewOn: { } weakDue })
            return weakDue <= date ? Task(topic, StudyStage.Review) : null;
        if (state?.Mastered == true)
            return state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review) : null;
        var stage = state?.Stage ?? StudyStage.Lesson;
        if (topic.Source.JobReady?.Interview is not null &&
            stage == StudyStage.Lesson &&
            CoursePlacementService.EffectiveMode(state) == TopicStudyMode.Review)
            stage = StudyStage.Assessment;
        if (stage == StudyStage.Assessment && !availableAssessment) return null;
        var position = state?.LessonResumeIndex is { } resumeIndex
            ? topic.Source.GetSessionPosition(resumeIndex)
            : state?.LessonPosition ?? 0;
        return Task(topic, stage, position);
    }

    public StudyTask Task(
        StudyTopic topic,
        StudyStage stage,
        int lessonPosition = 0,
        string? labId = null,
        StudyProgress? progress = null)
    {
        if (stage == StudyStage.Lesson)
            lessonPosition = Math.Clamp(lessonPosition, 0, topic.Source.Sessions.Length - 1);

        var totalRemaining = 0;
        var minutes = stage switch
        {
            StudyStage.ChapterBriefing => topic.Source.JobReady?.BriefingEstimatedMinutes is > 0 and var bm ? bm : 7,
            StudyStage.PracticalLab => ResolveLabMinutes(topic, labId, progress, out totalRemaining),
            StudyStage.Lesson => topic.Source.IsModularV4 && topic.Source.Sessions[lessonPosition].EstimatedMinutes > 0
                ? topic.Source.Sessions[lessonPosition].EstimatedMinutes
                : Math.Clamp((topic.Source.Sessions[lessonPosition].Text.Length + 349) / 350, 3, 12),
            StudyStage.Practice or StudyStage.Recovery => 3,
            StudyStage.Assessment or StudyStage.Review when topic.Source.IsModularV4 =>
                topic.Source.JobReady?.InterviewEstimatedMinutes is > 0 and var im ? im : 20,
            StudyStage.Assessment or StudyStage.Review when topic.Source.JobReady?.Interview is not null => 8,
            _ => 2
        };
        return new(
            topic,
            stage,
            minutes,
            (int)Math.Ceiling(minutes * suggestedMaximumMultiplier),
            stage == StudyStage.Lesson ? lessonPosition : 0,
            stage == StudyStage.PracticalLab ? labId : null,
            IsPartialLabBlock: false,
            TotalRemainingMinutes: totalRemaining > 0 ? totalRemaining : minutes);
    }

    static int ResolveLabMinutes(StudyTopic topic, string? labId, StudyProgress? progress, out int totalRemaining)
    {
        var lab = topic.Source.FindLab(labId) ?? topic.Source.OrderedPracticalLabs().FirstOrDefault();
        var baseline = lab?.EstimatedMinutes is > 0 and var m ? m : StudyScheduleSettings.FallbackStageMinutes(StudyStage.PracticalLab);
        if (progress is not null && lab is not null && progress.LabProgress.TryGetValue(lab.Id, out var lp) &&
            lp.Status == LabProgressStatus.InProgress && lp.RemainingEstimatedMinutes >= 0 &&
            (lp.RemainingEstimatedMinutes > 0 || lp.SpentSeconds > 0 || lp.CompletedCheckpoints.Count > 0 || !string.IsNullOrWhiteSpace(lp.PredictAnswer) || !string.IsNullOrWhiteSpace(lp.ReadmeLogDraft) || lp.StartedAt is not null))
        {
            if (lp.RemainingEstimatedMinutes == 0)
            {
                totalRemaining = 1;
                return 1;
            }
            totalRemaining = Math.Min(baseline, lp.RemainingEstimatedMinutes);
            return totalRemaining;
        }
        totalRemaining = baseline;
        return baseline;
    }

    public static bool HasMeaningfulLabProgress(StudyTopic topic, string? labId, StudyProgress progress)
    {
        if (string.IsNullOrWhiteSpace(labId) || !progress.LabProgress.TryGetValue(labId, out var lp))
            return false;
        if (lp.Status != LabProgressStatus.InProgress)
            return false;
        var lab = topic.Source.FindLab(labId);
        var baseline = lab?.EstimatedMinutes is > 0 and var m ? m : StudyScheduleSettings.FallbackStageMinutes(StudyStage.PracticalLab);
        return lp.RemainingEstimatedMinutes < baseline ||
               lp.SpentSeconds >= 30 ||
               lp.CompletedCheckpoints.Count > 0 ||
               !string.IsNullOrWhiteSpace(lp.PredictAnswer) ||
               !string.IsNullOrWhiteSpace(lp.ReadmeLogDraft);
    }

    static int StageSortOrder(StudyTopic? topic, StudyStage stage, int lessonPosition, string? labId) => stage switch
    {
        StudyStage.ChapterBriefing => 0,
        StudyStage.Lesson => 100 + Math.Max(0, lessonPosition),
        StudyStage.PracticalLab => 1000 + (topic?.Source.GetLabSequenceNumber(labId) is > 0 and var seq ? seq : 999),
        StudyStage.Practice or StudyStage.Recovery => 2000,
        StudyStage.Assessment => 3000,
        StudyStage.Review => 4000,
        _ => 5000
    };

    StudyTask MakePartialLabBlock(StudyTask fullLabTask, int blockMinutes)
    {
        var clamped = Math.Clamp(blockMinutes, 1, fullLabTask.Minutes);
        return fullLabTask with
        {
            Minutes = clamped,
            SuggestedMaximum = (int)Math.Ceiling(clamped * suggestedMaximumMultiplier),
            IsPartialLabBlock = clamped < fullLabTask.Minutes,
            TotalRemainingMinutes = fullLabTask.Minutes
        };
    }

    StudyTask? NextModularV4(StudyTopic topic, StudyProgress progress, StudyTopicProgress? state, DateOnly date)
    {
        if (state is { Skipped: true, WeakReviewPending: false }) return null;

        if (state is { WeakReviewPending: true, ReviewOn: { } weakDue })
        {
            if (weakDue > date)
                return null;
            var remedialDue = NextPendingRemedialStep(topic, progress, state);
            if (remedialDue is not null)
                return remedialDue;
            return Task(topic, StudyStage.Review);
        }

        if (state?.Mastered == true)
            return state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review) : null;

        if (state is { Open: true })
        {
            return state.Stage switch
            {
                StudyStage.ChapterBriefing => Task(topic, StudyStage.ChapterBriefing),
                StudyStage.PracticalLab when !string.IsNullOrWhiteSpace(state.ActiveLabId) =>
                    Task(topic, StudyStage.PracticalLab, 0, state.ActiveLabId, progress),
                StudyStage.Lesson => Task(topic, StudyStage.Lesson, state.LessonResumeIndex is { } r
                    ? topic.Source.GetSessionPosition(r)
                    : state.LessonPosition),
                StudyStage.Assessment or StudyStage.Review => Task(topic, state.Stage),
                _ => RemainingModularSteps(topic, progress, state, startAfter: null).FirstOrDefault()
            };
        }

        if (state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } or { RemedialReturnToInterview: true })
        {
            var remedial = NextPendingRemedialStep(topic, progress, state);
            if (remedial is not null)
                return remedial;
            return Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment);
        }

        if (state is not null &&
            CoursePlacementService.EffectiveMode(state) == TopicStudyMode.Review &&
            !state.Mastered &&
            !state.Skipped &&
            topic.CanAssess(state.Attempts.Count))
        {
            return Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment);
        }

        return RemainingModularSteps(topic, progress, state, startAfter: null).FirstOrDefault();
    }

    internal StudyTask? NextPendingRemedialStep(StudyTopic topic, StudyProgress progress, StudyTopicProgress state)
    {
        for (var pos = 0; pos < topic.Source.Sessions.Length; pos++)
        {
            if (topic.Source.Sessions[pos].IsDeprecated) continue;
            var resumeIdx = topic.Source.GetSessionResumeIndex(pos);
            if (state.RemedialLessonResumeIndices.Contains(resumeIdx) &&
                !state.SkippedLessonResumeIndices.Contains(resumeIdx))
                return Task(topic, StudyStage.Lesson, pos);

            foreach (var lab in topic.Source.LabsAfterLesson(resumeIdx))
            {
                if (state.RemedialLabIds.Contains(lab.Id) &&
                    !ProgressMigrator.IsLabDone(progress, state, lab.Id))
                    return Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress);
            }
        }

        foreach (var lab in topic.Source.OrderedPracticalLabs())
        {
            if (state.RemedialLabIds.Contains(lab.Id) &&
                !ProgressMigrator.IsLabDone(progress, state, lab.Id))
                return Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress);
        }

        return null;
    }

    IEnumerable<StudyTask> RemainingModularSteps(StudyTopic topic, StudyProgress progress, StudyTopicProgress? state, StudyTask? startAfter)
    {
        var chapter = topic.Source;
        var steps = new List<StudyTask>();

        var anyCompletedOrCredited = state?.Sessions.Any(s => s.Completed || s.CreditedMinutes > 0) == true;
        var anyLabStarted = chapter.PracticalLabs.Any(l =>
            ProgressMigrator.IsLabDone(progress, state, l.Id) || HasMeaningfulLabProgress(topic, l.Id, progress));
        var briefingDone = state is { BriefingCompleted: true } or { SkippedBriefing: true } or { Mastered: true } or { Skipped: true }
                           || anyCompletedOrCredited
                           || anyLabStarted;

        if (!briefingDone)
            steps.Add(Task(topic, StudyStage.ChapterBriefing));

        var yieldedLabIds = new HashSet<string>(StringComparer.Ordinal);
        for (var pos = 0; pos < chapter.Sessions.Length; pos++)
        {
            var resumeIdx = chapter.GetSessionResumeIndex(pos);
            var lessonDone = IsModularLessonDone(topic, state, pos, resumeIdx);
            if (!lessonDone)
                steps.Add(Task(topic, StudyStage.Lesson, pos));

            foreach (var lab in chapter.LabsAfterLesson(resumeIdx))
            {
                yieldedLabIds.Add(lab.Id);
                if (ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
                if (ProgressMigrator.IsLabSuggestedOptional(chapter, progress, lab.Id)) continue;
                steps.Add(Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress));
            }
        }

        foreach (var lab in chapter.OrderedPracticalLabs())
        {
            if (yieldedLabIds.Contains(lab.Id)) continue;
            if (ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
            if (ProgressMigrator.IsLabSuggestedOptional(chapter, progress, lab.Id)) continue;
            steps.Add(Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress));
        }

        if (topic.CanAssess(state?.Attempts.Count ?? 0))
        {
            steps.Add(Task(topic, state?.EverMastered == true || state?.WeakReviewPending == true
                ? StudyStage.Review
                : StudyStage.Assessment));
        }

        if (startAfter is null)
            return steps;

        // Remove only the step already emitted as firstTask so earlier incomplete steps (e.g., after peeking LAB-02) are never lost.
        return steps.Where(s => !SameStep(s, startAfter)).ToArray();
    }

    static bool SameStep(StudyTask a, StudyTask b) =>
        a.Topic.Id == b.Topic.Id &&
        a.Stage == b.Stage &&
        (a.Stage != StudyStage.Lesson || a.LessonPosition == b.LessonPosition) &&
        (a.Stage != StudyStage.PracticalLab || string.Equals(a.LabId, b.LabId, StringComparison.Ordinal));

    static bool IsModularLessonDone(StudyTopic topic, StudyTopicProgress? state, int pos, int resumeIdx)
    {
        if (topic.Source.Sessions[pos].IsDeprecated) return true;
        if (state is null) return false;
        if (state.SkippedLessonResumeIndices.Contains(resumeIdx)) return true;
        if (state.Mastered || state.Skipped) return true;
        return state.Sessions.Any(s => s.Completed && s.Stage == StudyStage.Lesson && PrerequisiteGraph.SessionPosition(topic, s) == pos);
    }

    IReadOnlyList<StudyTask> OrderedCandidates(StudyProgress progress, DateOnly date)
    {
        if (progress.Settings is not { } settings) return [];
        return settings.Paths.SelectMany((path, pathOrder) =>
                Catalog.Where(topic => topic.Path == path)
                    .Select(topic => (Topic: topic, PathOrder: pathOrder)))
            .Where(item => Unlocked(item.Topic, progress) || progress.Topics.GetValueOrDefault(item.Topic.Id) is { Mastered: true } or { WeakReviewPending: true })
            .Select(item => Next(item.Topic, progress, date) is { } task ? (Task: task, item.PathOrder) : ((StudyTask Task, int PathOrder)?)null)
            .Where(item => item is not null)
            .Select(item => item!.Value)
            .OrderBy(item =>
            {
                var st = progress.Topics.GetValueOrDefault(item.Task.Topic.Id);
                var orderIdx = catalogOrder.GetValueOrDefault(item.Task.Topic.Id, int.MaxValue);
                if (st?.Open == true) return (0, item.PathOrder, 0, orderIdx);
                if (item.Task.Stage is StudyStage.Review or StudyStage.Recovery) return (1, item.PathOrder, 0, orderIdx);
                var hasActiveWork = st is { BriefingCompleted: true } or { SkippedBriefing: true } or { RemedialReturnToInterview: true }
                    || st?.RemedialLessonResumeIndices.Count > 0
                    || st?.RemedialLabIds.Count > 0
                    || st?.SkippedLessonResumeIndices.Count > 0
                    || st?.SkippedLabIds.Count > 0
                    || st?.Sessions.Any(s => s.Completed || s.CreditedMinutes > 0) == true
                    || (item.Task.Stage == StudyStage.PracticalLab && HasMeaningfulLabProgress(item.Task.Topic, item.Task.LabId, progress));
                var withinPath = hasActiveWork ? 0 : 1;
                return (2, item.PathOrder, withinPath, orderIdx);
            })
            .Select(item => item.Task)
            .ToArray();
    }

    void ChainChapter(
        StudyTask firstTask,
        StudyProgress progress,
        DateOnly date,
        ref int available,
        List<StudyPlannedStep> steps,
        int maxSteps,
        HashSet<string> projectedMastered)
    {
        var topic = firstTask.Topic;
        var reachedAssessment = firstTask.Stage is StudyStage.Assessment or StudyStage.Review;

        if (topic.Source.IsModularV4)
        {
            var state = progress.Topics.GetValueOrDefault(topic.Id);
            var following = state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } or { RemedialReturnToInterview: true }
                ? RemainingRemedialSteps(topic, progress, state, firstTask)
                : RemainingModularSteps(topic, progress, state, firstTask);

            foreach (var nextTask in following)
            {
                if (steps.Count >= maxSteps || available <= 0) break;
                if (nextTask.Stage == StudyStage.PracticalLab && nextTask.Minutes > available)
                {
                    if (available >= 10)
                    {
                        var partial = MakePartialLabBlock(nextTask, available);
                        steps.Add(new(partial, ActionableNow: false, "بخش اول آزمایشگاه با باقی‌ماندهٔ زمان امروز"));
                        available = 0;
                    }
                    break;
                }
                if (nextTask.Minutes > available) break;

                steps.Add(new(nextTask, ActionableNow: false, ChainStepReason(nextTask)));
                available -= nextTask.Minutes;
                if (nextTask.Stage is StudyStage.Assessment or StudyStage.Review)
                    reachedAssessment = true;
            }

            if (reachedAssessment)
                projectedMastered.Add(topic.Id);
            return;
        }

        if (firstTask.Stage == StudyStage.Lesson)
        {
            var finishedAllParts = true;
            for (var pos = firstTask.LessonPosition + 1; pos < topic.Source.Sessions.Length; pos++)
            {
                if (steps.Count >= maxSteps) { finishedAllParts = false; break; }
                var nextPart = Task(topic, StudyStage.Lesson, pos);
                if (nextPart.Minutes > available) { finishedAllParts = false; break; }
                steps.Add(new(nextPart, ActionableNow: false, "بخش بعدی همین فصل"));
                available -= nextPart.Minutes;
            }

            if (finishedAllParts && steps.Count < maxSteps)
            {
                var practice = Task(topic, StudyStage.Practice);
                if (practice.Minutes <= available)
                {
                    steps.Add(new(practice, ActionableNow: false, "تمرین هدایت‌شده پس از پایان آموزش"));
                    available -= practice.Minutes;
                    if (steps.Count < maxSteps && topic.CanAssess(progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0))
                    {
                        var assessment = Task(topic, StudyStage.Assessment);
                        if (assessment.Minutes <= available)
                        {
                            var assessReason = topic.Source.JobReady?.Interview is not null
                                ? "شبیه‌ساز مصاحبه برای ثبت تسلط"
                                : "آزمون مستقل برای ثبت تسلط";
                            steps.Add(new(assessment, ActionableNow: false, assessReason));
                            available -= assessment.Minutes;
                            reachedAssessment = true;
                        }
                    }
                }
            }
        }
        else if (firstTask.Stage is StudyStage.Practice or StudyStage.Recovery && steps.Count < maxSteps)
        {
            if (topic.CanAssess(progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0))
            {
                var assessment = Task(topic, StudyStage.Assessment);
                if (assessment.Minutes <= available)
                {
                    var assessReason = topic.Source.JobReady?.Interview is not null
                        ? "شبیه‌ساز مصاحبه پس از تمرین"
                        : "آزمون مستقل پس از تمرین";
                    steps.Add(new(assessment, ActionableNow: false, assessReason));
                    available -= assessment.Minutes;
                    reachedAssessment = true;
                }
            }
        }

        if (reachedAssessment)
            projectedMastered.Add(topic.Id);
    }

    IEnumerable<StudyTask> RemainingRemedialSteps(StudyTopic topic, StudyProgress progress, StudyTopicProgress state, StudyTask startAfter)
    {
        var steps = new List<StudyTask>();
        var yieldedLabIds = new HashSet<string>(StringComparer.Ordinal);
        for (var pos = 0; pos < topic.Source.Sessions.Length; pos++)
        {
            if (topic.Source.Sessions[pos].IsDeprecated) continue;
            var resumeIdx = topic.Source.GetSessionResumeIndex(pos);
            if (state.RemedialLessonResumeIndices.Contains(resumeIdx) && !state.SkippedLessonResumeIndices.Contains(resumeIdx))
                steps.Add(Task(topic, StudyStage.Lesson, pos));

            foreach (var lab in topic.Source.LabsAfterLesson(resumeIdx))
            {
                yieldedLabIds.Add(lab.Id);
                if (!state.RemedialLabIds.Contains(lab.Id) || ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
                steps.Add(Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress));
            }
        }

        foreach (var lab in topic.Source.OrderedPracticalLabs())
        {
            if (yieldedLabIds.Contains(lab.Id)) continue;
            if (!state.RemedialLabIds.Contains(lab.Id) || ProgressMigrator.IsLabDone(progress, state, lab.Id)) continue;
            steps.Add(Task(topic, StudyStage.PracticalLab, 0, lab.Id, progress));
        }

        if (topic.CanAssess(state.Attempts.Count))
            steps.Add(Task(topic, state.EverMastered || state.WeakReviewPending ? StudyStage.Review : StudyStage.Assessment));

        return steps.Where(s => !SameStep(s, startAfter)).ToArray();
    }

    static string ChainStepReason(StudyTask task) => task.Stage switch
    {
        StudyStage.ChapterBriefing => "نقشهٔ سریع فصل",
        StudyStage.Lesson => "بخش بعدی همین فصل",
        StudyStage.PracticalLab => "آزمایشگاه عملی هم‌تراز با درس",
        StudyStage.Assessment or StudyStage.Review => "مصاحبهٔ پایان فصل برای ثبت تسلط",
        _ => "گام بعدی فصل"
    };

    static string PrimaryReason(StudyTask task, StudyProgress progress)
    {
        var state = progress.Topics.GetValueOrDefault(task.Topic.Id);
        if (task.IsPartialLabBlock)
            return $"ادامه آزمایش ({PersianDates.ToPersianDigits(task.Minutes)} از {PersianDates.ToPersianDigits(task.TotalRemainingMinutes)} دقیقه باقیمانده)";
        if (state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 })
            return "مرور هدفمند مبحث مرتبط با سوال ردشده";
        return state?.Open == true
            ? "ادامهٔ مطالعهٔ نیمه‌تمام"
            : state?.WeakReviewPending == true && task.Stage == StudyStage.Review
                ? "مرور تقویتی نمرهٔ پایین (+۳/+۷ روز)"
                : task.Stage switch
                {
                    StudyStage.ChapterBriefing => "آشنایی سریع و نقشهٔ فصل",
                    StudyStage.PracticalLab => "آزمایشگاه عملی هم‌تراز با درس",
                    StudyStage.Review => "زمان مرور رسیده است",
                    StudyStage.Recovery => "تمرین مهارت نیازمند تقویت",
                    StudyStage.Lesson => "درس آماده در مسیر انتخابی",
                    _ => "قدم بعد برای تکمیل هدف"
                };
    }
}
