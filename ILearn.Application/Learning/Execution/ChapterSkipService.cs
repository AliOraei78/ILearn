using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Handles skipping chapter briefings, individual lessons, full chapters, and modular cursor advancement.</summary>
internal static class ChapterSkipService
{
    public static void SkipBriefing(StudyPlanner planner, StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.SkippedBriefing = true;
        CloseOpenWithoutCompletion(state);
        AdvanceModularStateCursor(planner, topic, progress, state, date);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public static void SkipLesson(StudyPlanner planner, StudyTopic topic, StudyProgress progress, int lessonPosition, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var clamped = Math.Clamp(lessonPosition, 0, Math.Max(0, topic.Source.Sessions.Length - 1));
        var resumeIndex = topic.Source.GetSessionResumeIndex(clamped);
        if (!state.SkippedLessonResumeIndices.Contains(resumeIndex))
            state.SkippedLessonResumeIndices.Add(resumeIndex);
        state.RemedialLessonResumeIndices.Remove(resumeIndex);

        if (clamped >= state.LessonPosition)
            state.LessonPosition = clamped;

        CloseOpenWithoutCompletion(state);
        if (!topic.Source.IsModularV4)
        {
            var nextPos = topic.Source.NextActiveSessionPosition(clamped);
            if (nextPos is { } np)
            {
                state.Stage = StudyStage.Lesson;
                state.LessonPosition = np;
                state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(np);
            }
            else
            {
                state.Stage = StudyStage.Practice;
                state.LessonPosition = clamped;
                state.LessonResumeIndex = resumeIndex;
            }
            state.ActiveLabId = null;
        }
        else
        {
            // Never skip PracticalLab paired with this Lesson: planner.Next advances straight to the paired lab.
            AdvanceModularStateCursor(planner, topic, progress, state, date);
        }
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public static void SkipChapter(StudyPlanner planner, StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.Skipped = true;
        state.WeakReviewPending = false;
        state.WeakReviewStep = 0;
        state.ReviewOn = null;
        state.RemedialLessonResumeIndices.Clear();
        state.RemedialLabIds.Clear();
        state.RemedialReturnToInterview = false;
        CloseOpenWithoutCompletion(state);
        if (progress.Settings is not null) planner.SyncDayPlan(progress, date);
    }

    public static void AdvanceModularStateCursor(
        StudyPlanner planner,
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        DateOnly date)
    {
        var nextTask = planner.Next(topic, progress, date);
        if (nextTask is null && state.WeakReviewPending)
            nextTask = planner.NextPendingRemedialStep(topic, progress, state);
        if (nextTask is null)
        {
            state.Stage = state.Mastered || state.EverMastered || state.WeakReviewPending
                ? StudyStage.Review
                : StudyStage.Assessment;
            state.ActiveLabId = null;
            return;
        }

        state.Stage = nextTask.Stage;
        if (nextTask.Stage == StudyStage.Lesson)
        {
            state.LessonPosition = nextTask.LessonPosition;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(nextTask.LessonPosition);
            state.ActiveLabId = null;
        }
        else if (nextTask.Stage == StudyStage.PracticalLab)
        {
            state.ActiveLabId = nextTask.LabId;
        }
        else
        {
            state.ActiveLabId = null;
        }
    }

    public static void CloseOpenWithoutCompletion(StudyTopicProgress state)
    {
        state.Open = false;
        state.Help = 0;
        state.ActiveSince = null;
        state.ActiveOn = null;
        state.ActiveLabId = null;
    }
}
