namespace ILearn.Application.Academy;

public sealed record InterviewMockCandidate(StudyTopic Topic, int ScenarioIndex, InterviewChallenge Challenge);

public sealed class InterviewSimulatorService(StudyPlanner planner, int passScore = InterviewEvaluationResult.DefaultPassScore)
{
    public int PassScore { get; } = passScore;

    public bool IsPassed(int score, string[] detectedRedFlags) =>
        InterviewEvaluationResult.IsPassed(score, detectedRedFlags, PassScore);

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

    public static bool CanJumpToInterviewSimulator(Lesson lesson, StudyTopicProgress? state) =>
        lesson.JobReady is { Interview: not null } meta &&
        (!meta.IsFoundationPrimer || state is { Mastered: true } or { Stage: StudyStage.Assessment or StudyStage.Review });

    public void JumpToInterviewSimulator(StudyTopic topic, StudyProgress progress, DateOnly date, DateTimeOffset now)
    {
        if (topic.Source.JobReady?.Interview is null)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این مبحث تعریف نشده است.");
        if (!planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, progress.Topics.GetValueOrDefault(topic.Id)))
            throw new InvalidOperationException("ابتدا بخش‌های آموزش و تمرین مقدمات را کامل کن.");
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            StudySessionEngine.Pause(other, now);
        if (state.ActiveOn != date) StudySessionEngine.Pause(state, now);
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
        bool isPrimaryScenario = true,
        bool repeatFoundationPractice = false)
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
        var passed = InterviewEvaluationResult.IsPassed(score, [.. flags]);
        var failSuffix = repeatFoundationPractice
            ? "تمرین مقدمات را دوباره انجام بده و امروز دوباره پاسخ بده."
            : isPrimaryScenario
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
        if (!planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, progress.Topics.GetValueOrDefault(topic.Id)))
            throw new InvalidOperationException("ابتدا بخش‌های آموزش و تمرین مقدمات را کامل کن.");
        if (string.IsNullOrWhiteSpace(mainAnswer))
            throw new ArgumentException("ابتدا پاسخ خود به سؤال سناریوی مصاحبه را بنویس.");

        var clampedScore = Math.Clamp(score, 0, 100);
        var passed = IsPassed(clampedScore, detectedRedFlags);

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

        var next = StudyStage.Review;
        if (passed)
        {
            state.Mastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            StudySessionEngine.UpdateReviewSchedule(topic, state, date);
        }
        else if (topic.Source.JobReady?.IsFoundationPrimer == true && attemptStage == StudyStage.Assessment && !state.Mastered)
        {
            next = StudyStage.Practice;
        }
        else
        {
            var nextDays = state.WeakReviewStep <= 0 ? 3 : state.WeakReviewStep == 1 ? 7 : 14;
            state.Mastered = false;
            state.WeakReviewPending = true;
            state.WeakReviewStep = Math.Min(3, state.WeakReviewStep + 1);
            state.ReviewOn = date.AddDays(nextDays);
        }

        StudySessionEngine.Finish(state, date, now, next);
        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return record;
    }

    public void RecordMockInterviewOutcome(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        InterviewSimulationRecord record)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        state.InterviewAttempts.Add(record);
        state.Sessions.Add(new(StudyStage.Review, date, true, 120, 0));

        if (!record.Passed && (topic.Source.JobReady?.IsFoundationPrimer != true || state.Mastered))
        {
            state.WeakReviewPending = true;
            state.WeakReviewStep = Math.Max(1, state.WeakReviewStep);
            state.ReviewOn = date.AddDays(3);
            state.WeakSkills = record.MissedCriteria.Concat(record.DetectedRedFlags).Distinct().ToArray();
        }

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);
    }

    public List<InterviewMockCandidate> SelectBlindMockCandidates(
        StudyProgress data,
        string courseScope,
        string selectedScope,
        int count)
    {
        var allCore = planner.Catalog
            .Where(t => t.Source.JobReady?.AllInterviews is { Count: > 0 } &&
                        (courseScope == "all-core" || string.Equals(t.Path, courseScope, StringComparison.Ordinal)))
            .ToArray();

        StudyTopic[] filtered = selectedScope switch
        {
            "mastered" => allCore.Where(t => data.Topics.GetValueOrDefault(t.Id)?.Mastered == true).ToArray(),
            "p1" => allCore.Where(t => t.Source.Phase == 1).ToArray(),
            "p2" => allCore.Where(t => t.Source.Phase == 2).ToArray(),
            "p3" => allCore.Where(t => t.Source.Phase == 3).ToArray(),
            "p4" => allCore.Where(t => t.Source.Phase == 4).ToArray(),
            "unlocked" => allCore.Where(t => planner.Unlocked(t, data) || data.Topics.ContainsKey(t.Id)).ToArray(),
            _ => allCore
        };

        if (filtered.Length == 0 && selectedScope == "unlocked")
            filtered = allCore;

        if (filtered.Length == 0)
            return [];

        var shuffled = filtered.OrderBy(_ => Random.Shared.Next()).ToArray();
        var picked = new List<InterviewMockCandidate>();
        foreach (var topic in shuffled)
        {
            if (picked.Count >= count) break;
            var scIdx = SelectReviewScenarioIndex(topic.Source, data.Topics.GetValueOrDefault(topic.Id));
            picked.Add(new(topic, scIdx, topic.Source.JobReady!.AllInterviews[scIdx]));
        }

        if (picked.Count < count)
        {
            foreach (var topic in shuffled)
            {
                var all = topic.Source.JobReady!.AllInterviews;
                for (var idx = 0; idx < all.Count && picked.Count < count; idx++)
                {
                    if (picked.Any(p => p.Topic.Id == topic.Id && p.ScenarioIndex == idx)) continue;
                    picked.Add(new(topic, idx, all[idx]));
                }
            }
        }

        return picked;
    }
}
