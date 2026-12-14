using System.Globalization;
using ILearn.Application.Curriculum;

namespace ILearn.Application.Assessment.Classic;

/// <summary>Grades classic question assessments, builds grading rubrics, and evaluates learner appeals.</summary>
public static class AssessmentGrader
{
    public static StudyAttempt Grade(StudyTopic topic, StudyTopicProgress state, StudyQuestion[] questions, DateOnly date, int? passThreshold = null)
    {
        if (questions.Length == 0)
            throw new InvalidOperationException("برای این مرحله سؤال تازهٔ تأییدشده موجود نیست.");
        if (state.Draft.Length != questions.Length || state.Draft.Any(string.IsNullOrWhiteSpace))
            throw new ArgumentException("به همهٔ سؤال‌ها پاسخ بده.");

        var wrong = questions.Where((question, index) => !Matches(question, state.Draft[index], topic.Path)).ToArray();
        var score = (questions.Length - wrong.Length) * 100 / questions.Length;
        var weak = wrong.Select(question => question.Skill).Distinct().ToArray();
        return new StudyAttempt(state.Stage, date, [.. state.Draft], score, weak, PassThreshold: passThreshold);
    }

    public static StudyRubricItem[] BuildRubric(StudyTopic topic, StudyQuestion[] questions) =>
        questions.Select(q => new StudyRubricItem(
            q.Skill, q.Answer, q.Feedback, ReferenceAnswer(q),
            q.EffectiveKind, q.AcceptedAnswers, q.TextMode(topic.Path))).ToArray();

    public static StudyAttempt Appeal(StudyTopicProgress state, int index, string reason)
    {
        reason = reason.Trim();
        if (index < 0 || index >= state.Attempts.Count || reason.Length is 0 or > 500)
            throw new ArgumentException("دلیل درخواست را در حداکثر ۵۰۰ نویسه بنویس.");
        var attempt = state.Attempts[index];
        if (attempt.Appeal is not null) return attempt;

        var evidence = attempt.Rubric is { } rubric
            ? string.Join(" ", rubric.Select((item, i) => $"{item.Skill} — {(MatchesRubricItem(item, attempt.Answers[i]) ? "درست است." : item.Feedback)}"))
            : "معیارهای این ثبت قدیمی در سیو موجود نیست و بررسی دوباره به بازبینی نیاز دارد.";
        state.Attempts[index] = attempt with { Appeal = reason, AppealResult = evidence };
        return state.Attempts[index];
    }

    public static string ReferenceAnswer(StudyQuestion question) => question.EffectiveKind switch
    {
        "choice" when question.Options is { } options && int.TryParse(question.Answer, NumberStyles.None, CultureInfo.InvariantCulture, out var index)
            => options[index],
        "multi-choice" when question.Options is { } options => string.Join(" ، ",
            question.Answer.Split(',', StringSplitOptions.TrimEntries)
                .Select(i => options[int.Parse(i, CultureInfo.InvariantCulture)])),
        "order" when question.Options is { } options => string.Join(" ؛ سپس: ",
            question.Answer.Split(',', StringSplitOptions.TrimEntries)
                .Select((i, pos) => $"{pos + 1}) {options[int.Parse(i, CultureInfo.InvariantCulture)]}")),
        "bug-line" => FormatBugLineReference(question),
        _ => question.Answer
    };

    public static bool Matches(StudyQuestion question, string answer, string? path = null)
    {
        if (string.IsNullOrWhiteSpace(answer)) return false;
        return question.EffectiveKind switch
        {
            "choice" or "number" or "bug-line" => ActivityEvaluation.MatchesNumbers(question.Answer, answer),
            "multi-choice" => MatchesMultiChoice(question.Answer, answer, question.Options?.Length ?? 0),
            "order" => MatchesOrder(question.Answer, question.AcceptedAnswers, answer, question.Options?.Length ?? 0),
            "text" or "code-blank" or "code-fix" => ActivityEvaluation.MatchesTextOrCode(
                answer, question.Answer, question.AcceptedAnswers, question.TextMode(path)),
            _ => false
        };
    }

    static string FormatBugLineReference(StudyQuestion question)
    {
        var lines = question.CodeLines();
        if (int.TryParse(question.Answer, NumberStyles.None, CultureInfo.InvariantCulture, out var line) &&
            line >= 1 && line <= lines.Length)
            return $"خط {line}: {lines[line - 1].Trim()}";
        return $"خط {question.Answer}";
    }

    static bool MatchesRubricItem(StudyRubricItem item, string answer)
    {
        var kind = item.Kind ?? (item.Answer.Split(',').All(part =>
            int.TryParse(part.Trim(), NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out _)) ? "number" : "text");
        return kind switch
        {
            "choice" or "number" or "bug-line" => ActivityEvaluation.MatchesNumbers(item.Answer, answer),
            "multi-choice" => MatchesMultiChoice(item.Answer, answer, int.MaxValue),
            "order" => MatchesOrder(item.Answer, item.AcceptedAnswers, answer, -1),
            _ => ActivityEvaluation.MatchesTextOrCode(answer, item.Answer, item.AcceptedAnswers, item.Mode ?? "text")
        };
    }

    static bool MatchesMultiChoice(string expected, string answer, int optionCount)
    {
        var expectedSet = ParseIndexList(expected, optionCount);
        var answerSet = ParseIndexList(answer, optionCount);
        return expectedSet is not null && answerSet is not null &&
               expectedSet.Distinct().Count() == expectedSet.Length &&
               answerSet.Distinct().Count() == answerSet.Length &&
               expectedSet.ToHashSet().SetEquals(answerSet);
    }

    static bool MatchesOrder(string expected, string[]? accepted, string answer, int optionCount)
    {
        var parsed = ParseIndexList(answer, optionCount < 0 ? int.MaxValue : optionCount);
        if (parsed is null || parsed.Distinct().Count() != parsed.Length) return false;
        if (optionCount >= 0 && parsed.Length != optionCount) return false;
        var canonical = string.Join(",", parsed);
        if (canonical == expected) return true;
        return accepted is not null && accepted.Any(alt =>
            string.Join(",", alt.Split(',', StringSplitOptions.TrimEntries)) == canonical);
    }

    static int[]? ParseIndexList(string value, int optionCount)
    {
        var normalized = ActivityEvaluation.NormalizeDigits(value).Trim().Replace('،', ',');
        var parts = normalized.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length == 0) return null;
        var result = new int[parts.Length];
        for (int i = 0; i < parts.Length; i++)
        {
            if (!int.TryParse(parts[i], NumberStyles.None, CultureInfo.InvariantCulture, out var idx) || idx >= optionCount)
                return null;
            result[i] = idx;
        }
        return result;
    }
}
