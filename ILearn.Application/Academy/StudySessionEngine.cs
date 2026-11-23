namespace ILearn.Application.Academy;

public sealed class StudySessionEngine(StudyPlanner planner, int passScore = 80)
{
    public int PassScore { get; } = passScore;

    public StudyTopicProgress Start(StudyProgress progress, StudyTopic topic, DateOnly date, DateTimeOffset now,
        bool placement = false)
    {
        if (progress.Settings?.Paths.Contains(topic.Path) != true || !planner.Unlocked(topic, progress))
            throw new InvalidOperationException("ابتدا مسیر و پیش‌نیازهای این درس را کامل کن.");
        var task = planner.Next(topic, progress, date);
        if (placement && task?.Stage == StudyStage.Lesson && !progress.Topics.ContainsKey(topic.Id))
            task = planner.Task(topic, StudyStage.Placement);
        else if (placement)
            throw new InvalidOperationException("تعیین سطح برای درس جدید در دسترس است.");
        if (task is null)
            throw new InvalidOperationException("این درس فعلاً نیاز به فعالیت ندارد.");
        var plan = planner.Plan(progress, date, now, task);
        if (plan.Count == 0)
            throw new InvalidOperationException("بودجهٔ امروز برای این فعالیت کافی نیست. از تقویم می‌توانی زمان امروز را تغییر بدهی.");

        if (!progress.Topics.TryGetValue(topic.Id, out var state)) progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            Pause(other, now);
        StudyPlanner.RememberPlan(progress, date, plan);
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
            return null;
        }

        var questions = Questions(topic, state);
        var result = AssessmentGrader.Grade(topic, state, questions, date);

        if (StudyHintProvider.AllowsHelp(state.Stage))
        {
            if (result.Passed)
            {
                Finish(state, date, now, StudyStage.Assessment);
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
        UpdateReviewSchedule(topic, state, date);
        var next = state.Mastered
            ? StudyStage.Review
            : state.Stage == StudyStage.Placement ? StudyStage.Lesson : StudyStage.Recovery;
        Finish(state, date, now, next);
        return result;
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
        state.ReviewOn = !topic.CanAssess(state.Attempts.Count) ? null : state.ReviewStep switch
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
