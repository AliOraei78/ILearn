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
    public const int DefaultEmergencyMinutes = 2;
    public const int MinEmergencyMinutes = 1;
    public const int MaxEmergencyMinutes = 120;

    public int PathLimit { get; } = pathLimit;
    public IReadOnlyList<StudyTopic> Catalog { get; } = catalog;
    readonly IReadOnlyDictionary<string, StudyTopic> byId = catalog.ToDictionary(topic => topic.Id, StringComparer.Ordinal);

    public StudyTopic? Find(string id) => byId.GetValueOrDefault(id);

    public static int EffectiveEmergencyMinutes(StudySettings? settings) =>
        settings is { EmergencyMinutes: >= MinEmergencyMinutes and <= MaxEmergencyMinutes }
            ? settings.EmergencyMinutes
            : DefaultEmergencyMinutes;

    public static bool IsEmergencyActive(StudyProgress progress, DateOnly date) =>
        progress.Days.GetValueOrDefault(date)?.EmergencyMode == true;

    public static int BaseBudget(StudySettings settings, DayOfWeek day) =>
        settings.WeekdayMinutes.GetValueOrDefault(day, settings.DailyMinutes);

    public static int Budget(StudyProgress progress, DateOnly date)
    {
        if (progress.Settings is not { } settings) return 0;
        if (progress.Days.TryGetValue(date, out var day) && day.EmergencyMode)
            return day.EmergencyMinutes is >= MinEmergencyMinutes and <= MaxEmergencyMinutes
                ? day.EmergencyMinutes.Value
                : EffectiveEmergencyMinutes(settings);
        return progress.Overrides.GetValueOrDefault(date, BaseBudget(settings, date.DayOfWeek));
    }

    public static int RemainingMinutes(StudyProgress progress, DateOnly date, DateTimeOffset now) =>
        Math.Max(0, Budget(progress, date) - (int)Math.Ceiling(SecondsUsed(progress, date, now) / 60d));

    public static int FallbackStageMinutes(StudyStage stage) => stage switch
    {
        StudyStage.Lesson => 4,
        StudyStage.Practice or StudyStage.Recovery => 3,
        _ => 2
    };

    public int CompletedEstimatedMinutes(StudyProgress progress, DateOnly date) =>
        progress.Topics.Sum(pair =>
        {
            var topic = Find(pair.Key);
            return pair.Value.Sessions
                .Where(session => session.Date == date && session.Completed)
                .Sum(session => topic is not null
                    ? Task(topic, session.Stage,
                        session.Stage == StudyStage.Lesson && session.LessonResumeIndex is { } resumeIndex
                            ? topic.Source.GetSessionPosition(resumeIndex)
                            : session.LessonPosition).Minutes
                    : FallbackStageMinutes(session.Stage));
        });

    public int RemainingMinutesFor(StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        var daily = BuildDailyPlan(progress, date);
        return Math.Max(0, daily.BudgetMinutes - daily.CompletedEstimatedMinutes);
    }

    public void Configure(StudyProgress progress, StudySettings settings)
    {
        if (settings.Paths.Length == 0 || settings.Paths.Length > PathLimit ||
            settings.Paths.Distinct().Count() != settings.Paths.Length ||
            settings.Paths.Any(path => !Catalog.Any(topic => topic.Path == path)))
            throw new ArgumentException("مسیرهای یادگیری معتبر را به‌ترتیب اولویت انتخاب کن.");
        ValidateMinutes(settings.DailyMinutes);
        if (settings.EmergencyMinutes == 0) settings.EmergencyMinutes = DefaultEmergencyMinutes;
        ValidateEmergencyMinutes(settings.EmergencyMinutes);
        if (settings.GrowthLimit is { } limit) ValidateMinutes(limit);
        foreach (var minutes in settings.WeekdayMinutes.Values) ValidateMinutes(minutes);
        if (settings.Goal.Length > 250 || settings.LongTermGoal.Length > 250)
            throw new ArgumentException("برای هر هدف حداکثر ۲۵۰ نویسه بنویس.");
        progress.Settings = settings;
    }

    public static bool MigrateLegacyAcademyToCore(
        Progress progress,
        IReadOnlyList<string> corePaths,
        IReadOnlySet<string> coreTopicIds)
    {
        if (progress.Study.Settings is not { } settings || corePaths.Count == 0)
            return false;
        var coreSet = corePaths.ToHashSet(StringComparer.Ordinal);
        var kept = settings.Paths.Where(coreSet.Contains).Distinct(StringComparer.Ordinal).ToArray();
        if (kept.Length == settings.Paths.Length && kept.Length > 0)
            return false;

        settings.Paths = kept.Length > 0 ? kept : [corePaths[0]];

        foreach (var topicId in progress.Study.Topics.Keys.Where(id => !coreTopicIds.Contains(id)).ToArray())
            progress.Study.Topics.Remove(topicId);

        var coreSessionDates = progress.Study.Topics.Values
            .SelectMany(state => state.Sessions.Select(session => session.Date))
            .ToHashSet();

        foreach (var date in progress.Study.Days.Keys.Where(d => !coreSessionDates.Contains(d)).ToArray())
            progress.Study.Days.Remove(date);

        if (coreSessionDates.Count == 0)
            progress.Study.Overrides.Clear();

        progress.Entries.Clear();
        progress.Positions.Clear();
        progress.IntroductionsRead.Clear();
        progress.IntroductionSessions.Clear();
        progress.Lesson = "";
        progress.Position = 0;
        progress.CodeRoomExercise = "";
        progress.InterviewQuestion = "";

        return true;
    }

    public static void ActivateEmergency(StudyProgress progress, DateOnly date, int? customMinutes = null)
    {
        if (progress.Settings is null)
            throw new InvalidOperationException("ابتدا برنامهٔ یادگیری را تنظیم کن.");
        if (customMinutes is { } custom)
        {
            ValidateEmergencyMinutes(custom);
            progress.Settings.EmergencyMinutes = custom;
        }
        var minutes = EffectiveEmergencyMinutes(progress.Settings);
        var day = Day(progress, date);
        day.EmergencyMode = true;
        day.EmergencyMinutes = minutes;
        progress.Overrides.Remove(date);
    }

    public static void DeactivateEmergency(StudyProgress progress, DateOnly date)
    {
        if (progress.Days.TryGetValue(date, out var day))
        {
            day.EmergencyMode = false;
            day.EmergencyMinutes = null;
            day.Completed = false;
        }
        progress.Overrides.Remove(date);
    }

    public static void SetEmergencyMinutes(StudyProgress progress, DateOnly date, int minutes)
    {
        ValidateEmergencyMinutes(minutes);
        if (progress.Settings is { } settings)
            settings.EmergencyMinutes = minutes;
        if (progress.Days.TryGetValue(date, out var day) && day.EmergencyMode)
        {
            day.EmergencyMinutes = minutes;
            day.Completed = false;
        }
    }

    public static void Override(StudyProgress progress, DateOnly date, int? minutes)
    {
        if (progress.Days.TryGetValue(date, out var day))
        {
            day.EmergencyMode = false;
            day.EmergencyMinutes = null;
            day.Completed = false;
        }
        if (minutes is null) progress.Overrides.Remove(date);
        else
        {
            ValidateMinutes(minutes.Value);
            progress.Overrides[date] = minutes.Value;
        }
    }

    public bool Unlocked(StudyTopic topic, StudyProgress progress)
    {
        var visited = new HashSet<string>(StringComparer.Ordinal);
        bool Check(StudyTopic current) => current.Prerequisites.All(id =>
            progress.Topics.GetValueOrDefault(id) is { Mastered: true } or { WeakReviewPending: true } &&
            byId.TryGetValue(id, out var parent) &&
            (!visited.Add(id) || Check(parent)));
        return Check(topic);
    }

    public IReadOnlyList<StudyTopic> BlockingPrerequisites(StudyTopic topic, StudyProgress progress) =>
        topic.Prerequisites
            .Where(id => progress.Topics.GetValueOrDefault(id) is not { Mastered: true } and not { WeakReviewPending: true } && byId.ContainsKey(id))
            .Select(id => byId[id])
            .ToArray();

    public IReadOnlyList<StudyTopic> RootPrerequisites(StudyTopic topic, StudyProgress progress)
    {
        var roots = new List<StudyTopic>();
        var visited = new HashSet<string>(StringComparer.Ordinal);

        void Walk(StudyTopic current)
        {
            foreach (var id in current.Prerequisites)
            {
                if (progress.Topics.GetValueOrDefault(id) is { Mastered: true } or { WeakReviewPending: true } || !byId.TryGetValue(id, out var parent))
                    continue;
                if (!visited.Add(id)) continue;
                var parentUnmet = parent.Prerequisites
                    .Any(grandId => progress.Topics.GetValueOrDefault(grandId) is not { Mastered: true } and not { WeakReviewPending: true });
                if (!parentUnmet)
                    roots.Add(parent);
                else
                    Walk(parent);
            }
        }

        Walk(topic);
        return roots;
    }

    public CourseReadinessInfo CourseReadiness(string courseId, StudyProgress progress)
    {
        var chapters = Catalog.Where(topic => topic.Path == courseId).ToArray();
        var mastered = chapters.Count(topic => progress.Topics.GetValueOrDefault(topic.Id)?.Mastered == true);
        var unlocked = chapters.Count(topic => Unlocked(topic, progress));
        var available = chapters.Count(topic =>
            progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true && Unlocked(topic, progress));

        var firstBlocked = available > 0
            ? null
            : chapters.FirstOrDefault(topic =>
                progress.Topics.GetValueOrDefault(topic.Id)?.Mastered != true && !Unlocked(topic, progress));

        var immediate = firstBlocked is null ? [] : BlockingPrerequisites(firstBlocked, progress);
        var roots = firstBlocked is null ? [] : RootPrerequisites(firstBlocked, progress);
        var requiredCourses = new List<string>();
        var visited = new HashSet<string>(StringComparer.Ordinal);

        void CollectExternalCourses(StudyTopic current)
        {
            foreach (var id in current.Prerequisites)
            {
                if (progress.Topics.GetValueOrDefault(id) is { Mastered: true } or { WeakReviewPending: true } || !byId.TryGetValue(id, out var parent))
                    continue;
                if (!visited.Add(id)) continue;
                if (parent.Path != courseId && !requiredCourses.Contains(parent.Path, StringComparer.Ordinal))
                    requiredCourses.Add(parent.Path);
                CollectExternalCourses(parent);
            }
        }

        if (firstBlocked is not null)
            CollectExternalCourses(firstBlocked);

        return new(
            courseId,
            chapters.Length,
            mastered,
            unlocked,
            available,
            requiredCourses,
            firstBlocked,
            immediate,
            roots);
    }

    public StudyDailyPlan BuildDailyPlan(StudyProgress progress, DateOnly date, int maxSteps = 24)
    {
        if (progress.Settings is not { } settings)
            return new(date, 0, false, [], [], 0);

        var emergency = IsEmergencyActive(progress, date);
        var budget = Budget(progress, date);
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

                var pos = session.Stage == StudyStage.Lesson && session.LessonResumeIndex is { } resumeIndex && topic is not null
                    ? topic.Source.GetSessionPosition(resumeIndex)
                    : session.LessonPosition;
                if (session.Stage == StudyStage.Lesson && topic is not null)
                    pos = Math.Clamp(pos, 0, topic.Source.Sessions.Length - 1);

                var resume = session.Stage == StudyStage.Lesson
                    ? (session.LessonResumeIndex ?? (topic is not null ? topic.Source.GetSessionResumeIndex(pos) : pos))
                    : 0;
                var key = StudyTask.ProgressKey(topicId, session.Stage, resume);

                var priorIdx = priorPlannedOrder.TryGetValue(key, out var idx) ? idx : int.MaxValue;
                if (!inActivePath && priorIdx == int.MaxValue)
                {
                    sequence++;
                    continue;
                }

                var estimatedMinutes = topic is not null
                    ? Task(topic, session.Stage, pos).Minutes
                    : FallbackStageMinutes(session.Stage);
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
                        UnlockedWithProjected(topic, progress, projectedMastered));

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

        var day = Day(progress, date);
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

    public IReadOnlyList<StudyPlannedStep> ProjectDay(StudyProgress progress, DateOnly date, DateTimeOffset now, int maxSteps = 12) =>
        BuildDailyPlan(progress, date, maxSteps).RemainingSteps;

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
            StudySessionEngine.EffectiveMode(state) == TopicStudyMode.Review)
            stage = StudyStage.Assessment;
        if (stage is StudyStage.Assessment or StudyStage.Placement && !availableAssessment) return null;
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

    public static int TaskSecondsUsedToday(StudyProgress progress, StudyTask task, DateOnly date, DateTimeOffset now)
    {
        if (!progress.Topics.TryGetValue(task.Topic.Id, out var state)) return 0;
        var targetResume = task.Stage == StudyStage.Lesson
            ? task.Topic.Source.GetSessionResumeIndex(task.LessonPosition)
            : 0;
        var logged = state.Sessions
            .Where(s => s.Date == date && s.Stage == task.Stage &&
                (task.Stage != StudyStage.Lesson ||
                 (s.LessonResumeIndex ?? task.Topic.Source.GetSessionResumeIndex(s.LessonPosition)) == targetResume))
            .Sum(s => s.Seconds);
        var active = state.ActiveOn == date && state.Stage == task.Stage &&
            (task.Stage != StudyStage.Lesson || state.LessonPosition == task.LessonPosition)
            ? StudySessionEngine.Elapsed(state, now)
            : 0;
        return logged + active;
    }

    public static int EffectiveMinutes(StudyProgress progress, StudyTask task, DateOnly date, DateTimeOffset now, int available)
    {
        var state = progress.Topics.GetValueOrDefault(task.Topic.Id);
        if (state is not { Open: true } || state.Stage != task.Stage ||
            (task.Stage == StudyStage.Lesson && state.LessonPosition != task.LessonPosition))
            return task.Minutes;
        var spentMinutes = (int)Math.Ceiling(TaskSecondsUsedToday(progress, task, date, now) / 60d);
        var remaining = Math.Max(1, task.Minutes - spentMinutes);
        return available > 0 ? Math.Min(remaining, available) : remaining;
    }

    public static void RememberPlan(StudyProgress progress, DateOnly date, IEnumerable<StudyTask> tasks)
    {
        var day = Day(progress, date);
        var completed = progress.Topics.SelectMany(pair => pair.Value.Sessions
                .Where(session => session.Date == date && session.Completed)
                .Select(session => StudyTask.ProgressKey(pair.Key, session.Stage, session.LessonResumeIndex ?? session.LessonPosition)))
            .ToHashSet();
        day.Planned = [.. day.Planned.Where(completed.Contains).Concat(tasks.Select(task => task.Key)).Distinct()];
        day.PlannedMinutes = Budget(progress, date);
    }

    public static StudyDay Day(StudyProgress progress, DateOnly date)
    {
        if (!progress.Days.TryGetValue(date, out var day)) progress.Days[date] = day = new();
        return day;
    }

    public static int SecondsUsed(StudyProgress progress, DateOnly date, DateTimeOffset now) =>
        progress.Topics.Values.Sum(state => state.Sessions.Where(s => s.Date == date).Sum(s => s.Seconds) +
            (state.ActiveOn == date ? StudySessionEngine.Elapsed(state, now) : 0));

    public static void ValidateMinutes(int minutes)
    {
        if (minutes is < 0 or > 24 * 60) throw new ArgumentException("بودجه باید بین صفر و ۱۴۴۰ دقیقه باشد.");
    }

    public static void ValidateEmergencyMinutes(int minutes)
    {
        if (minutes is < MinEmergencyMinutes or > MaxEmergencyMinutes)
            throw new ArgumentException("تایم اضطراری باید بین ۱ تا ۱۲۰ دقیقه باشد.");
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
        var reachedAssessment = firstTask.Stage is StudyStage.Assessment or StudyStage.Placement or StudyStage.Review;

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

    bool UnlockedWithProjected(StudyTopic topic, StudyProgress progress, HashSet<string> projectedMastered)
    {
        var visited = new HashSet<string>(StringComparer.Ordinal);
        bool Check(StudyTopic current) => current.Prerequisites.All(id =>
            (progress.Topics.GetValueOrDefault(id) is { Mastered: true } or { WeakReviewPending: true } || projectedMastered.Contains(id)) &&
            byId.TryGetValue(id, out var parent) &&
            (!visited.Add(id) || Check(parent)));
        return Check(topic);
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
