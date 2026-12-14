using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Builds, synchronizes, and selects daily budget-fitted study plans from candidate steps.</summary>
internal static class DailyPlanBuilder
{
    public static StudyDailyPlan BuildDailyPlan(
        IReadOnlyList<StudyTopic> catalog,
        IReadOnlyDictionary<string, int> catalogOrder,
        PrerequisiteGraph graph,
        StudyProgress progress,
        DateOnly date,
        int maxSteps,
        double suggestedMaximumMultiplier)
    {
        if (progress.Settings is not { } settings)
            return new(date, 0, false, [], [], 0);

        var emergency = StudyScheduleSettings.IsEmergencyActive(progress, date);
        var budget = StudyScheduleSettings.Budget(progress, date);
        var (completedPlanned, restDayCount, totalCreditedMinutes, extraOfficialCount) =
            CollectCompletedSteps(graph, catalogOrder, progress, settings, date, budget, suggestedMaximumMultiplier);

        if (budget <= 0)
            return new(date, 0, emergency, [], [], restDayCount, 0);

        var remainingAllocation = Math.Max(0, budget - totalCreditedMinutes);
        var remainingSteps = new List<StudyPlannedStep>();
        var candidates = CandidatePrioritizer.OrderCandidates(catalog, catalogOrder, graph, progress, date, suggestedMaximumMultiplier);
        var projectedTopics = new HashSet<string>(StringComparer.Ordinal);
        var projectedMastered = new HashSet<string>(StringComparer.Ordinal);

        if (remainingAllocation > 0)
        {
            AllocateImmediateCandidates(
                candidates, progress, emergency, maxSteps, suggestedMaximumMultiplier,
                completedPlanned.Count, ref remainingAllocation, remainingSteps, projectedTopics, projectedMastered);

            AllocateUnlockedFollowOnTopics(
                catalog, graph, settings, progress, date, maxSteps, suggestedMaximumMultiplier,
                ref remainingAllocation, remainingSteps, projectedTopics, projectedMastered);
        }

        // Minimum 1-lesson guarantee for any positive daily time allocation (including emergency mode).
        if (completedPlanned.Count == 0 && remainingSteps.Count == 0 && maxSteps > 0 && candidates.Count > 0)
        {
            var fallback = candidates[0];
            if (fallback.Stage == StudyStage.PracticalLab && remainingAllocation > 0 && fallback.Minutes > remainingAllocation)
                fallback = ModularStepSequencer.MakePartialLabBlock(fallback, remainingAllocation, suggestedMaximumMultiplier);

            var reason = emergency
                ? "گام اضطراری برای حفظ استمرار امروز"
                : ModularStepSequencer.PrimaryReason(fallback, progress);
            remainingSteps.Add(new(fallback, ActionableNow: true, reason));
        }

        return new(date, budget, emergency, completedPlanned, remainingSteps, extraOfficialCount, totalCreditedMinutes);
    }

    public static StudyDailyPlan SyncDayPlan(
        IReadOnlyList<StudyTopic> catalog,
        IReadOnlyDictionary<string, int> catalogOrder,
        PrerequisiteGraph graph,
        StudyProgress progress,
        DateOnly date,
        double suggestedMaximumMultiplier)
    {
        var daily = BuildDailyPlan(catalog, catalogOrder, graph, progress, date, 24, suggestedMaximumMultiplier);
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

    public static IReadOnlyList<StudyTask> Plan(
        IReadOnlyList<StudyTopic> catalog,
        IReadOnlyDictionary<string, int> catalogOrder,
        PrerequisiteGraph graph,
        StudyProgress progress,
        DateOnly date,
        double suggestedMaximumMultiplier,
        StudyTask? selected = null)
    {
        if (progress.Settings is null) return [];
        var daily = BuildDailyPlan(catalog, catalogOrder, graph, progress, date, 24, suggestedMaximumMultiplier);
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
        foreach (var task in CandidatePrioritizer.OrderCandidates(catalog, catalogOrder, graph, progress, date, suggestedMaximumMultiplier))
        {
            if (task.Topic.Id == selected.Topic.Id) continue;
            if (task.Minutes > remaining) continue;
            result.Add(task);
            remaining -= task.Minutes;
        }
        return result;
    }

    static (List<StudyCompletedStep> CompletedPlanned, int RestDayKeysCount, int TotalCreditedMinutes, int ExtraOfficialCount) CollectCompletedSteps(
        PrerequisiteGraph graph,
        IReadOnlyDictionary<string, int> catalogOrder,
        StudyProgress progress,
        StudySettings settings,
        DateOnly date,
        int budget,
        double suggestedMaximumMultiplier)
    {
        var activePaths = settings.Paths.ToHashSet(StringComparer.Ordinal);
        var priorPlanned = progress.Days.GetValueOrDefault(date)?.Planned ?? [];
        var priorPlannedOrder = new Dictionary<string, int>(StringComparer.Ordinal);
        for (var i = 0; i < priorPlanned.Count; i++)
            priorPlannedOrder.TryAdd(priorPlanned[i], i);

        var creditedByKey = new Dictionary<string, (StudyCompletedStep Step, int PriorIndex, int PathIndex, int CatalogIndex, int StageOrder, int Sequence)>(StringComparer.Ordinal);
        var restDayKeys = new HashSet<string>(StringComparer.Ordinal);
        var sequence = 0;

        foreach (var (topicId, state) in progress.Topics)
        {
            var topic = graph.Find(topicId);
            var inActivePath = topic is not null && activePaths.Contains(topic.Path);
            var pathIndex = topic is not null ? Array.IndexOf(settings.Paths, topic.Path) : int.MaxValue;
            if (pathIndex < 0) pathIndex = int.MaxValue;
            var topicCatalogIdx = catalogOrder.GetValueOrDefault(topicId, int.MaxValue);

            foreach (var session in state.Sessions)
            {
                if (!session.CountsTowardDailyBudget) continue;
                var isCredited = session.Completed || (session.Stage == StudyStage.PracticalLab && session.CreditedMinutes > 0);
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
                        ? ModularStepSequencer.Task(topic, session.Stage, suggestedMaximumMultiplier, pos, session.LabId).Minutes
                        : StudyScheduleSettings.FallbackStageMinutes(session.Stage);
                var stageOrder = ModularStepSequencer.StageSortOrder(topic, session.Stage, pos, session.LabId);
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
                        key, topic, session.Stage, session.Stage == StudyStage.Lesson ? pos : 0,
                        estimatedMinutes, session.Seconds, topic?.Title ?? topicId,
                        IsPartial: !session.Completed, LabId: session.LabId);
                    creditedByKey[key] = (step, priorIdx, pathIndex, topicCatalogIdx, stageOrder, seq);
                }
            }
        }

        if (budget <= 0)
            return ([], restDayKeys.Count, 0, 0);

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

        return (completedPlanned, restDayKeys.Count, totalCreditedMinutes, extraOfficialCount);
    }

    static void AllocateImmediateCandidates(
        IReadOnlyList<StudyTask> candidates,
        StudyProgress progress,
        bool emergency,
        int maxSteps,
        double suggestedMaximumMultiplier,
        int completedCount,
        ref int remainingAllocation,
        List<StudyPlannedStep> remainingSteps,
        HashSet<string> projectedTopics,
        HashSet<string> projectedMastered)
    {
        foreach (var firstTask in candidates)
        {
            if (remainingAllocation <= 0 || remainingSteps.Count >= maxSteps) break;
            if (firstTask.Minutes > remainingAllocation)
            {
                var isInProgressLab = firstTask.Stage == StudyStage.PracticalLab &&
                    ModularStepSequencer.HasMeaningfulLabProgress(firstTask.Topic, firstTask.LabId, progress);
                if (firstTask.Stage == StudyStage.PracticalLab && (remainingAllocation >= 10 || isInProgressLab))
                {
                    var partial = ModularStepSequencer.MakePartialLabBlock(firstTask, remainingAllocation, suggestedMaximumMultiplier);
                    var partialReason = emergency && completedCount == 0 && remainingSteps.Count == 0
                        ? "گام اضطراری برای حفظ استمرار امروز"
                        : ModularStepSequencer.PrimaryReason(partial, progress);
                    remainingSteps.Add(new(partial, ActionableNow: true, partialReason));
                    remainingAllocation = 0;
                }
                // Either minimum 1-step fallback will run below (when nothing is planned/completed yet),
                // or we intentionally stop here instead of leaking 5-9m into another chapter's briefing.
                projectedTopics.Add(firstTask.Topic.Id);
                break;
            }

            remainingSteps.Add(new(firstTask, ActionableNow: true, ModularStepSequencer.PrimaryReason(firstTask, progress)));
            remainingAllocation -= firstTask.Minutes;
            projectedTopics.Add(firstTask.Topic.Id);

            ChainChapter(firstTask, progress, ref remainingAllocation, remainingSteps, maxSteps, suggestedMaximumMultiplier, projectedMastered);
            if (!projectedMastered.Contains(firstTask.Topic.Id))
                break;
        }
    }

    static void AllocateUnlockedFollowOnTopics(
        IReadOnlyList<StudyTopic> catalog,
        PrerequisiteGraph graph,
        StudySettings settings,
        StudyProgress progress,
        DateOnly date,
        int maxSteps,
        double suggestedMaximumMultiplier,
        ref int remainingAllocation,
        List<StudyPlannedStep> remainingSteps,
        HashSet<string> projectedTopics,
        HashSet<string> projectedMastered)
    {
        while (remainingAllocation > 0 && remainingSteps.Count < maxSteps && projectedMastered.Count > 0)
        {
            var nextTopic = settings.Paths
                .SelectMany(path => catalog.Where(topic => topic.Path == path))
                .FirstOrDefault(topic =>
                    !projectedTopics.Contains(topic.Id) &&
                    progress.Topics.GetValueOrDefault(topic.Id) is not { Mastered: true } and not { Skipped: true } and not { WeakReviewPending: true } &&
                    topic.CanAssess(progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0) &&
                    graph.Unlocked(topic, progress, projectedMastered));

            if (nextTopic is null) break;

            var startTask = ModularStepSequencer.Next(nextTopic, progress, date, suggestedMaximumMultiplier)
                ?? ModularStepSequencer.Task(nextTopic,
                    nextTopic.Source.IsModularV4 ? StudyStage.ChapterBriefing : StudyStage.Lesson,
                    suggestedMaximumMultiplier, 0);
            if (startTask.Minutes > remainingAllocation)
            {
                if (startTask.Stage == StudyStage.PracticalLab && remainingAllocation >= 10)
                {
                    var partial = ModularStepSequencer.MakePartialLabBlock(startTask, remainingAllocation, suggestedMaximumMultiplier);
                    remainingSteps.Add(new(partial, ActionableNow: false, "ادامه آزمایشگاه پس از تسلط بر فصل پیش‌نیاز"));
                    remainingAllocation = 0;
                }
                projectedTopics.Add(nextTopic.Id);
                break;
            }

            projectedTopics.Add(nextTopic.Id);
            remainingSteps.Add(new(startTask, ActionableNow: false, "پس از تسلط بر فصل پیش‌نیاز"));
            remainingAllocation -= startTask.Minutes;
            ChainChapter(startTask, progress, ref remainingAllocation, remainingSteps, maxSteps, suggestedMaximumMultiplier, projectedMastered);
            if (!projectedMastered.Contains(nextTopic.Id))
                break;
        }
    }

    static void ChainChapter(
        StudyTask firstTask,
        StudyProgress progress,
        ref int available,
        List<StudyPlannedStep> steps,
        int maxSteps,
        double suggestedMaximumMultiplier,
        HashSet<string> projectedMastered)
    {
        var topic = firstTask.Topic;
        var reachedAssessment = firstTask.Stage is StudyStage.Assessment or StudyStage.Review;

        if (topic.Source.IsModularV4)
        {
            var state = progress.Topics.GetValueOrDefault(topic.Id);
            var following = state is { RemedialLessonResumeIndices.Count: > 0 } or { RemedialLabIds.Count: > 0 } or { RemedialReturnToInterview: true }
                ? ModularStepSequencer.RemainingRemedialSteps(topic, progress, state, firstTask, suggestedMaximumMultiplier)
                : ModularStepSequencer.RemainingModularSteps(topic, progress, state, firstTask, suggestedMaximumMultiplier);

            foreach (var nextTask in following)
            {
                if (steps.Count >= maxSteps || available <= 0) break;
                if (nextTask.Stage == StudyStage.PracticalLab && nextTask.Minutes > available)
                {
                    if (available >= 10)
                    {
                        var partial = ModularStepSequencer.MakePartialLabBlock(nextTask, available, suggestedMaximumMultiplier);
                        steps.Add(new(partial, ActionableNow: false, "بخش اول آزمایشگاه با باقی‌ماندهٔ زمان امروز"));
                        available = 0;
                    }
                    break;
                }
                if (nextTask.Minutes > available) break;

                steps.Add(new(nextTask, ActionableNow: false, ModularStepSequencer.ChainStepReason(nextTask)));
                available -= nextTask.Minutes;
                if (nextTask.Stage is StudyStage.Assessment or StudyStage.Review)
                    reachedAssessment = true;
            }

            if (reachedAssessment)
                projectedMastered.Add(topic.Id);
            return;
        }

        ChainClassicChapter(firstTask, topic, progress, ref available, steps, maxSteps, suggestedMaximumMultiplier, projectedMastered, ref reachedAssessment);
    }

    static void ChainClassicChapter(
        StudyTask firstTask,
        StudyTopic topic,
        StudyProgress progress,
        ref int available,
        List<StudyPlannedStep> steps,
        int maxSteps,
        double suggestedMaximumMultiplier,
        HashSet<string> projectedMastered,
        ref bool reachedAssessment)
    {
        if (firstTask.Stage == StudyStage.Lesson)
        {
            var finishedAllParts = true;
            for (var pos = firstTask.LessonPosition + 1; pos < topic.Source.Sessions.Length; pos++)
            {
                if (steps.Count >= maxSteps) { finishedAllParts = false; break; }
                var nextPart = ModularStepSequencer.Task(topic, StudyStage.Lesson, suggestedMaximumMultiplier, pos);
                if (nextPart.Minutes > available) { finishedAllParts = false; break; }
                steps.Add(new(nextPart, ActionableNow: false, "بخش بعدی همین فصل"));
                available -= nextPart.Minutes;
            }

            if (finishedAllParts && steps.Count < maxSteps)
            {
                var practice = ModularStepSequencer.Task(topic, StudyStage.Practice, suggestedMaximumMultiplier);
                if (practice.Minutes <= available)
                {
                    steps.Add(new(practice, ActionableNow: false, "تمرین هدایت‌شده پس از پایان آموزش"));
                    available -= practice.Minutes;
                    TryAddClassicAssessment(topic, progress, ref available, steps, maxSteps, suggestedMaximumMultiplier,
                        "شبیه‌ساز مصاحبه برای ثبت تسلط", "آزمون مستقل برای ثبت تسلط", ref reachedAssessment);
                }
            }
        }
        else if (firstTask.Stage is StudyStage.Practice or StudyStage.Recovery && steps.Count < maxSteps)
        {
            TryAddClassicAssessment(topic, progress, ref available, steps, maxSteps, suggestedMaximumMultiplier,
                "شبیه‌ساز مصاحبه پس از تمرین", "آزمون مستقل پس از تمرین", ref reachedAssessment);
        }

        if (reachedAssessment)
            projectedMastered.Add(topic.Id);
    }

    static void TryAddClassicAssessment(
        StudyTopic topic,
        StudyProgress progress,
        ref int available,
        List<StudyPlannedStep> steps,
        int maxSteps,
        double suggestedMaximumMultiplier,
        string interviewReason,
        string quizReason,
        ref bool reachedAssessment)
    {
        if (steps.Count >= maxSteps || !topic.CanAssess(progress.Topics.GetValueOrDefault(topic.Id)?.Attempts.Count ?? 0))
            return;
        var assessment = ModularStepSequencer.Task(topic, StudyStage.Assessment, suggestedMaximumMultiplier);
        if (assessment.Minutes > available) return;
        steps.Add(new(assessment, ActionableNow: false,
            topic.Source.JobReady?.Interview is not null ? interviewReason : quizReason));
        available -= assessment.Minutes;
        reachedAssessment = true;
    }
}
