using ILearn.Application.Curriculum;
using ILearn.Application.Learning;

namespace ILearn.Application.Assessment;

/// <summary>Handles test-out prerequisite skipping and jumping directly into the interview simulator.</summary>
internal static class TestOutService
{
    public static int ApplyPrerequisiteSkip(StudyPlanner planner, StudyTopic topic, StudyProgress progress, DateOnly date)
    {
        var skippedCount = 0;
        foreach (var prereq in planner.Graph.AllUnmetPrerequisites(topic, progress))
        {
            if (!progress.Topics.TryGetValue(prereq.Id, out var prereqState))
                progress.Topics[prereq.Id] = prereqState = new();

            if (!prereqState.Mastered && !prereqState.Skipped)
            {
                prereqState.Skipped = true;
                prereqState.WeakReviewPending = false;
                prereqState.WeakReviewStep = 0;
                prereqState.ReviewOn = null;
                prereqState.RemedialLessonResumeIndices.Clear();
                prereqState.RemedialLabIds.Clear();
                prereqState.RemedialReturnToInterview = false;
                prereqState.ActiveLabId = null;
                prereqState.Open = false;
                prereqState.ActiveSince = null;
                prereqState.ActiveOn = null;
                skippedCount++;
            }
        }

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return skippedCount;
    }

    public static bool CanJumpToInterviewSimulator(Lesson lesson, StudyTopicProgress? state, bool testOut) =>
        lesson.JobReady is { Interview: not null } meta &&
        (testOut || !meta.IsFoundationPrimer || state is { Mastered: true } or { Stage: StudyStage.Assessment or StudyStage.Review });

    public static void JumpToInterviewSimulator(
        StudyPlanner planner,
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        bool testOut)
    {
        if (topic.Source.JobReady?.Interview is null)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این مبحث تعریف نشده است.");
        var existingState = progress.Topics.GetValueOrDefault(topic.Id);
        var lockedRemedialOrWeak = existingState is { RemedialReturnToInterview: true } or { WeakReviewPending: true } or { Mastered: true };
        if (!testOut && !lockedRemedialOrWeak && !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, existingState, testOut))
            throw new InvalidOperationException("ابتدا بخش‌های آموزش و تمرین مقدمات را کامل کن.");
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            StudySessionEngine.Pause(other, now);
        if (state.ActiveOn != date) StudySessionEngine.Pause(state, now);
        if (state.Mastered && !state.WeakReviewPending)
            state.Stage = StudyStage.Review;
        else if (state.Stage is not (StudyStage.Assessment or StudyStage.Review))
            state.Stage = StudyStage.Assessment;
        state.ActiveLabId = null;
        state.Open = true;
        state.ActiveSince ??= now;
        state.ActiveOn = date;
    }
}
