using System.Globalization;

namespace ILearn.Infrastructure.Curriculum;

static class AssessmentValidator
{
    public static void Validate(IReadOnlyList<Lesson> lessons, IReadOnlyDictionary<string, StudyQuestion[][]>? assessments)
    {
        if (lessons is null || lessons.Any(l => l is null))
            throw new InvalidDataException("Curriculum lessons and assessments must be non-null.");

        var map = assessments ?? new Dictionary<string, StudyQuestion[][]>(StringComparer.Ordinal);
        var lessonById = lessons.ToDictionary(lesson => lesson.Id, StringComparer.Ordinal);
        var legacyRequiredIds = lessons.Where(l => !l.IsModularV4).Select(l => l.Id).ToHashSet(StringComparer.Ordinal);
        if (!legacyRequiredIds.IsSubsetOf(map.Keys))
            throw new InvalidDataException("Study assessments must cover every curriculum lesson.");

        if (!map.Keys.All(lessonById.ContainsKey))
            throw new InvalidDataException("Study assessments contain unknown chapters.");

        foreach (var (id, variants) in map)
        {
            if (lessonById.TryGetValue(id, out var lesson) && lesson.IsModularV4)
            {
                if (variants is { Length: > 0 })
                    throw new InvalidDataException($"Modular chapter {id} must not contain legacy assessment questions.");
                if ((lesson.JobReady?.AllInterviews.Count ?? 0) == 0)
                    throw new InvalidDataException($"Modular chapter {id} must define at least one interview challenge.");
                continue;
            }

            if (variants is null || variants.Length < 5 ||
                variants.Any(variant => variant is null || variant.Length < 2 ||
                    variant.Any(question => question is null || !ValidStudyQuestion(question))) ||
                variants[0].Select(q => q.Skill).Distinct().Count() != variants[0].Length ||
                variants.Any(variant => !variant.Select(q => q.Skill).SequenceEqual(variants[0].Select(q => q.Skill))) ||
                variants.SelectMany(variant => variant).Select(q => q.Prompt).Distinct().Count() != variants.Sum(variant => variant.Length))
                throw new InvalidDataException("Invalid study assessments for " + id);
        }
    }

    static bool ValidStudyQuestion(StudyQuestion question)
    {
        if (question.ContentVersion < 0 || string.IsNullOrWhiteSpace(question.Skill) ||
            string.IsNullOrWhiteSpace(question.Prompt) || string.IsNullOrWhiteSpace(question.Feedback) ||
            string.IsNullOrWhiteSpace(question.Answer) || !StudyQuestion.ValidKinds.Contains(question.EffectiveKind))
            return false;
        if (question.AcceptedAnswers is { } accepted && (accepted.Length == 0 || accepted.Any(string.IsNullOrWhiteSpace)))
            return false;
        if (question.OptionHints is { } hints && (question.Options is null || hints.Length != question.Options.Length))
            return false;

        return question.EffectiveKind switch
        {
            "choice" => ValidChoice(question),
            "multi-choice" => ValidMultiChoice(question),
            "number" => question.Answer.Split(',').All(value =>
                int.TryParse(value, out var number) && number.ToString(CultureInfo.InvariantCulture) == value),
            "bug-line" => !string.IsNullOrWhiteSpace(question.Code) && question.CodeLines().Length >= 2 &&
                int.TryParse(question.Answer, out var line) && line >= 1 && line <= question.CodeLines().Length &&
                line.ToString(CultureInfo.InvariantCulture) == question.Answer,
            "order" => ValidOrder(question),
            "text" or "code-blank" or "code-fix" => question.Answer.Length <= 400 &&
                (question.AcceptedAnswers is null || question.AcceptedAnswers.All(a => a.Length <= 400)),
            _ => false
        };
    }

    static bool ValidChoice(StudyQuestion question)
    {
        if (question.Options is not { } options || options.Length < 2 || options.Any(string.IsNullOrWhiteSpace) ||
            options.Distinct().Count() != options.Length || !int.TryParse(question.Answer, out var index) ||
            index < 0 || index >= options.Length || index.ToString(CultureInfo.InvariantCulture) != question.Answer)
            return false;
        return question.OptionHints is not { } hints || !hints.Where((_, i) => i != index).Any(string.IsNullOrWhiteSpace);
    }

    static bool ValidMultiChoice(StudyQuestion question)
    {
        if (question.Options is not { } options || options.Length < 3 || options.Any(string.IsNullOrWhiteSpace) ||
            options.Distinct().Count() != options.Length)
            return false;
        var parts = question.Answer.Split(',');
        if (parts.Length < 1 || parts.Distinct().Count() != parts.Length) return false;
        var parsed = new List<int>(parts.Length);
        foreach (var part in parts)
        {
            if (!int.TryParse(part, out var idx) || idx < 0 || idx >= options.Length ||
                idx.ToString(CultureInfo.InvariantCulture) != part)
                return false;
            parsed.Add(idx);
        }
        if (!parsed.SequenceEqual(parsed.Order())) return false;
        return question.OptionHints is not { } hints || !hints.Where((_, i) => !parsed.Contains(i)).Any(string.IsNullOrWhiteSpace);
    }

    static bool ValidOrder(StudyQuestion question)
    {
        if (question.Options is not { } options || options.Length < 2 || options.Any(string.IsNullOrWhiteSpace) ||
            options.Distinct().Count() != options.Length)
            return false;

        bool IsPermutation(string seq)
        {
            var items = seq.Split(',');
            return items.Length == options.Length &&
                   items.All(v => int.TryParse(v, out var idx) && idx.ToString(CultureInfo.InvariantCulture) == v) &&
                   items.Select(int.Parse).Order().SequenceEqual(Enumerable.Range(0, options.Length));
        }

        return IsPermutation(question.Answer) && (question.AcceptedAnswers is null || question.AcceptedAnswers.All(IsPermutation));
    }
}
