using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

/// <summary>Updates spaced-repetition review intervals (+3/+10/+25/+60d) after mastery or recovery assessments.</summary>
internal static class SpacedRepetitionScheduler
{
    static readonly int[] ReviewIntervalDays = [3, 10, 25, 60];

    public static void UpdateReviewSchedule(
        StudyTopic topic,
        StudyTopicProgress state,
        DateOnly date,
        bool wasPreviouslyMastered = false,
        bool wasWeakRemedial = false)
    {
        if (!state.Mastered)
        {
            state.ReviewOn = null;
            state.ReviewStep = 0;
            return;
        }

        if (!topic.CanAssess(state.Attempts.Count))
        {
            state.ReviewOn = null;
            return;
        }

        if (wasPreviouslyMastered && !wasWeakRemedial && state.Stage == StudyStage.Review &&
            state.ReviewOn is { } scheduledOn && date < scheduledOn)
        {
            return;
        }

        // First-time mastery OR recovery from a WeakReview lapse restarts at Step 0 (+3d);
        // only scheduled periodic reviews advance through +3/+10/+25/+60d.
        var advanceScheduledReview = wasPreviouslyMastered && !wasWeakRemedial && state.Stage == StudyStage.Review;
        state.ReviewStep = advanceScheduledReview
            ? Math.Min(state.ReviewStep + 1, ReviewIntervalDays.Length - 1)
            : 0;

        state.ReviewOn = date.AddDays(ReviewIntervalDays[Math.Clamp(state.ReviewStep, 0, ReviewIntervalDays.Length - 1)]);
    }
}
