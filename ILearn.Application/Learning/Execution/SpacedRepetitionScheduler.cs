using ILearn.Application.Curriculum;

namespace ILearn.Application.Learning;

public sealed record ReviewScheduleOptions(
    int InitialIntervalDays = 3,
    int MinIntervalDays = 1,
    int MaxIntervalDays = 90,
    double Multiplier = 2.0,
    int[]? RelearnDays = null)
{
    public static readonly ReviewScheduleOptions Default = new();

    public int RelearnDelayFor(int consecutiveLapses)
    {
        var ladder = RelearnDays is { Length: > 0 } ? RelearnDays : [1, 2, 3];
        return ladder[Math.Clamp(consecutiveLapses - 1, 0, ladder.Length - 1)];
    }
}

public enum ReviewScheduleChangeKind
{
    Unchanged,
    Initial,
    Advanced,
    RelearnScheduled,
    RestoredAfterLapse,
    EarlyReviewIgnored,
    SameDayLapseIgnored,
    Cleared
}

public sealed record ReviewScheduleUpdate(
    ReviewScheduleChangeKind Kind,
    int PreviousIntervalDays,
    int NewIntervalDays,
    DateOnly? NextReviewOn,
    int ConsecutiveLapses,
    bool SameDayRecovery = false,
    bool FuzzShifted = false);

/// <summary>Anki-Lite spaced-repetition scheduler with adaptive multiply/divide intervals, overdue bonus, and deterministic clumping fuzz.</summary>
public static class SpacedRepetitionScheduler
{
    public static ReviewScheduleUpdate RecordPass(
        StudyTopic topic,
        StudyTopicProgress state,
        DateOnly date,
        bool wasPreviouslyMastered = false,
        bool wasWeakRemedial = false,
        ReviewScheduleOptions? options = null,
        StudyProgress? progress = null)
    {
        options ??= ReviewScheduleOptions.Default;
        var prevInterval = Math.Max(0, state.ReviewIntervalDays);

        if (!state.Mastered)
        {
            Reset(state);
            return new(ReviewScheduleChangeKind.Cleared, prevInterval, 0, null, 0);
        }

        if (!topic.CanAssess(state.Attempts.Count))
        {
            state.ReviewOn = null;
            return new(ReviewScheduleChangeKind.Unchanged, prevInterval, prevInterval, null, state.WeakReviewStep);
        }

        if (wasWeakRemedial)
        {
            var restored = Math.Clamp(ResolveCurrentInterval(state, options), options.MinIntervalDays, options.MaxIntervalDays);
            state.ReviewIntervalDays = restored;
            if (state.LastLapseOn == date)
            {
                var sameDayDelay = Math.Max(1, Math.Min(options.RelearnDelayFor(1), restored));
                state.ReviewOn = date.AddDays(sameDayDelay);
                return new(ReviewScheduleChangeKind.RestoredAfterLapse, prevInterval, restored, state.ReviewOn, 0, SameDayRecovery: true, FuzzShifted: false);
            }

            state.LastLapseOn = null;
            var rawRestored = date.AddDays(restored);
            state.ReviewOn = ApplyDeterministicFuzz(date, restored, topic.Id, progress, options);
            return new(ReviewScheduleChangeKind.RestoredAfterLapse, prevInterval, restored, state.ReviewOn, 0, SameDayRecovery: false, FuzzShifted: state.ReviewOn != rawRestored);
        }

        if (wasPreviouslyMastered && state.Stage == StudyStage.Review &&
            state.ReviewOn is { } scheduledOn && date < scheduledOn)
        {
            return new(ReviewScheduleChangeKind.EarlyReviewIgnored, prevInterval, state.ReviewIntervalDays, state.ReviewOn, state.WeakReviewStep);
        }

        if (wasPreviouslyMastered && state.Stage == StudyStage.Review)
        {
            var current = ResolveCurrentInterval(state, options);
            var overdue = state.ReviewOn is { } due && date > due ? date.DayNumber - due.DayNumber : 0;
            var effective = current + overdue / 2;
            var scaled = (int)Math.Round(effective * options.Multiplier, MidpointRounding.AwayFromZero);
            var next = Math.Clamp(Math.Max(current + 1, scaled), options.MinIntervalDays, options.MaxIntervalDays);

            state.ReviewIntervalDays = next;
            state.ReviewStep = Math.Max(0, state.ReviewStep + 1);
            state.LastLapseOn = null;
            var rawNext = date.AddDays(next);
            state.ReviewOn = ApplyDeterministicFuzz(date, next, topic.Id, progress, options);
            return new(ReviewScheduleChangeKind.Advanced, prevInterval, next, state.ReviewOn, 0, SameDayRecovery: false, FuzzShifted: state.ReviewOn != rawNext);
        }

        var initial = Math.Clamp(options.InitialIntervalDays, options.MinIntervalDays, options.MaxIntervalDays);
        state.ReviewStep = 0;
        state.ReviewIntervalDays = initial;
        state.LastLapseOn = null;
        state.ReviewOn = date.AddDays(initial);
        return new(ReviewScheduleChangeKind.Initial, prevInterval, initial, state.ReviewOn, 0);
    }

    public static ReviewScheduleUpdate RecordLapse(
        StudyTopicProgress state,
        DateOnly date,
        ReviewScheduleOptions? options = null,
        bool scheduleRelearn = true)
    {
        options ??= ReviewScheduleOptions.Default;
        var current = Math.Clamp(ResolveCurrentInterval(state, options), options.MinIntervalDays, options.MaxIntervalDays);

        if (state.LastLapseOn == date)
        {
            state.ReviewIntervalDays = current;
            state.WeakReviewPending = true;
            state.WeakReviewStep = Math.Clamp(Math.Max(1, state.WeakReviewStep), 1, 3);
            if (scheduleRelearn && state.ReviewOn is null)
            {
                var relearn = Math.Max(1, Math.Min(options.RelearnDelayFor(state.WeakReviewStep), current));
                state.ReviewOn = date.AddDays(relearn);
            }
            return new(ReviewScheduleChangeKind.SameDayLapseIgnored, current, current, state.ReviewOn, state.WeakReviewStep);
        }

        var divided = (int)Math.Round(current / options.Multiplier, MidpointRounding.AwayFromZero);
        var next = Math.Clamp(Math.Min(current - 1, divided), options.MinIntervalDays, options.MaxIntervalDays);

        state.ReviewIntervalDays = next;
        state.ReviewStep = Math.Max(0, state.ReviewStep - 1);
        state.WeakReviewPending = true;
        state.WeakReviewStep = Math.Min(3, Math.Max(1, state.WeakReviewStep + 1));
        state.LastLapseOn = date;

        if (scheduleRelearn)
        {
            var relearnDays = Math.Max(1, Math.Min(options.RelearnDelayFor(state.WeakReviewStep), next));
            state.ReviewOn = date.AddDays(relearnDays);
        }
        else
        {
            state.ReviewOn = null;
        }

        return new(ReviewScheduleChangeKind.RelearnScheduled, current, next, state.ReviewOn, state.WeakReviewStep);
    }

    public static void Reset(StudyTopicProgress state)
    {
        state.ReviewOn = null;
        state.ReviewStep = 0;
        state.ReviewIntervalDays = 0;
        state.WeakReviewPending = false;
        state.WeakReviewStep = 0;
        state.LastLapseOn = null;
    }

    public static ReviewScheduleUpdate UpdateReviewSchedule(
        StudyTopic topic,
        StudyTopicProgress state,
        DateOnly date,
        bool wasPreviouslyMastered = false,
        bool wasWeakRemedial = false,
        ReviewScheduleOptions? options = null,
        StudyProgress? progress = null) =>
        RecordPass(topic, state, date, wasPreviouslyMastered, wasWeakRemedial, options, progress);

    static int ResolveCurrentInterval(StudyTopicProgress state, ReviewScheduleOptions options)
    {
        if (state.ReviewIntervalDays > 0)
            return state.ReviewIntervalDays;

        return state.ReviewStep switch
        {
            <= 0 => options.InitialIntervalDays,
            1 => 10,
            2 => 25,
            _ => 60
        };
    }

    static DateOnly ApplyDeterministicFuzz(DateOnly reviewDate, int intervalDays, string topicId, StudyProgress? progress, ReviewScheduleOptions options)
    {
        var target = reviewDate.AddDays(intervalDays);
        if (progress is null || intervalDays < 6)
            return target;

        int CountOn(DateOnly candidate) =>
            progress.Topics.Count(kv =>
                !string.Equals(kv.Key, topicId, StringComparison.Ordinal) &&
                kv.Value.ReviewOn == candidate &&
                (kv.Value.Mastered || kv.Value.WeakReviewPending));

        if (CountOn(target) < 2)
            return target;

        var minDate = reviewDate.AddDays(Math.Max(1, options.MinIntervalDays));
        var maxDate = reviewDate.AddDays(Math.Max(options.MinIntervalDays, options.MaxIntervalDays));
        var maxRadius = intervalDays >= 20 ? 2 : 1;
        int[] candidateOffsets = maxRadius == 2 ? [0, -1, 1, -2, 2] : [0, -1, 1];
        var bestDate = target;
        var bestLoad = CountOn(target);
        var bestDistance = 0;

        foreach (var offset in candidateOffsets)
        {
            var candidate = target.AddDays(offset);
            if (candidate < minDate || candidate > maxDate) continue;
            var load = CountOn(candidate);
            var distance = Math.Abs(offset);
            if (load < bestLoad || (load == bestLoad && distance < bestDistance))
            {
                bestDate = candidate;
                bestLoad = load;
                bestDistance = distance;
            }
        }

        return bestDate;
    }
}
