namespace ILearn.Application.Academy;

public sealed record StudyStartOptions(
    bool Placement = false,
    bool AllowOutsideBudget = false,
    bool AllowOutsideActivePaths = false,
    int? LessonPosition = null);

public enum StudyFreeMode { Practice, SelfTest }

public sealed class StudySessionEngine(StudyPlanner planner, int passScore = 80)
{
    public int PassScore { get; } = passScore;

    public bool CanStartPlacement(StudyTopic topic, StudyProgress progress, DateOnly date) =>
        topic.Source.JobReady is null &&
        planner.Unlocked(topic, progress) &&
        planner.Next(topic, progress, date)?.Stage == StudyStage.Lesson &&
        progress.Topics.GetValueOrDefault(topic.Id) is not { Attempts.Count: > 0 } and not { Mastered: true };

    public StudyTopicProgress Start(StudyProgress progress, StudyTopic topic, DateOnly date, DateTimeOffset now,
        bool placement = false) =>
        Start(progress, topic, date, now, new StudyStartOptions(Placement: placement));

    public StudyTopicProgress Start(StudyProgress progress, StudyTopic topic, DateOnly date, DateTimeOffset now,
        StudyStartOptions options)
    {
        if (!planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این درس را کامل کن.");
        if (!options.AllowOutsideActivePaths && progress.Settings?.Paths.Contains(topic.Path) != true)
            throw new InvalidOperationException("ابتدا مسیر و پیش‌نیازهای این درس را کامل کن.");

        var task = planner.Next(topic, progress, date);
        if (task is null && !options.Placement && progress.Topics.GetValueOrDefault(topic.Id) is { WeakReviewPending: true })
            task = planner.Task(topic, StudyStage.Review);
        if (options.Placement && topic.Source.JobReady is not null)
            throw new InvalidOperationException("برای مبحث‌های مسیر سریع، تعیین سطح یکپارچهٔ دوره فعال است و ارزیابی رسمی از شبیه‌ساز انجام می‌شود.");
        if (options.Placement && task?.Stage == StudyStage.Lesson &&
            progress.Topics.GetValueOrDefault(topic.Id) is not { Attempts.Count: > 0 } and not { Mastered: true })
            task = planner.Task(topic, StudyStage.Placement);
        else if (options.Placement)
            throw new InvalidOperationException("تعیین سطح برای درس جدید در دسترس است.");

        if (task is null)
            throw new InvalidOperationException("این درس فعلاً نیاز به فعالیت ندارد.");

        if (options.LessonPosition is { } requestedPos && task.Stage == StudyStage.Lesson)
            task = planner.Task(topic, StudyStage.Lesson, requestedPos);

        var daily = planner.BuildDailyPlan(progress, date);
        var plan = planner.Plan(progress, date, now, task);
        if (plan.Count == 0 && !options.AllowOutsideBudget)
        {
            throw new InvalidOperationException(daily.IsRestDay
                ? "امروز روز آزاد تنظیم شده است؛ از تقویم می‌توانی زمان امروز را تغییر بدهی یا خارج از بودجهٔ امروز ادامه بدهی."
                : "بودجهٔ امروز برای این فعالیت کافی نیست. از تقویم می‌توانی زمان امروز را تغییر بدهی.");
        }

        if (!progress.Topics.TryGetValue(topic.Id, out var state)) progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            Pause(other, now);
        planner.SyncDayPlan(progress, date);
        state.Stage = task.Stage;
        if (state.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = task.LessonPosition;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(state.LessonPosition);
        }
        state.Open = true;
        DiscardOutdatedAnswers(topic, state);
        if (state.ActiveOn != date) Pause(state, now);
        state.ActiveSince ??= now;
        state.ActiveOn = date;
        return state;
    }

    public static StudyQuestion[] Questions(StudyTopic topic, StudyTopicProgress state) => state.Stage switch
    {
        StudyStage.Lesson => [],
        StudyStage.Practice => topic.Questions(state.AlternateGuidedPractice ? 1 : 0),
        StudyStage.Recovery => topic.Questions(state.AlternateGuidedPractice ? 0 : 1)
            .Where(question => state.WeakSkills.Contains(question.Skill)).ToArray(),
        StudyStage.Placement => topic.Questions(8 * state.Attempts.Count + 2),
        _ => topic.Questions(8 * state.Attempts.Count + 3)
    };

    public static int FreeVariantCount(StudyTopic topic, StudyTopicProgress? state, StudyFreeMode mode) => mode switch
    {
        StudyFreeMode.Practice => topic.TotalVariants >= 2 ? 2 : topic.TotalVariants,
        StudyFreeMode.SelfTest => state?.Mastered == true
            ? topic.AssessmentVariants
            : (topic.TotalVariants >= 2 ? 2 : topic.TotalVariants),
        _ => 0
    };

    public static StudyQuestion[] FreeQuestions(StudyTopic topic, StudyTopicProgress? state, StudyFreeMode mode, int variantIndex = 0) => mode switch
    {
        StudyFreeMode.Practice => topic.GuidedPracticeVariant(variantIndex),
        StudyFreeMode.SelfTest => state?.Mastered == true
            ? topic.IndependentVariant(variantIndex)
            : topic.GuidedPracticeVariant(variantIndex),
        _ => []
    };

    public static StudyAttempt GradeFree(StudyTopic topic, StudyQuestion[] questions, string[] answers, StudyFreeMode mode, DateOnly date)
    {
        var stage = mode == StudyFreeMode.Practice ? StudyStage.Practice : StudyStage.Assessment;
        var transient = new StudyTopicProgress { Stage = stage, Draft = [.. answers] };
        var graded = AssessmentGrader.Grade(topic, transient, questions, date);
        return graded with { Rubric = AssessmentGrader.BuildRubric(topic, questions) };
    }

    public static void Help(StudyTopic topic, StudyTopicProgress state, bool model = false)
    {
        if (!state.Open || !StudyHintProvider.AllowsHelp(state.Stage) || state.ActiveSince is null)
            throw new InvalidOperationException("راهنما در تمرین در دسترس است.");
        if (!model && state.HintLevel >= StudyHintProvider.Hints(topic, state).Length) return;
        state.Help++;
        if (!model) state.HintLevel++;
    }

    public static void Draft(StudyTopic topic, StudyTopicProgress state, string[] answers)
    {
        var questions = Questions(topic, state);
        if (answers.Length != questions.Length || answers.Any(a => a.Length > 400))
            throw new ArgumentException("پاسخ معتبر نیست.");
        state.Draft = [.. answers];
        state.DraftQuestionVersions = questions.Select(question => question.ContentVersion).ToArray();
    }

    static void DiscardOutdatedAnswers(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.Draft.Length == 0) return;
        var versions = Questions(topic, state).Select(question => question.ContentVersion).ToArray();
        if (state.Draft.Length == versions.Length)
        {
            for (int index = 0; index < versions.Length; index++)
            {
                if (versions[index] == state.DraftQuestionVersions.ElementAtOrDefault(index)) continue;
                state.Draft[index] = "";
                state.HintLevel = 0;
            }
        }
        else
        {
            state.Draft = [];
            state.HintLevel = 0;
        }
        state.DraftQuestionVersions = versions;
    }

    public static int Elapsed(StudyTopicProgress state, DateTimeOffset now) =>
        state.ActiveSince is { } start ? (int)Math.Clamp((now - start).TotalSeconds, 0, 24 * 60 * 60) : 0;

    public static void Pause(StudyTopicProgress state, DateTimeOffset now)
    {
        if (state.ActiveOn is { } date && state.ActiveSince is not null)
            Log(state, date, now, false);
    }

    public StudyAttempt? Submit(StudyTopic topic, StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        if (!planner.Unlocked(topic, progress) || !progress.Topics.TryGetValue(topic.Id, out var state) ||
            !state.Open || state.ActiveSince is null)
            throw new InvalidOperationException("این فعالیت را از برنامهٔ امروز شروع کن.");

        if (state.Stage == StudyStage.Lesson)
        {
            bool hasNext = state.LessonPosition + 1 < topic.Source.Sessions.Length;
            Finish(state, date, now, hasNext ? StudyStage.Lesson : StudyStage.Practice);
            if (hasNext)
            {
                state.LessonPosition++;
                state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(state.LessonPosition);
            }
            if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            return null;
        }

        var questions = Questions(topic, state);
        var result = AssessmentGrader.Grade(topic, state, questions, date);

        if (StudyHintProvider.AllowsHelp(state.Stage))
        {
            if (result.Passed)
            {
                Finish(state, date, now, StudyStage.Assessment);
                if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
            }
            else
            {
                state.PracticeTries++;
                state.Draft = [];
                state.DraftQuestionVersions = [];
                state.AlternateGuidedPractice = !state.AlternateGuidedPractice;
                state.HintLevel = 0;
            }
            return result;
        }

        result = result with { Rubric = AssessmentGrader.BuildRubric(topic, questions) };
        state.Attempts.Add(result);
        state.WeakSkills = result.WeakSkills;
        state.Mastered = result.Score >= PassScore && result.Passed;
        if (state.Mastered) state.WeakReviewPending = false;
        UpdateReviewSchedule(topic, state, date);
        var next = state.Mastered
            ? StudyStage.Review
            : state.Stage == StudyStage.Placement ? StudyStage.Lesson : StudyStage.Recovery;
        Finish(state, date, now, next);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
        return result;
    }

    public static bool NeedsCoursePlacement(Course course, StudyProgress progress) =>
        course.IsCore &&
        course.PlacementQuestions is { Length: > 0 } &&
        !progress.CoursePlacements.ContainsKey(course.Id);

    static readonly IReadOnlyDictionary<string, string[]> PlacementClusterChapters =
        new Dictionary<string, string[]>(StringComparer.Ordinal)
        {
            ["CSJ01"] = ["CSJ01"],
            ["CSJ02"] = ["CSJ02"],
            ["CSJ03"] = ["CSJ03", "CSJ04"],
            ["CSJ05"] = ["CSJ05"],
            ["CSJ06"] = ["CSJ06", "CSJ07", "CSJ08"],
            ["CSJ09"] = ["CSJ09"],
            ["CSJ10"] = ["CSJ10", "CSJ11", "CSJ12"],
            ["CSJ13"] = ["CSJ13", "CSJ14", "CSJ15"],
            ["CSJ16"] = ["CSJ16"],
            ["CSJ17"] = ["CSJ17", "CSJ18"],
            ["CSJ19"] = ["CSJ19", "CSJ20", "CSJ21"],
            ["CSJ22"] = ["CSJ22", "CSJ23", "CSJ24"]
        };

    public const int UnknownPlacementAnswer = -1;

    public CoursePlacementResult RecordCoursePlacement(
        Course course,
        StudyProgress progress,
        int[] selectedAnswers,
        DateOnly date)
    {
        var questions = course.PlacementQuestions ?? [];
        if (questions.Length == 0 || selectedAnswers.Length != questions.Length)
            throw new ArgumentException("به همهٔ سؤال‌های تعیین سطح پاسخ بده.");

        var correct = 0;
        var unknownCount = 0;
        var reviewTopics = new HashSet<string>(StringComparer.Ordinal);
        var newTopics = new HashSet<string>(StringComparer.Ordinal);
        for (var i = 0; i < questions.Length; i++)
        {
            var answer = selectedAnswers[i];
            if (answer != UnknownPlacementAnswer && (answer < 0 || answer >= questions[i].Options.Length))
                throw new ArgumentException("گزینهٔ انتخاب‌شده معتبر نیست.");

            var targetId = questions[i].RecommendedTopicId;
            string[] cluster = !string.IsNullOrWhiteSpace(targetId)
                ? (PlacementClusterChapters.TryGetValue(targetId!, out var mapped) ? mapped : [targetId!])
                : [];

            if (answer == UnknownPlacementAnswer)
            {
                unknownCount++;
                foreach (var id in cluster)
                    newTopics.Add(id);
            }
            else if (answer == questions[i].AnswerIndex)
            {
                correct++;
                foreach (var id in cluster)
                    reviewTopics.Add(id);
            }
            else
            {
                foreach (var id in cluster)
                    newTopics.Add(id);
            }
        }

        reviewTopics.ExceptWith(newTopics);
        var score = (int)Math.Round(correct * 100d / questions.Length);
        var needsPrimer = score < 70;
        var result = new CoursePlacementResult(
            date, score, correct, questions.Length, needsPrimer,
            [.. reviewTopics], [.. newTopics], SkippedAsBeginner: false, UnknownCount: unknownCount);
        progress.CoursePlacements[course.Id] = result;

        ApplyPlacementToTopics(course, progress, needsPrimer, reviewTopics, newTopics, date);
        return result;
    }

    public CoursePlacementResult RecordBeginnerPlacement(
        Course course,
        StudyProgress progress,
        DateOnly date)
    {
        var totalCount = course.PlacementQuestions?.Length ?? 0;
        var allNewTopics = planner.Catalog
            .Where(t => t.Path == course.Id && t.Source.JobReady?.IsFoundationPrimer != true)
            .Select(t => t.Id)
            .ToArray();
        var newSet = new HashSet<string>(allNewTopics, StringComparer.Ordinal);

        var result = new CoursePlacementResult(
            date, 0, 0, totalCount, NeedsFoundationPrimer: true,
            [], allNewTopics, SkippedAsBeginner: true, UnknownCount: totalCount);
        progress.CoursePlacements[course.Id] = result;

        ApplyPlacementToTopics(course, progress, needsPrimer: true, [], newSet, date);
        return result;
    }

    void ApplyPlacementToTopics(
        Course course,
        StudyProgress progress,
        bool needsPrimer,
        HashSet<string> reviewTopics,
        HashSet<string> newTopics,
        DateOnly date)
    {
        foreach (var topic in planner.Catalog.Where(t => t.Path == course.Id))
        {
            if (topic.Source.JobReady?.IsFoundationPrimer == true)
            {
                if (!needsPrimer)
                {
                    if (!progress.Topics.TryGetValue(topic.Id, out var primerState))
                        progress.Topics[topic.Id] = primerState = new();
                    primerState.Mastered = true;
                    primerState.WeakReviewPending = false;
                    primerState.Stage = StudyStage.Review;
                    primerState.ReviewOn = null;
                }
                else if (progress.Topics.TryGetValue(topic.Id, out var primerState) &&
                         primerState.Mastered &&
                         primerState.Attempts.Count == 0 &&
                         primerState.Sessions.Count == 0 &&
                         primerState.GuidedResponses.Count == 0)
                {
                    primerState.Mastered = false;
                    primerState.WeakReviewPending = false;
                    primerState.Stage = StudyStage.Lesson;
                    primerState.LessonPosition = 0;
                    primerState.LessonResumeIndex = null;
                    primerState.ReviewOn = null;
                }
            }
            else
            {
                if (newTopics.Contains(topic.Id) || needsPrimer)
                {
                    if (!progress.Topics.TryGetValue(topic.Id, out var topicState))
                        progress.Topics[topic.Id] = topicState = new();
                    topicState.PreferredMode = TopicStudyMode.New;
                }
                else if (reviewTopics.Contains(topic.Id))
                {
                    if (!progress.Topics.TryGetValue(topic.Id, out var topicState))
                        progress.Topics[topic.Id] = topicState = new();
                    topicState.PreferredMode = TopicStudyMode.Review;
                }
            }
        }

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);
    }

    public static TopicStudyMode EffectiveMode(StudyTopicProgress? state) =>
        state?.PreferredMode ?? TopicStudyMode.New;

    public static void SetTopicMode(StudyProgress progress, StudyTopic topic, TopicStudyMode mode)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();
        state.PreferredMode = mode;
        if (mode == TopicStudyMode.Review && state.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = Math.Max(0, topic.Source.Sessions.Length - 1);
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(state.LessonPosition);
        }
        else if (mode == TopicStudyMode.New && state.Stage == StudyStage.Lesson &&
                 !state.Sessions.Any(s => s.Stage == StudyStage.Lesson && s.Completed))
        {
            state.LessonPosition = 0;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(0);
        }
    }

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

    public static void ToggleProjectChecklistItem(StudyProgress progress, string topicId, int index, int totalCount)
    {
        if (index < 0 || index >= totalCount)
            throw new ArgumentOutOfRangeException(nameof(index));
        if (!progress.Topics.TryGetValue(topicId, out var state))
            progress.Topics[topicId] = state = new();
        if (!state.CheckedProjectItems.Add(index))
            state.CheckedProjectItems.Remove(index);
    }

    public void JumpToInterviewSimulator(StudyTopic topic, StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        if (topic.Source.JobReady?.Interview is null)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این مبحث تعریف نشده است.");
        if (!planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            Pause(other, now);
        if (state.ActiveOn != date) Pause(state, now);
        if (state.Stage is not (StudyStage.Assessment or StudyStage.Review))
            state.Stage = StudyStage.Assessment;
        state.Open = true;
        state.ActiveSince ??= now;
        state.ActiveOn = date;
    }

    public static (int Score, string[] MetCriteria, string[] MissedCriteria, string[] TriggeredRedFlags, string Summary, string NextHint) GradeOfflineRubric(
        InterviewChallenge challenge,
        bool[] metMask,
        bool[] redFlagMask,
        bool isPrimaryScenario = true)
    {
        if (metMask.Length != challenge.Rubric.Length)
            throw new ArgumentException("طول آرایهٔ معیارهای Rubric نامعتبر است.");

        var met = new List<string>();
        var missed = new List<string>();
        var score = 0;
        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            if (metMask[i])
            {
                met.Add(challenge.Rubric[i].Criterion);
                score += challenge.Rubric[i].Weight;
            }
            else
            {
                missed.Add(challenge.Rubric[i].Criterion);
            }
        }

        var flags = new List<string>();
        for (var i = 0; i < Math.Min(redFlagMask.Length, challenge.Rubric.Length); i++)
        {
            var hint = challenge.Rubric[i].RedFlagHint;
            if (redFlagMask[i] && !string.IsNullOrWhiteSpace(hint))
            {
                flags.Add(hint);
                score -= 15;
            }
        }

        if (flags.Count > 0)
            score = Math.Min(score, 74);

        score = Math.Clamp(score, 0, 100);
        var passed = score >= 80 && flags.Count == 0;
        var failSuffix = isPrimaryScenario
            ? "مرور دوره‌ای خودکار روی تقویم ثبت شد."
            : "می‌توانی بدون تغییر وضعیت تسلط فصل، دوباره این سناریوی تکمیلی را تمرین کنی.";
        var summary = passed
            ? $"خودارزیابی Rubric: پوشش قوی ({met.Count} از {challenge.Rubric.Length} معیار، امتیاز {score} از ۱۰۰)."
            : $"خودارزیابی Rubric: امتیاز {score} از ۱۰۰ ({missed.Count} معیار نیازمند تقویت{(flags.Count > 0 ? $"، {flags.Count} دام مصاحبه" : "")}). {failSuffix}";
        var nextHint = missed.Count > 0
            ? $"مورد کلیدی برای مرور بعدی: {missed[0]}"
            : flags.Count > 0
                ? $"دام مصاحبه برای اصلاح: {flags[0]}"
                : "عالی! چک‌لیست پروژهٔ تیکتینگ را هم اجرا و تیک بزن.";

        return (score, [.. met], [.. missed], [.. flags], summary, nextHint);
    }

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
        bool countAsOfficialReview = false)
    {
        var interviews = topic.Source.JobReady?.AllInterviews ?? [];
        if (interviews.Count == 0 || scenarioIndex < 0 || scenarioIndex >= interviews.Count)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این سناریو تعریف نشده است.");
        if (string.IsNullOrWhiteSpace(mainAnswer))
            throw new ArgumentException("ابتدا پاسخ خود به سؤال سناریوی مصاحبه را بنویس.");

        var clampedScore = Math.Clamp(score, 0, 100);
        var passed = clampedScore >= PassScore && detectedRedFlags.Length == 0;

        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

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

        var isOfficialAttempt = scenarioIndex == 0 || (countAsOfficialReview && state.Stage == StudyStage.Review);
        if (!isOfficialAttempt)
            return record;

        state.ActiveSince ??= now.AddSeconds(-Math.Clamp(elapsedSeconds > 0 ? elapsedSeconds : 60, 1, 3600));
        state.ActiveOn ??= date;

        var attemptStage = state.Stage == StudyStage.Review ? StudyStage.Review : StudyStage.Assessment;
        state.Attempts.Add(new StudyAttempt(
            attemptStage,
            date,
            [mainAnswer.Trim(), .. cleanFollowUps],
            clampedScore,
            missedCriteria));
        state.WeakSkills = missedCriteria;

        if (passed)
        {
            state.Mastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            UpdateReviewSchedule(topic, state, date);
        }
        else
        {
            var nextDays = state.WeakReviewStep <= 0 ? 3 : state.WeakReviewStep == 1 ? 7 : 14;
            state.Mastered = false;
            state.WeakReviewPending = true;
            state.WeakReviewStep = Math.Min(3, state.WeakReviewStep + 1);
            state.ReviewOn = date.AddDays(nextDays);
        }

        Finish(state, date, now, StudyStage.Review);
        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return record;
    }

    public void RecordMockInterviewOutcome(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        InterviewSimulationRecord record)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.InterviewAttempts.Add(record);
        state.Sessions.Add(new(StudyStage.Review, date, true, 120, 0));

        if (!record.Passed)
        {
            state.WeakReviewPending = true;
            state.WeakReviewStep = Math.Max(1, state.WeakReviewStep);
            state.ReviewOn = date.AddDays(3);
            state.WeakSkills = record.MissedCriteria.Concat(record.DetectedRedFlags).Distinct().ToArray();
        }

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);
    }

    static void UpdateReviewSchedule(StudyTopic topic, StudyTopicProgress state, DateOnly date)
    {
        if (!state.Mastered)
        {
            state.ReviewOn = null;
            state.ReviewStep = 0;
            return;
        }

        state.ReviewStep = state.Stage == StudyStage.Review ? state.ReviewStep + 1 : 0;
        if (!topic.CanAssess(state.Attempts.Count))
        {
            state.ReviewOn = null;
            return;
        }

        if (topic.Source.JobReady?.Interview is not null)
        {
            state.ReviewOn = state.ReviewStep switch
            {
                0 => date.AddDays(1),
                1 => date.AddDays(4),
                2 => date.AddDays(10),
                3 => date.AddDays(25),
                _ => date.AddDays(60)
            };
            return;
        }

        state.ReviewOn = state.ReviewStep switch
        {
            0 => date.AddDays(1),
            1 => date.AddDays(6),
            2 => date.AddDays(14),
            _ => null
        };
    }

    static void Finish(StudyTopicProgress state, DateOnly date, DateTimeOffset now, StudyStage next)
    {
        Log(state, state.ActiveOn ?? date, now, true);
        state.Stage = next;
        state.Open = false;
        state.Draft = [];
        state.DraftQuestionVersions = [];
        state.HintLevel = 0;
        state.PracticeTries = 0;
        state.AlternateGuidedPractice = false;
    }

    static void Log(StudyTopicProgress state, DateOnly date, DateTimeOffset now, bool complete)
    {
        state.Sessions.Add(new(state.Stage, date, complete, Elapsed(state, now), state.Help,
            state.Stage == StudyStage.Lesson ? state.LessonPosition : 0,
            state.Stage == StudyStage.Lesson ? state.LessonResumeIndex : null));
        state.Help = 0;
        state.ActiveSince = null;
        state.ActiveOn = null;
    }
}
