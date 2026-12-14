namespace ILearn.Application.Academy;

public sealed record InterviewMockCandidate(StudyTopic Topic, int ScenarioIndex, InterviewChallenge Challenge);

public sealed class InterviewSimulatorService(StudyPlanner planner, int passScore = InterviewEvaluationResult.DefaultPassScore)
{
    public int PassScore { get; } = passScore;

    public bool IsPassed(int score, string[] detectedRedFlags, StudySettings? settings = null) =>
        InterviewEvaluationResult.IsPassed(score, detectedRedFlags,
            settings is not null ? StudyScheduleSettings.EffectivePassThreshold(settings) : PassScore);

    public IReadOnlyList<StudyTopic> UnmetPrerequisitesForTestOut(StudyTopic topic, StudyProgress progress) =>
        planner.Graph.AllUnmetPrerequisites(topic, progress);

    public int ApplyTestOutPrerequisiteSkip(StudyTopic topic, StudyProgress progress, DateOnly date)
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

    public static bool CanJumpToInterviewSimulator(Lesson lesson, StudyTopicProgress? state, bool testOut = false) =>
        lesson.JobReady is { Interview: not null } meta &&
        (testOut || !meta.IsFoundationPrimer || state is { Mastered: true } or { Stage: StudyStage.Assessment or StudyStage.Review });

    public void JumpToInterviewSimulator(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        DateTimeOffset now,
        bool testOut = false)
    {
        if (topic.Source.JobReady?.Interview is null)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این مبحث تعریف نشده است.");
        var existingState = progress.Topics.GetValueOrDefault(topic.Id);
        var lockedRemedialOrWeak = existingState is { RemedialReturnToInterview: true } or { WeakReviewPending: true } or { Mastered: true };
        if (!testOut && !lockedRemedialOrWeak && !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, progress.Topics.GetValueOrDefault(topic.Id), testOut))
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

    public static (int Score, string[] MetCriteria, string[] MissedCriteria, string[] TriggeredRedFlags, string Summary, string NextHint) GradeOfflineRubric(
        InterviewChallenge challenge,
        bool[] metMask,
        bool[] redFlagMask,
        bool isPrimaryScenario = true,
        bool repeatFoundationPractice = false,
        int passScore = InterviewEvaluationResult.DefaultPassScore)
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
            score = Math.Min(score, Math.Max(0, passScore - 6));

        score = Math.Clamp(score, 0, 100);
        var passed = InterviewEvaluationResult.IsPassed(score, [.. flags], passScore);
        var failSuffix = repeatFoundationPractice
            ? "تمرین مقدمات را دوباره انجام بده و امروز دوباره پاسخ بده."
            : isPrimaryScenario
            ? "برنامهٔ مرور یا رفع ضعف خودکار ثبت شد."
            : "می‌توانی بدون تغییر وضعیت تسلط فصل، دوباره این سناریوی تکمیلی را تمرین کنی.";
        var summary = passed
            ? $"خودارزیابی Rubric: پوشش قوی ({PersianDates.ToPersianDigits(met.Count)} از {PersianDates.ToPersianDigits(challenge.Rubric.Length)} معیار، امتیاز {PersianDates.ToPersianDigits(score)} از ۱۰۰)."
            : $"خودارزیابی Rubric: امتیاز {PersianDates.ToPersianDigits(score)} از ۱۰۰ ({PersianDates.ToPersianDigits(missed.Count)} معیار نیازمند تقویت{(flags.Count > 0 ? $"، {PersianDates.ToPersianDigits(flags.Count)} دام مصاحبه" : "")}). {failSuffix}";
        var nextHint = missed.Count > 0
            ? $"مورد کلیدی برای مرور بعدی: {missed[0]}"
            : flags.Count > 0
                ? $"دام مصاحبه برای اصلاح: {flags[0]}"
                : "عالی! اگر آزمایش عملی جدید یا تغییر کوچکی در مخزن تمرین (ShopCore) باقی مانده است، یادداشت کوتاهش را ثبت کن.";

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
        bool countAsOfficialReview = false,
        bool isTestOut = false)
    {
        var interviews = topic.Source.JobReady?.AllInterviews ?? [];
        if (interviews.Count == 0 || scenarioIndex < 0 || scenarioIndex >= interviews.Count)
            throw new InvalidOperationException("شبیه‌ساز مصاحبه برای این سناریو تعریف نشده است.");
        var existingState = progress.Topics.GetValueOrDefault(topic.Id);
        var lockedRemedialOrWeak = existingState is { RemedialReturnToInterview: true } or { WeakReviewPending: true } or { Mastered: true };
        if (!isTestOut && !lockedRemedialOrWeak && !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا پیش‌نیازهای این مبحث را کامل کن.");
        if (!CanJumpToInterviewSimulator(topic.Source, progress.Topics.GetValueOrDefault(topic.Id), isTestOut))
            throw new InvalidOperationException("ابتدا بخش‌های آموزش و تمرین مقدمات را کامل کن.");
        if (string.IsNullOrWhiteSpace(mainAnswer))
            throw new ArgumentException("ابتدا پاسخ خود به سؤال سناریوی مصاحبه را بنویس.");

        var effectivePassScore = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : PassScore;
        var clampedScore = Math.Clamp(score, 0, 100);
        if (detectedRedFlags.Length > 0)
            clampedScore = Math.Min(clampedScore, Math.Max(0, effectivePassScore - 6));
        var passed = InterviewEvaluationResult.IsPassed(clampedScore, detectedRedFlags, effectivePassScore);

        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var wasPreviouslyMastered = state.EverMastered || state.Mastered;
        var wasWeakRemedial = wasPreviouslyMastered && state.WeakReviewPending;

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

        var challenge = interviews[scenarioIndex];
        var (checkedIndices, flagIndices) = MapRubricIndices(challenge, metCriteria, detectedRedFlags);
        var isOfficialAttempt = scenarioIndex == 0 || isTestOut || (countAsOfficialReview && state.Stage == StudyStage.Review);
        var mode = !isOfficialAttempt
            ? AssessmentAttemptMode.Practice
            : isTestOut && !(wasPreviouslyMastered && state.Stage == StudyStage.Review)
                ? AssessmentAttemptMode.TestOut
                : state.Stage == StudyStage.Review
                    ? AssessmentAttemptMode.Review
                    : AssessmentAttemptMode.Official;

        var durationSeconds = Math.Clamp(elapsedSeconds > 0 ? elapsedSeconds : 60, 1, 3600);

        if (!isOfficialAttempt)
        {
            progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
                Guid.NewGuid(),
                topic.Id,
                scenarioIndex,
                mode,
                evaluationMode,
                mainAnswer.Trim(),
                cleanFollowUps,
                checkedIndices,
                flagIndices,
                clampedScore,
                effectivePassScore,
                passed,
                missedCriteria,
                [],
                [],
                now,
                StudyDate: date));
            return record;
        }

        state.ActiveSince ??= now.AddSeconds(-durationSeconds);
        state.ActiveOn ??= date;

        var attemptStage = state.Stage == StudyStage.Review ? StudyStage.Review : StudyStage.Assessment;
        state.WeakSkills = missedCriteria.Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();

        var next = StudyStage.Review;
        if (passed)
        {
            state.Mastered = true;
            state.EverMastered = true;
            state.Skipped = false;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            state.RemedialLessonResumeIndices.Clear();
            state.RemedialLabIds.Clear();
            state.RemedialReturnToInterview = false;
            StudySessionEngine.UpdateReviewSchedule(topic, state, date, wasPreviouslyMastered, wasWeakRemedial);
        }
        else if (topic.Source.JobReady?.IsFoundationPrimer == true && !topic.Source.IsModularV4 && attemptStage == StudyStage.Assessment && !wasPreviouslyMastered && !isTestOut)
        {
            next = StudyStage.Practice;
        }
        else
        {
            PopulateRemedialTargets(topic, progress, state, challenge, missedCriteria, detectedRedFlags);
            if (wasPreviouslyMastered)
                state.EverMastered = true;
            state.Mastered = false;
            state.RemedialReturnToInterview = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0;

            var lockedUnmasteredFlow = !wasPreviouslyMastered && (isTestOut || !planner.Unlocked(topic, progress));
            if (lockedUnmasteredFlow)
            {
                state.WeakReviewPending = false;
                state.ReviewOn = null;
                next = NextRemedialOrFallbackStage(topic, state);
            }
            else if (topic.Source.IsModularV4 && !wasPreviouslyMastered)
            {
                if (state.RemedialLessonResumeIndices.Count == 0 && state.RemedialLabIds.Count == 0)
                {
                    if (topic.Source.OrderedPracticalLabs().FirstOrDefault()?.Id is { } firstLabId)
                    {
                        state.RemedialLabIds.Add(firstLabId);
                        state.RemedialReturnToInterview = true;
                    }
                    else
                    {
                        var firstActivePos = Enumerable.Range(0, topic.Source.Sessions.Length)
                            .FirstOrDefault(i => !topic.Source.Sessions[i].IsDeprecated, -1);
                        if (firstActivePos >= 0)
                        {
                            state.RemedialLessonResumeIndices.Add(topic.Source.GetSessionResumeIndex(firstActivePos));
                            state.RemedialReturnToInterview = true;
                        }
                    }
                }
                state.WeakReviewPending = false;
                state.ReviewOn = null;
                next = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0
                    ? NextRemedialOrFallbackStage(topic, state)
                    : StudyStage.Assessment;
            }
            else
            {
                var nextDays = state.WeakReviewStep <= 0 ? 3 : state.WeakReviewStep == 1 ? 7 : 14;
                state.WeakReviewPending = true;
                state.WeakReviewStep = Math.Min(3, state.WeakReviewStep + 1);
                state.ReviewOn = date.AddDays(nextDays);
            }
        }

        progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
            Guid.NewGuid(),
            topic.Id,
            scenarioIndex,
            mode,
            evaluationMode,
            mainAnswer.Trim(),
            cleanFollowUps,
            checkedIndices,
            flagIndices,
            clampedScore,
            effectivePassScore,
            passed,
            missedCriteria,
            [.. state.RemedialLessonResumeIndices.OrderBy(x => x)],
            [.. state.RemedialLabIds],
            now,
            StudyDate: date));

        var countsForDailyBudget = !isTestOut || passed;
        var creditedInterviewMinutes = countsForDailyBudget ? planner.Task(topic, attemptStage).Minutes : 0;
        StudySessionEngine.Finish(
            state,
            date,
            now,
            next,
            creditedMinutes: creditedInterviewMinutes,
            completeSession: countsForDailyBudget,
            countsTowardDailyBudget: countsForDailyBudget);
        if (next == StudyStage.Lesson && state.RemedialLessonResumeIndices.Count > 0)
        {
            var firstResume = state.RemedialLessonResumeIndices.OrderBy(x => x).First();
            state.LessonPosition = topic.Source.GetSessionPosition(firstResume);
            state.LessonResumeIndex = firstResume;
        }
        else if (next == StudyStage.Lesson && !topic.Source.IsModularV4 &&
                 !state.Sessions.Any(s => s.Completed && s.Stage == StudyStage.Lesson))
        {
            state.LessonPosition = 0;
            state.LessonResumeIndex = topic.Source.GetSessionResumeIndex(0);
        }
        else if (next == StudyStage.PracticalLab && state.RemedialLabIds.Count > 0)
        {
            state.ActiveLabId = FirstOrderedLabId(topic.Source, state.RemedialLabIds);
        }

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return record;
    }

    public void RecordMockInterviewOutcome(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        InterviewSimulationRecord record,
        int elapsedSeconds = 120,
        DateTimeOffset? now = null)
        => RecordMockInterviewOutcomeCore(topic, progress, date, record, elapsedSeconds, now, batchFailedTopics: null, syncPlan: true);

    void RecordMockInterviewOutcomeCore(
        StudyTopic topic,
        StudyProgress progress,
        DateOnly date,
        InterviewSimulationRecord record,
        int elapsedSeconds,
        DateTimeOffset? now,
        HashSet<string>? batchFailedTopics,
        bool syncPlan)
    {
        if (!progress.Topics.TryGetValue(topic.Id, out var state))
            progress.Topics[topic.Id] = state = new();

        var effectivePass = progress.Settings is not null
            ? StudyScheduleSettings.EffectivePassThreshold(progress.Settings)
            : PassScore;

        var challenge = topic.Source.JobReady?.AllInterviews.ElementAtOrDefault(record.ScenarioIndex);
        var metCriteria = record.MetCriteria ?? [];
        var missedCriteria = record.MissedCriteria ?? [];
        var detectedRedFlags = record.DetectedRedFlags ?? [];
        var cleanFollowUps = (record.FollowUpAnswers ?? []).Select(a => (a ?? "").Trim()).ToArray();
        var (checkedIndices, flagIndices) = challenge is not null
            ? MapRubricIndices(challenge, metCriteria, detectedRedFlags)
            : ([], []);

        var clampedScore = Math.Clamp(record.Score, 0, 100);
        if (detectedRedFlags.Length > 0)
            clampedScore = Math.Min(clampedScore, Math.Max(0, effectivePass - 6));
        var normalizedPassed = record.Passed && InterviewEvaluationResult.IsPassed(clampedScore, detectedRedFlags, effectivePass);

        var wasPreviouslyMastered = state.EverMastered || state.Mastered;
        var wasWeakRemedial = wasPreviouslyMastered && state.WeakReviewPending;
        var normalizedRecord = record with
        {
            MainAnswer = (record.MainAnswer ?? "").Trim(),
            FollowUpAnswers = cleanFollowUps,
            Score = clampedScore,
            Passed = normalizedPassed
        };
        state.InterviewAttempts.Add(normalizedRecord);

        var routedLessons = Array.Empty<int>();
        var routedLabs = Array.Empty<string>();

        if (normalizedPassed && (state.Mastered || wasWeakRemedial || wasPreviouslyMastered))
        {
            var isDueReview = state.ReviewOn is { } due && due <= date;
            state.Mastered = true;
            state.EverMastered = true;
            state.WeakReviewPending = false;
            state.WeakReviewStep = 0;
            state.RemedialLessonResumeIndices.Clear();
            state.RemedialLabIds.Clear();
            state.RemedialReturnToInterview = false;
            state.Stage = StudyStage.Review;
            state.Open = false;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.ActiveLabId = null;
            if (wasWeakRemedial || isDueReview || state.ReviewOn is null)
                StudySessionEngine.UpdateReviewSchedule(topic, state, date, wasPreviouslyMastered: true, wasWeakRemedial);
        }
        else if (!normalizedPassed && wasPreviouslyMastered)
        {
            var mergeRemedials = batchFailedTopics is not null && !batchFailedTopics.Add(topic.Id);
            if (challenge is not null)
                PopulateRemedialTargets(topic, progress, state, challenge, missedCriteria, detectedRedFlags, mergeRemedials);

            state.EverMastered = true;
            state.Mastered = false;
            state.RemedialReturnToInterview = state.RemedialLessonResumeIndices.Count > 0 || state.RemedialLabIds.Count > 0;
            state.Open = false;
            state.ActiveSince = null;
            state.ActiveOn = null;
            state.ActiveLabId = null;

            if (!mergeRemedials)
            {
                var nextDays = state.WeakReviewStep <= 0 ? 3 : state.WeakReviewStep == 1 ? 7 : 14;
                state.WeakReviewPending = true;
                state.WeakReviewStep = Math.Min(3, Math.Max(1, state.WeakReviewStep + 1));
                state.ReviewOn = date.AddDays(nextDays);
                state.WeakSkills = missedCriteria.Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();
            }
            else
            {
                state.WeakSkills = state.WeakSkills.Concat(missedCriteria).Concat(detectedRedFlags).Distinct(StringComparer.Ordinal).ToArray();
            }

            if (state.RemedialLessonResumeIndices.Count > 0)
            {
                var firstResume = state.RemedialLessonResumeIndices.OrderBy(x => x).First();
                state.Stage = StudyStage.Lesson;
                state.LessonPosition = topic.Source.GetSessionPosition(firstResume);
                state.LessonResumeIndex = firstResume;
            }
            else if (state.RemedialLabIds.Count > 0)
            {
                state.Stage = StudyStage.PracticalLab;
                state.ActiveLabId = FirstOrderedLabId(topic.Source, state.RemedialLabIds);
            }
            else
            {
                state.Stage = StudyStage.Review;
            }

            routedLessons = [.. state.RemedialLessonResumeIndices.OrderBy(x => x)];
            routedLabs = [.. state.RemedialLabIds];
        }

        progress.AssessmentAttempts.Add(new UserAssessmentAttempt(
            Guid.NewGuid(),
            topic.Id,
            record.ScenarioIndex,
            AssessmentAttemptMode.BlindMock,
            string.IsNullOrWhiteSpace(record.EvaluationMode) ? "offline-rubric" : record.EvaluationMode,
            normalizedRecord.MainAnswer,
            cleanFollowUps,
            checkedIndices,
            flagIndices,
            clampedScore,
            effectivePass,
            normalizedPassed,
            missedCriteria,
            routedLessons,
            routedLabs,
            now ?? DateTimeOffset.UtcNow,
            StudyDate: date));

        if (syncPlan && progress.Settings is not null)
            planner.SyncDayPlan(progress, date);
    }

    public int RecordMockInterviewBatch(
        StudyProgress progress,
        DateOnly date,
        IReadOnlyList<(StudyTopic Topic, InterviewSimulationRecord Record)> results,
        int elapsedSeconds = 120,
        DateTimeOffset? now = null)
    {
        ArgumentNullException.ThrowIfNull(progress);
        ArgumentNullException.ThrowIfNull(results);
        if (results.Count == 0) return 0;

        var timestamp = now ?? DateTimeOffset.UtcNow;
        var batchFailedTopics = new HashSet<string>(StringComparer.Ordinal);
        // Record passes before failures so a sibling scenario pass on the same chapter never erases a failure's WeakReviewPending.
        foreach (var (topic, rec) in results.OrderBy(r => r.Record.Passed ? 0 : 1))
            RecordMockInterviewOutcomeCore(topic, progress, date, rec, elapsedSeconds, timestamp, batchFailedTopics, syncPlan: false);

        if (progress.Settings is not null)
            planner.SyncDayPlan(progress, date);

        return results
            .Select(r => r.Topic.Id)
            .Distinct(StringComparer.Ordinal)
            .Count(id => progress.Topics.GetValueOrDefault(id)?.WeakReviewPending == true);
    }

    static (int[] CheckedIndices, int[] FlagIndices) MapRubricIndices(
        InterviewChallenge challenge,
        string[] metCriteria,
        string[] detectedRedFlags)
    {
        var metSet = new HashSet<string>(metCriteria, StringComparer.Ordinal);
        var flagSet = new HashSet<string>(detectedRedFlags, StringComparer.Ordinal);
        var checkedIndices = new List<int>();
        var flagIndices = new List<int>();
        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            if (metSet.Contains(challenge.Rubric[i].Criterion))
                checkedIndices.Add(i);
            if (!string.IsNullOrWhiteSpace(challenge.Rubric[i].RedFlagHint) &&
                flagSet.Contains(challenge.Rubric[i].RedFlagHint!))
                flagIndices.Add(i);
        }
        return ([.. checkedIndices], [.. flagIndices]);
    }

    static void PopulateRemedialTargets(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        InterviewChallenge challenge,
        string[] missedCriteria,
        string[] detectedRedFlags,
        bool mergeExisting = false)
    {
        var missedList = missedCriteria.Where(s => !string.IsNullOrWhiteSpace(s)).Select(s => s.Trim()).ToArray();
        var flagList = detectedRedFlags.Where(s => !string.IsNullOrWhiteSpace(s)).Select(s => s.Trim()).ToArray();
        var missedSet = new HashSet<string>(missedList, StringComparer.OrdinalIgnoreCase);
        var flagSet = new HashSet<string>(flagList, StringComparer.OrdinalIgnoreCase);

        var matchedIndices = new HashSet<int>();
        var exactMissedMatched = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var exactFlagMatched = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            var item = challenge.Rubric[i];
            var criterionHit = missedSet.Contains(item.Criterion.Trim());
            var flagHit = !string.IsNullOrWhiteSpace(item.RedFlagHint) && flagSet.Contains(item.RedFlagHint.Trim());
            if (!criterionHit && !flagHit) continue;
            matchedIndices.Add(i);
            if (criterionHit) exactMissedMatched.Add(item.Criterion.Trim());
            if (flagHit) exactFlagMatched.Add(item.RedFlagHint!.Trim());
        }

        foreach (var unmatchedFlag in flagList.Where(f => !exactFlagMatched.Contains(f)))
        {
            var bestIdx = FindBestFuzzyRubricIndex(challenge.Rubric, unmatchedFlag, matchRedFlagHint: true);
            if (bestIdx >= 0) matchedIndices.Add(bestIdx);
        }

        foreach (var unmatchedMissed in missedList.Where(m => !exactMissedMatched.Contains(m)))
        {
            var bestIdx = FindBestFuzzyRubricIndex(challenge.Rubric, unmatchedMissed, matchRedFlagHint: false);
            if (bestIdx >= 0) matchedIndices.Add(bestIdx);
        }

        var lessonTargets = new HashSet<int>();
        var labTargets = new HashSet<string>(StringComparer.Ordinal);

        foreach (var idx in matchedIndices)
        {
            var item = challenge.Rubric[idx];
            if (item.LinkedLessonResumeIndex is { } resIdx &&
                Enumerable.Range(0, topic.Source.Sessions.Length).Any(i =>
                    !topic.Source.Sessions[i].IsDeprecated &&
                    topic.Source.GetSessionResumeIndex(i) == resIdx))
                lessonTargets.Add(resIdx);

            if (!string.IsNullOrWhiteSpace(item.LinkedLabId) &&
                topic.Source.FindLab(item.LinkedLabId) is not null)
                labTargets.Add(item.LinkedLabId);
        }

        if (mergeExisting)
        {
            foreach (var lessonIdx in lessonTargets)
                if (!state.RemedialLessonResumeIndices.Contains(lessonIdx))
                    state.RemedialLessonResumeIndices.Add(lessonIdx);
            foreach (var labId in labTargets)
                if (!state.RemedialLabIds.Contains(labId))
                    state.RemedialLabIds.Add(labId);
        }
        else
        {
            state.RemedialLessonResumeIndices = [.. lessonTargets];
            state.RemedialLabIds = [.. labTargets];
        }

        // Clear skip overrides and reopen previously completed/skipped remedial labs so the user actually reviews them.
        foreach (var resIdx in lessonTargets)
            state.SkippedLessonResumeIndices.Remove(resIdx);
        foreach (var labId in labTargets)
        {
            state.SkippedLabIds.Remove(labId);
            if (progress.LabProgress.TryGetValue(labId, out var existingLab) &&
                existingLab.Status is LabProgressStatus.Completed or LabProgressStatus.Skipped)
            {
                progress.LabProgress[labId] = StudySessionEngine.ReopenLabProgress(topic, labId, existingLab, DateTimeOffset.UtcNow);
            }
        }
    }

    static int FindBestFuzzyRubricIndex(InterviewRubricItem[] rubric, string query, bool matchRedFlagHint)
    {
        var queryTokens = TokenizeForMatch(query);
        var bestIdx = -1;
        var bestScore = 0.0;
        for (var i = 0; i < rubric.Length; i++)
        {
            var target = matchRedFlagHint ? rubric[i].RedFlagHint : rubric[i].Criterion;
            if (string.IsNullOrWhiteSpace(target)) continue;
            var trimmedTarget = target.Trim();
            if (query.Contains(trimmedTarget, StringComparison.OrdinalIgnoreCase) ||
                trimmedTarget.Contains(query, StringComparison.OrdinalIgnoreCase))
            {
                return i;
            }
            var targetTokens = TokenizeForMatch(trimmedTarget);
            if (queryTokens.Count == 0 || targetTokens.Count == 0) continue;
            var shared = queryTokens.Count(targetTokens.Contains);
            if (shared < 2 && !(shared == 1 && Math.Min(queryTokens.Count, targetTokens.Count) <= 2))
                continue;
            var overlap = (double)shared / Math.Max(queryTokens.Count, targetTokens.Count);
            if (overlap > bestScore)
            {
                bestScore = overlap;
                bestIdx = i;
            }
        }
        return bestScore >= 0.3 ? bestIdx : -1;
    }

    static HashSet<string> TokenizeForMatch(string text)
    {
        var tokens = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var start = -1;
        for (var i = 0; i <= text.Length; i++)
        {
            var isWord = i < text.Length && (char.IsLetterOrDigit(text[i]) || text[i] == '_');
            if (isWord)
            {
                if (start < 0) start = i;
            }
            else if (start >= 0)
            {
                if (i - start >= 3)
                    tokens.Add(text[start..i]);
                start = -1;
            }
        }
        return tokens;
    }

    static string FirstOrderedLabId(Lesson chapter, IReadOnlySet<string> labIds) =>
        chapter.OrderedPracticalLabs()
            .FirstOrDefault(l => labIds.Contains(l.Id))?.Id
        ?? labIds.OrderBy(id => id, StringComparer.Ordinal).First();

    static StudyStage NextRemedialOrFallbackStage(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.RemedialLessonResumeIndices.Count > 0)
            return StudyStage.Lesson;
        if (state.RemedialLabIds.Count > 0)
            return StudyStage.PracticalLab;
        if (topic.Source.IsModularV4)
            return StudyStage.ChapterBriefing;
        var lastIdx = Math.Max(0, topic.Source.Sessions.Length - 1);
        var hasFinishedLessons = state.Sessions.Any(s =>
            s.Completed && s.Stage == StudyStage.Lesson && PrerequisiteGraph.SessionPosition(topic, s) >= lastIdx);
        return hasFinishedLessons ? StudyStage.Assessment : StudyStage.Lesson;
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
