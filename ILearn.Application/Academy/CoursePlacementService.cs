namespace ILearn.Application.Academy;

public sealed class CoursePlacementService(StudyPlanner planner)
{
    public const int UnknownPlacementAnswer = -1;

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
            ["CSJ22"] = ["CSJ22", "CSJ23", "CSJ24"],
            ["RAJ01"] = ["RAJ01"],
            ["RAJ02"] = ["RAJ02", "RAJ03"],
            ["RAJ04"] = ["RAJ04", "RAJ05"],
            ["RAJ06"] = ["RAJ06", "RAJ07"],
            ["RAJ08"] = ["RAJ08"],
            ["RAJ09"] = ["RAJ09", "RAJ10"],
            ["RAJ11"] = ["RAJ11", "RAJ12", "RAJ13"],
            ["RAJ14"] = ["RAJ14", "RAJ15"],
            ["RAJ16"] = ["RAJ16", "RAJ17"],
            ["RAJ18"] = ["RAJ18"],
            ["RAJ19"] = ["RAJ19", "RAJ20", "RAJ21"],
            ["RAJ22"] = ["RAJ22", "RAJ23", "RAJ24"]
        };

    public static bool NeedsCoursePlacement(Course course, StudyProgress progress) =>
        course.PlacementQuestions is { Length: > 0 } &&
        !progress.CoursePlacements.ContainsKey(course.Id);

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
}
