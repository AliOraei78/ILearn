namespace ILearn.Infrastructure.Learning;

static class StudyContent
{
    public static void Validate(CurriculumSnapshot content)
    {
        var lessonIds = content.Lessons.Select(lesson => lesson.Id).ToHashSet(StringComparer.Ordinal);
        if (!lessonIds.SetEquals(content.StudyAssessments.Keys))
            throw new InvalidDataException("Study assessments must cover every curriculum lesson.");
        foreach (var (id, variants) in content.StudyAssessments)
        {
            if (variants is null || variants.Length < 5 ||
                variants.Any(variant => variant is null || variant.Length < 2 ||
                    variant.Any(question => question is null || !ValidStudyQuestion(question))) ||
                variants[0].Select(q => q.Skill).Distinct().Count() != variants[0].Length ||
                variants.Any(variant => !variant.Select(q => q.Skill).SequenceEqual(variants[0].Select(q => q.Skill))) ||
                variants.SelectMany(variant => variant).Select(q => q.Prompt).Distinct().Count() != variants.Sum(variant => variant.Length))
                throw new InvalidDataException("Invalid study assessments for " + id);
        }

        var foundationIds = content.StudyFoundations.Select(topic => topic.Id).ToHashSet(StringComparer.Ordinal);
        if (foundationIds.Count != content.StudyFoundations.Count || foundationIds.Overlaps(lessonIds))
            throw new InvalidDataException("Study foundation IDs must be unique.");
        foreach (var topic in content.StudyFoundations)
            if (string.IsNullOrWhiteSpace(topic.Title) || string.IsNullOrWhiteSpace(topic.Goal) ||
                string.IsNullOrWhiteSpace(topic.Lesson) || !content.Courses.Any(course => course.Id == topic.Path) ||
                topic.Prerequisites.Any(id => id == topic.Id || !foundationIds.Contains(id)))
                throw new InvalidDataException("Invalid study foundation: " + topic.Id);
        _ = StudyCatalog.FromCurriculum(content);
    }

    static bool ValidStudyQuestion(StudyQuestion question)
    {
        if (question.ContentVersion < 0 || string.IsNullOrWhiteSpace(question.Skill) || string.IsNullOrWhiteSpace(question.Prompt) ||
            string.IsNullOrWhiteSpace(question.Feedback) || string.IsNullOrWhiteSpace(question.Answer))
            return false;
        if (question.Options is { } options)
            return options.Length >= 2 && options.All(option => !string.IsNullOrWhiteSpace(option)) &&
                options.Distinct().Count() == options.Length && int.TryParse(question.Answer, out var index) &&
                index >= 0 && index < options.Length && index.ToString(System.Globalization.CultureInfo.InvariantCulture) == question.Answer;
        return question.Answer.Split(',').All(value =>
            int.TryParse(value, out var number) && number.ToString(System.Globalization.CultureInfo.InvariantCulture) == value);
    }
}
