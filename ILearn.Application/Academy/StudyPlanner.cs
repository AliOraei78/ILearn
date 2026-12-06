namespace ILearn.Application.Academy;

public sealed record StudyTask(StudyTopic Topic, StudyStage Stage, int Minutes, int SuggestedMaximum, int LessonPosition = 0)
{
    public string Key => ProgressKey(Topic.Id, Stage, Stage == StudyStage.Lesson
        ? Topic.Source.GetSessionResumeIndex(LessonPosition)
        : LessonPosition);

    public static string ProgressKey(string id, StudyStage stage, int position) =>
        stage == StudyStage.Lesson && position > 0 ? $"{id}/{stage}/{position}" : $"{id}/{stage}";
}

public sealed record StudyPlannedStep(StudyTask Task, bool ActionableNow, string Reason);

public sealed record StudyCompletedStep(
    string Key,
    StudyTopic? Topic,
    StudyStage Stage,
    int LessonPosition,
    int EstimatedMinutes,
    int LoggedSeconds,
    string Title);

public sealed record StudyDailyPlan(
    DateOnly Date,
    int BudgetMinutes,
    bool IsEmergency,
    IReadOnlyList<StudyCompletedStep> CompletedSteps,
    IReadOnlyList<StudyPlannedStep> RemainingSteps,
    int ExtraOfficialStepsCount)
{
    public int CompletedPlannedCount => CompletedSteps.Count;
    public int RemainingCount => RemainingSteps.Count;
    public int TotalPlannedCount => CompletedSteps.Count + RemainingSteps.Count;
    public int CompletedEstimatedMinutes => CompletedSteps.Sum(s => s.EstimatedMinutes);
    public int RemainingEstimatedMinutes => RemainingSteps.Sum(s => s.Task.Minutes);
    public int TotalEstimatedMinutes => CompletedEstimatedMinutes + RemainingEstimatedMinutes;
    public bool IsRestDay => BudgetMinutes <= 0;
    public bool IsCompleted => !IsRestDay && CompletedPlannedCount >= 1 && RemainingCount == 0;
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

        var credited = new List<(StudyCompletedStep Step, int PriorIndex, int PathIndex, int Sequence)>();
        var totalCompletedOnDate = 0;
        var sequence = 0;

        foreach (var (topicId, state) in progress.Topics)
        {
            var topic = Find(topicId);
            var inActivePath = topic is not null && activePaths.Contains(topic.Path);
            var pathIndex = topic is not null ? Array.IndexOf(settings.Paths, topic.Path) : int.MaxValue;
            if (pathIndex < 0) pathIndex = int.MaxValue;

            foreach (var session in state.Sessions)
            {
                if (session.Date != date || !session.Completed) continue;
                totalCompletedOnDate++;

                var pos = PrerequisiteGraph.SessionPosition(topic, session);
                var key = PrerequisiteGraph.SessionProgressKey(topicId, topic, session);

                var priorIdx = priorPlannedOrder.TryGetValue(key, out var idx) ? idx : int.MaxValue;
                if (!inActivePath && priorIdx == int.MaxValue)
                {
                    sequence++;
                    continue;
                }

                var estimatedMinutes = topic is not null
                    ? Task(topic, session.Stage, pos).Minutes
                    : StudyScheduleSettings.FallbackStageMinutes(session.Stage);
                var step = new StudyCompletedStep(
                    key,
                    topic,
                    session.Stage,
                    session.Stage == StudyStage.Lesson ? pos : 0,
                    estimatedMinutes,
                    session.Seconds,
                    topic?.Title ?? topicId);

                credited.Add((step, priorIdx, pathIndex, sequence++));
            }
        }

        if (budget <= 0)
            return new(date, 0, emergency, [], [], totalCompletedOnDate);

        credited.Sort((a, b) =>
        {
            var c = a.PriorIndex.CompareTo(b.PriorIndex);
            if (c != 0) return c;
            c = a.PathIndex.CompareTo(b.PathIndex);
            if (c != 0) return c;
            c = string.CompareOrdinal(a.Step.Topic?.Id ?? a.Step.Key, b.Step.Topic?.Id ?? b.Step.Key);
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
                if (firstTask.Minutes > remainingAllocation) continue;

                remainingSteps.Add(new(firstTask, ActionableNow: true, PrimaryReason(firstTask, progress)));
                remainingAllocation -= firstTask.Minutes;
                projectedTopics.Add(firstTask.Topic.Id);

                ChainChapter(firstTask, progress, ref remainingAllocation, remainingSteps, maxSteps, projectedMastered);
            }

            while (remainingAllocation > 0 && remainingSteps.Count < maxSteps && projectedMastered.Count > 0)
            {
                var nextTopic = settings.Paths
                    .SelectMany(path => Catalog.Where(topic => topic.Path == path))
                    .FirstOrDefault(topic =>
                        !projectedTopics.Contains(topic.Id) &&
                        progress.Topics.GetValueOrDefault(topic.Id) is not { Mastered: true } and not { WeakReviewPending: true } &&
                        topic.AssessmentVariants > 0 &&
                        graph.Unlocked(topic, progress, projectedMastered));

                if (nextTopic is null) break;

                var startTask = Next(nextTopic, progress, date) ?? Task(nextTopic, StudyStage.Lesson, 0);
                if (startTask.Minutes > remainingAllocation) break;

                projectedTopics.Add(nextTopic.Id);
                remainingSteps.Add(new(startTask, ActionableNow: false, "پس از تسلط بر فصل پیش‌نیاز"));
                remainingAllocation -= startTask.Minutes;
                ChainChapter(startTask, progress, ref remainingAllocation, remainingSteps, maxSteps, projectedMastered);
            }
        }

        // Minimum 1-lesson guarantee for any positive daily time allocation (including emergency mode).
        if (completedPlanned.Count == 0 && remainingSteps.Count == 0 && maxSteps > 0 && candidates.Count > 0)
        {
            var fallback = candidates[0];
            var reason = emergency
                ? "گام اضطراری برای حفظ استمرار امروز"
                : PrimaryReason(fallback, progress);
            remainingSteps.Add(new(fallback, ActionableNow: true, reason));
        }

        return new(date, budget, emergency, completedPlanned, remainingSteps, extraOfficialCount);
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
            var anyCompleted = progress.Topics.Values.Any(t => t.Sessions.Any(s => s.Date == date && s.Completed));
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
                          (selected.Stage != StudyStage.Lesson || state.LessonPosition == selected.LessonPosition);
        var isPlanned = daily.RemainingSteps.Any(step => step.ActionableNow && step.Task.Key == selected.Key);
        var remainingAllocation = Math.Max(0, daily.BudgetMinutes - daily.CompletedEstimatedMinutes);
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
        var remaining = Math.Max(0, budget - daily.CompletedEstimatedMinutes);
        var candidates = OrderedCandidates(progress, date);

        if (daily.IsRestDay)
            return new(EmptyPlanReason.RestDay, budget, remaining, NextTask: candidates.FirstOrDefault());

        if (daily.RemainingSteps.Count > 0)
            return new(EmptyPlanReason.None, budget, remaining, NextTask: daily.RemainingSteps[0].Task);

        if (daily.IsCompleted)
            return new(EmptyPlanReason.DailyLessonsCompleted, budget, remaining, NextTask: candidates.FirstOrDefault());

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
        if (topic.AssessmentVariants == 0) return null;
        if (state is { WeakReviewPending: true, ReviewOn: { } weakDue })
            return availableAssessment && weakDue <= date ? Task(topic, StudyStage.Review) : null;
        if (state?.Mastered == true)
            return availableAssessment && state.ReviewOn is { } due && due <= date ? Task(topic, StudyStage.Review) : null;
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

    public StudyTask Task(StudyTopic topic, StudyStage stage, int lessonPosition = 0)
    {
        if (stage == StudyStage.Lesson)
            lessonPosition = Math.Clamp(lessonPosition, 0, topic.Source.Sessions.Length - 1);
        var minutes = stage switch
        {
            StudyStage.Lesson => Math.Clamp((topic.Source.Sessions[lessonPosition].Text.Length + 349) / 350, 3, 12),
            StudyStage.Practice or StudyStage.Recovery => 3,
            StudyStage.Assessment or StudyStage.Review when topic.Source.JobReady?.Interview is not null => 8,
            _ => 2
        };
        return new(topic, stage, minutes, (int)Math.Ceiling(minutes * suggestedMaximumMultiplier),
            stage == StudyStage.Lesson ? lessonPosition : 0);
    }

    IReadOnlyList<StudyTask> OrderedCandidates(StudyProgress progress, DateOnly date)
    {
        if (progress.Settings is not { } settings) return [];
        return settings.Paths.SelectMany(path => Catalog.Where(topic => topic.Path == path))
            .Where(topic => Unlocked(topic, progress))
            .Select(topic => Next(topic, progress, date))
            .OfType<StudyTask>()
            .OrderBy(task => progress.Topics.GetValueOrDefault(task.Topic.Id)?.Open == true ? 0 :
                task.Stage is StudyStage.Review or StudyStage.Recovery ? 1 :
                progress.Topics.ContainsKey(task.Topic.Id) ? 2 : 3)
            .ToArray();
    }

    void ChainChapter(
        StudyTask firstTask,
        StudyProgress progress,
        ref int available,
        List<StudyPlannedStep> steps,
        int maxSteps,
        HashSet<string> projectedMastered)
    {
        var topic = firstTask.Topic;
        var reachedAssessment = firstTask.Stage is StudyStage.Assessment or StudyStage.Review;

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

    static string PrimaryReason(StudyTask task, StudyProgress progress) =>
        progress.Topics.GetValueOrDefault(task.Topic.Id)?.Open == true
            ? "ادامهٔ مطالعهٔ نیمه‌تمام"
            : progress.Topics.GetValueOrDefault(task.Topic.Id)?.WeakReviewPending == true && task.Stage == StudyStage.Review
                ? "مرور تقویتی نمرهٔ پایین (+۳/+۷ روز)"
                : task.Stage switch
                {
                    StudyStage.Review => "زمان مرور رسیده است",
                    StudyStage.Recovery => "تمرین مهارت نیازمند تقویت",
                    StudyStage.Lesson => "درس آماده در مسیر انتخابی",
                    _ => "قدم بعد برای تکمیل هدف"
                };
}
