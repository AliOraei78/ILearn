namespace ILearn.Application.Academy;

public enum SelfCheckChoice { Learn, TestOut, Skip }

public sealed class CoursePlacementService(StudyPlanner planner)
{
    public static bool NeedsCoursePlacement(Course course, StudyProgress progress) =>
        !progress.CoursePlacements.ContainsKey(course.Id);

    public CoursePlacementResult RecordBeginnerPlacement(
        Course course,
        StudyProgress progress,
        DateOnly date)
    {
        var allNewTopics = planner.Catalog
            .Where(t => t.Path == course.Id && t.Source.JobReady?.IsFoundationPrimer != true)
            .Select(t => t.Id)
            .ToArray();
        var newSet = new HashSet<string>(allNewTopics, StringComparer.Ordinal);

        var result = new CoursePlacementResult(
            date, 0, 0, 0, NeedsFoundationPrimer: true,
            [], allNewTopics, SkippedAsBeginner: true, UnknownCount: 0);
        progress.CoursePlacements[course.Id] = result;

        foreach (var topic in planner.Catalog.Where(t => t.Path == course.Id))
        {
            if (progress.Topics.TryGetValue(topic.Id, out var existing) && !existing.Mastered)
            {
                existing.Skipped = false;
                existing.PreferredMode = TopicStudyMode.New;
                if (IsPrunableEmptyTopicState(existing))
                {
                    progress.Topics.Remove(topic.Id);
                }
            }
        }

        ApplyPlacementToTopics(course, progress, needsPrimer: true, [], newSet, date);
        return result;
    }

    public CoursePlacementResult RecordSelfCheckPlacement(
        Course course,
        StudyProgress progress,
        IReadOnlyDictionary<string, SelfCheckChoice> choices,
        DateOnly date)
    {
        var courseTopics = planner.Catalog.Where(t => t.Path == course.Id).ToArray();
        var reviewTopics = new List<string>();
        var newTopics = new List<string>();
        var knownCount = 0;
        StudyTopic? primerTopic = null;
        SelfCheckChoice? primerChoice = null;

        foreach (var topic in courseTopics)
        {
            var choice = choices.GetValueOrDefault(topic.Id, SelfCheckChoice.Learn);
            if (topic.Source.JobReady?.IsFoundationPrimer == true)
            {
                primerTopic = topic;
                primerChoice = choice;
            }

            progress.Topics.TryGetValue(topic.Id, out var state);
            if (state?.Mastered == true)
            {
                knownCount++;
                reviewTopics.Add(topic.Id);
                continue;
            }

            switch (choice)
            {
                case SelfCheckChoice.Skip:
                    state ??= (progress.Topics[topic.Id] = new());
                    knownCount++;
                    state.Skipped = true;
                    state.WeakReviewPending = false;
                    state.WeakReviewStep = 0;
                    state.ReviewOn = null;
                    state.RemedialLessonResumeIndices.Clear();
                    state.RemedialLabIds.Clear();
                    state.RemedialReturnToInterview = false;
                    state.ActiveLabId = null;
                    state.PreferredMode = TopicStudyMode.Review;
                    state.Open = false;
                    state.ActiveSince = null;
                    state.ActiveOn = null;
                    reviewTopics.Add(topic.Id);
                    break;
                case SelfCheckChoice.TestOut:
                    state ??= (progress.Topics[topic.Id] = new());
                    knownCount++;
                    state.Skipped = false;
                    state.PreferredMode = TopicStudyMode.Review;
                    reviewTopics.Add(topic.Id);
                    break;
                default:
                    if (state is not null)
                    {
                        state.Skipped = false;
                        state.PreferredMode = TopicStudyMode.New;
                        if (IsPrunableEmptyTopicState(state))
                        {
                            progress.Topics.Remove(topic.Id);
                        }
                    }
                    newTopics.Add(topic.Id);
                    break;
            }
        }

        var total = Math.Max(1, courseTopics.Length);
        var score = (int)Math.Round(knownCount * 100d / total);
        var needsPrimer = primerTopic is not null
            ? primerChoice == SelfCheckChoice.Learn && progress.Topics.GetValueOrDefault(primerTopic.Id)?.Mastered != true
            : score < 70;
        var result = new CoursePlacementResult(
            date,
            score,
            knownCount,
            courseTopics.Length,
            needsPrimer,
            [.. reviewTopics],
            [.. newTopics],
            SkippedAsBeginner: false,
            UnknownCount: newTopics.Count);
        progress.CoursePlacements[course.Id] = result;

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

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
                         primerState.InterviewAttempts.Count == 0 &&
                         primerState.Sessions.Count == 0 &&
                         primerState.GuidedResponses.Count == 0 &&
                         !progress.AssessmentAttempts.Any(a => a.ChapterId == topic.Id))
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
                    if (progress.Topics.TryGetValue(topic.Id, out var topicState))
                    {
                        topicState.PreferredMode = TopicStudyMode.New;
                        if (!topicState.Mastered && !topicState.Skipped && IsPrunableEmptyTopicState(topicState))
                            progress.Topics.Remove(topic.Id);
                    }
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

    static bool IsPrunableEmptyTopicState(StudyTopicProgress s) =>
        !s.EverMastered && !s.WeakReviewPending && !s.BriefingCompleted && !s.SkippedBriefing &&
        s.Sessions.Count == 0 && s.Attempts.Count == 0 && s.InterviewAttempts.Count == 0 &&
        s.GuidedResponses.Count == 0 && s.SkippedLessonResumeIndices.Count == 0 &&
        s.SkippedLabIds.Count == 0 && s.RemedialLessonResumeIndices.Count == 0 &&
        s.RemedialLabIds.Count == 0 && !s.RemedialReturnToInterview && !s.Open;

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
