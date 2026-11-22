namespace ILearn.Infrastructure.Learning;

static class ExerciseContent
{
    public static void Validate(CurriculumSnapshot content)
    {
        ValidateCodeExercises(content);
        ValidateInterviews(content.Interviews, content.Lessons);
    }

    static void ValidateCodeExercises(CurriculumSnapshot content)
    {
        var templateIds = content.CodeTemplates.Select(template => template.Id).ToHashSet(StringComparer.Ordinal);
        if (templateIds.Count != content.CodeTemplates.Count || content.CodeTemplates.Any(template =>
            string.IsNullOrWhiteSpace(template.Id) || string.IsNullOrWhiteSpace(template.Title) || string.IsNullOrWhiteSpace(template.Description)))
            throw new InvalidDataException("Code room templates must be complete and have unique keys.");
        if (content.CodeExercises.Select(exercise => exercise.Key).Distinct().Count() != content.CodeExercises.Count ||
            templateIds.Any(id => !content.CodeExercises.Any(exercise => exercise.Template == id)))
            throw new InvalidDataException("Code room keys must be unique and all templates must have an exercise.");
        foreach (var exercise in content.CodeExercises)
            if (string.IsNullOrWhiteSpace(exercise.Subject) || string.IsNullOrWhiteSpace(exercise.Technology) ||
                string.IsNullOrWhiteSpace(exercise.LessonId) || string.IsNullOrWhiteSpace(exercise.LessonTitle) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Id) || string.IsNullOrWhiteSpace(exercise.Activity.Title) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Prompt) || string.IsNullOrWhiteSpace(exercise.Activity.Explanation) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Solution) ||
                exercise.Preparation is not null && string.IsNullOrWhiteSpace(exercise.Preparation) ||
                string.IsNullOrWhiteSpace(exercise.Template) || templateIds.Count > 0 && !templateIds.Contains(exercise.Template))
                throw new InvalidDataException("Incomplete code room exercise: " + exercise.Key);
    }

    static void ValidateInterviews(IReadOnlyList<InterviewSubject> subjects, IReadOnlyList<Lesson> lessons)
    {
        if (subjects.Count == 0 || subjects.Select(subject => subject.Id).Distinct().Count() != subjects.Count)
            throw new InvalidDataException("Interview subjects must be present and unique.");
        var byId = lessons.ToDictionary(lesson => lesson.Id, StringComparer.Ordinal);
        foreach (var subject in subjects)
        {
            if (string.IsNullOrWhiteSpace(subject.Id) || string.IsNullOrWhiteSpace(subject.Title) ||
                string.IsNullOrWhiteSpace(subject.SelectionNote) || !DateOnly.TryParseExact(subject.ReviewedOn, "yyyy-MM-dd", out _) ||
                subject.Questions.Count == 0 || subject.Sources.Count == 0 ||
                subject.Sources.Select(source => source.Id).Distinct().Count() != subject.Sources.Count ||
                subject.Questions.Select(question => question.Activity.Id).Distinct().Count() != subject.Questions.Count ||
                subject.Questions.Select(question => question.Activity.Prompt).Distinct().Count() != subject.Questions.Count)
                throw new InvalidDataException("Invalid interview subject: " + subject.Id);
            foreach (var source in subject.Sources)
                if (string.IsNullOrWhiteSpace(source.Id) || string.IsNullOrWhiteSpace(source.Title) ||
                    !Uri.TryCreate(source.Url, UriKind.Absolute, out var url) || url.Scheme != Uri.UriSchemeHttps ||
                    source.Role is not ("selection" or "verification"))
                    throw new InvalidDataException("Invalid interview source: " + source.Id);
            foreach (var question in subject.Questions)
                if (string.IsNullOrWhiteSpace(question.Category) || question.Level is not ("مقدماتی" or "متوسط" or "پیشرفته") ||
                    string.IsNullOrWhiteSpace(question.Activity.Id) || string.IsNullOrWhiteSpace(question.Activity.Title) ||
                    question.Activity.Kind != "explain" || string.IsNullOrWhiteSpace(question.Activity.Prompt) ||
                    string.IsNullOrWhiteSpace(question.Activity.Explanation) || string.IsNullOrWhiteSpace(question.Activity.Solution) ||
                    string.IsNullOrWhiteSpace(question.Activity.Hint) ||
                    question.Preparation is { } preparation &&
                        (string.IsNullOrWhiteSpace(preparation.ChapterId) || !byId.TryGetValue(preparation.ChapterId, out var chapter) ||
                         chapter.Legacy ||
                         !Enumerable.Range(0, chapter.Sessions.Length).Any(index => chapter.GetSessionResumeIndex(index) == preparation.ResumeIndex)) ||
                    !new[] { "selection", "verification" }.All(role => question.SourceIds.Any(id => subject.Sources.Any(source => source.Id == id && source.Role == role))) ||
                    question.SourceIds.Any(id => !subject.Sources.Any(source => source.Id == id)))
                    throw new InvalidDataException("Incomplete interview question: " + question.Key(subject.Id));
        }
    }
}
