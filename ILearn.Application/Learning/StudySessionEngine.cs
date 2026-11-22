using System.Globalization;
using System.Text.Json;

namespace ILearn.Application.Learning;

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
        else if (placement) throw new InvalidOperationException("تعیین سطح برای درس جدید در دسترس است.");
        if (task is null) throw new InvalidOperationException("این درس فعلاً نیاز به فعالیت ندارد.");
        var plan = planner.Plan(progress, date, now, task);
        if (plan.Count == 0)
            throw new InvalidOperationException("بودجهٔ امروز برای این فعالیت کافی نیست. از تقویم می‌توانی زمان امروز را تغییر بدهی.");

        if (!progress.Topics.TryGetValue(topic.Id, out var state)) progress.Topics[topic.Id] = state = new();
        foreach (var other in progress.Topics.Values.Where(other => other.ActiveSince is not null && other != state))
            Pause(other, now);
        StudyPlanner.RememberPlan(progress, date, plan);
        state.Stage = task.Stage;
        if (state.Stage == StudyStage.Lesson && topic.Source is { } chapter)
        {
            state.LessonPosition = task.LessonPosition;
            state.LessonResumeIndex = chapter.GetSessionResumeIndex(state.LessonPosition);
        }
        state.Open = true;
        DiscardOutdatedAnswers(topic, state);
        if (state.ActiveOn != date) Pause(state, now);
        state.ActiveSince ??= now;
        state.ActiveOn = date;
        return state;
    }

    public static StudyQuestion[] Questions(StudyTopic topic, StudyTopicProgress state)
        => state.Stage switch
        {
            StudyStage.Lesson => [],
            StudyStage.Practice when topic.Source is null => topic.Questions(state.PracticeVariation ?? 8 * state.PracticeTries),
            StudyStage.Practice => topic.Questions(state.AlternateGuidedPractice ? 1 : 0),
            StudyStage.Recovery => topic.Questions(RecoverySeed(topic, state))
                .Where(question => state.WeakSkills.Contains(question.Skill)).ToArray(),
            StudyStage.Placement => topic.Questions(8 * state.Attempts.Count + 2),
            _ => topic.Questions(8 * state.Attempts.Count + 3)
        };

    static int RecoverySeed(StudyTopic topic, StudyTopicProgress state)
    {
        if (topic.Source is null) return 8 * state.PracticeTries + 1;
        return state.AlternateGuidedPractice ? 0 : 1;
    }

    public static void SetPracticeVariation(StudyTopic topic, StudyTopicProgress state, string modelOutput)
    {
        if (topic.Source is not null || state.Stage != StudyStage.Practice || !state.Open || state.ActiveSince is null ||
            state.PracticeVariation is not null || state.PracticeTries > 0 || state.HintLevel > 0 ||
            state.Draft.Any(answer => !string.IsNullOrWhiteSpace(answer)))
            throw new InvalidOperationException("نمونهٔ تازه را پیش از شروع پاسخ‌دادن می‌توانی بگیری.");
        try
        {
            using var doc = JsonDocument.Parse(modelOutput);
            if (doc.RootElement.ValueKind == JsonValueKind.Number && doc.RootElement.TryGetInt32(out var value) &&
                value is >= 1 and <= 8)
            {
                state.PracticeVariation = 8 * value + 4;
                return;
            }
        }
        catch (JsonException) { }
        throw new ArgumentException("پیشنهاد AI معتبر نبود. تمرین آماده همچنان در دسترس است.");
    }

    public static bool AllowsHelp(StudyStage stage) => stage is StudyStage.Practice or StudyStage.Recovery;

    public static string[] Hints(StudyTopic topic, StudyTopicProgress state)
    {
        if (!AllowsHelp(state.Stage)) return [];
        if (topic.Source is null) return topic.Hints;
        var questions = Questions(topic, state);
        var skills = string.Join(" و ", questions.Select(question => question.Skill));
        return
        [
            $"این تمرین دربارهٔ {skills} است. برای هر سؤال مشخص کن دقیقاً چه چیزی باید به دست بیاوری.",
            "ورودی و شرط هر سؤال را جدا بنویس. اگر کد دارد، مشخص کن هر خط یا بخش با ورودی چه می‌کند.",
            "نتیجه‌ای را که انتظار داری یادداشت کن. اگر چند گزینه داری، گزینه‌هایی را کنار بگذار که با یکی از شرط‌های سؤال ناسازگارند.",
            "یکی از مثال‌های حل‌شدهٔ همین فصل را باز کن. ببین کدام گامِ مثال در این سؤال هم کاربرد دارد.",
            string.Join(" ", questions.Select(question =>
                $"{question.Skill} — پاسخ: {ReferenceAnswer(question)}. {question.Feedback}"))
        ];
    }

    public static string ReferenceAnswer(StudyQuestion question) => question.Options is { } options
        ? options[int.Parse(question.Answer, CultureInfo.InvariantCulture)] : question.Answer;

    public static void Help(StudyTopic topic, StudyTopicProgress state, bool model = false)
    {
        if (!state.Open || !AllowsHelp(state.Stage) || state.ActiveSince is null)
            throw new InvalidOperationException("راهنما در تمرین در دسترس است.");
        if (!model && state.HintLevel >= Hints(topic, state).Length) return;
        state.Help++;
        if (!model) state.HintLevel++;
    }

    public static void Draft(StudyTopic topic, StudyTopicProgress state, string[] answers)
    {
        var questions = Questions(topic, state);
        if (answers.Length != questions.Length || answers.Any(a => a.Length > 100))
            throw new ArgumentException("پاسخ معتبر نیست.");
        state.Draft = [.. answers];
        state.DraftQuestionVersions = questions.Select(question => question.ContentVersion).ToArray();
    }

    static void DiscardOutdatedAnswers(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.Draft.Length == 0) return;
        var questions = Questions(topic, state);
        var versions = questions.Select(question => question.ContentVersion).ToArray();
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

    public static void RecordGuidedResponse(StudyTopic topic, StudyTopicProgress state, string id, StudyGuidedResponse response)
    {
        if (!state.Open || state.ActiveSince is null || state.Stage != StudyStage.Lesson || topic.Source is not { } chapter)
            throw new InvalidOperationException("این تمرین را از بخش فعال درس باز کن.");

        var part = chapter.Sessions[state.LessonPosition];
        var activity = part.ActivityIds.Contains(id)
            ? chapter.Activities.Single(item => item.Id == id)
            : part.Practice?.AsExercise(chapter.GetSessionResumeIndex(state.LessonPosition));
        if (activity is null || activity.Id != id)
            throw new InvalidOperationException("این تمرین را از بخش فعال درس باز کن.");

        if (!response.Checked && string.IsNullOrWhiteSpace(response.Draft) && response.Choices.Length == 0)
        {
            state.GuidedResponses.Remove(id);
            return;
        }
        if (activity.Kind == "choice")
        {
            if (response.Choices.Length == 0 || !activity.Multiple && response.Choices.Length != 1 ||
                response.Choices.Distinct().Count() != response.Choices.Length || response.Choices.Any(value =>
                    !int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out var index) || index >= activity.Options.Length))
                throw new ArgumentException("یک انتخاب معتبر ثبت کن.");
        }
        else if (string.IsNullOrWhiteSpace(response.Draft) || response.Draft.Length > 16000)
            throw new ArgumentException("پاسخ تمرین را در حداکثر ۱۶ هزار نویسه بنویس.");

        state.GuidedResponses[id] = response with { ContentVersion = activity.ContentVersion };
    }

    public static int Elapsed(StudyTopicProgress state, DateTimeOffset now)
        => state.ActiveSince is { } start ? (int)Math.Clamp((now - start).TotalSeconds, 0, 24 * 60 * 60) : 0;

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
            bool hasNext = topic.Source is { } source && state.LessonPosition + 1 < source.Sessions.Length;
            Finish(state, date, now, hasNext ? StudyStage.Lesson : StudyStage.Practice);
            if (hasNext)
            {
                state.LessonPosition++;
                state.LessonResumeIndex = topic.Source!.GetSessionResumeIndex(state.LessonPosition);
            }
            return null;
        }

        var questions = Questions(topic, state);
        if (questions.Length == 0)
            throw new InvalidOperationException("برای این مرحله سؤال تازهٔ تأییدشده موجود نیست.");
        if (state.Draft.Length != questions.Length || state.Draft.Any(string.IsNullOrWhiteSpace))
            throw new ArgumentException("به همهٔ سؤال‌ها پاسخ بده.");
        var wrong = questions.Where((question, index) => !Matches(question, state.Draft[index])).ToArray();
        var score = (questions.Length - wrong.Length) * 100 / questions.Length;
        var weak = wrong.Select(question => question.Skill).Distinct().ToArray();
        var result = new StudyAttempt(state.Stage, date, [.. state.Draft], score, weak);
        if (AllowsHelp(state.Stage))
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
                state.PracticeVariation = null;
                if (topic.Source is not null)
                {
                    state.AlternateGuidedPractice = !state.AlternateGuidedPractice;
                    state.HintLevel = 0;
                }
            }
            return result;
        }

        result = result with { Rubric = questions.Select(q => new StudyRubricItem(q.Skill, q.Answer, q.Feedback, ReferenceAnswer(q))).ToArray() };
        state.Attempts.Add(result);
        state.WeakSkills = weak;
        state.Mastered = score >= PassScore && result.Passed;
        if (state.Mastered)
        {
            state.ReviewStep = state.Stage == StudyStage.Review ? state.ReviewStep + 1 : 0;
            state.ReviewOn = !topic.CanAssess(state.Attempts.Count) ? null : state.ReviewStep switch
            {
                0 => date.AddDays(1),
                1 => date.AddDays(6),
                2 => date.AddDays(14),
                _ => null
            };
        }
        else
        {
            state.ReviewOn = null;
            state.ReviewStep = 0;
        }
        var next = state.Mastered ? StudyStage.Review :
            state.Stage == StudyStage.Placement ? StudyStage.Lesson : StudyStage.Recovery;
        Finish(state, date, now, next);
        return result;
    }

    public static StudyAttempt Appeal(StudyTopicProgress state, int index, string reason)
    {
        reason = reason.Trim();
        if (index < 0 || index >= state.Attempts.Count || reason.Length is 0 or > 500)
            throw new ArgumentException("دلیل درخواست را در حداکثر ۵۰۰ نویسه بنویس.");
        var attempt = state.Attempts[index];
        if (attempt.Appeal is not null) return attempt;
        var evidence = attempt.Rubric is { } rubric
            ? string.Join(" ", rubric.Select((item, i) => $"{item.Skill} — {(Matches(item.Answer, attempt.Answers[i]) ? "درست است." : item.Feedback)}"))
            : "معیارهای این ثبت قدیمی در سیو موجود نیست و بررسی دوباره به بازبینی نیاز دارد.";
        state.Attempts[index] = attempt with { Appeal = reason, AppealResult = evidence };
        return state.Attempts[index];
    }

    static bool Matches(StudyQuestion question, string answer) => Matches(question.Answer, answer);

    static bool Matches(string expected, string answer)
    {
        var normalized = string.Concat(answer.Trim().Select(c => c switch
        {
            >= '۰' and <= '۹' => (char)('0' + c - '۰'),
            >= '٠' and <= '٩' => (char)('0' + c - '٠'),
            '−' => '-',
            '،' => ',',
            _ => c
        }));
        var parts = normalized.Split(',', StringSplitOptions.TrimEntries);
        return parts.Length == expected.Count(c => c == ',') + 1 &&
            parts.All(part => int.TryParse(part, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out _)) &&
            string.Join(",", parts.Select(part => int.Parse(part, CultureInfo.InvariantCulture))) == expected;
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
        state.PracticeVariation = null;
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
