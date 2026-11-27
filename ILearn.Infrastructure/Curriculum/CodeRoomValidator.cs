namespace ILearn.Infrastructure.Curriculum;

static class CodeRoomValidator
{
    public static void Validate(CurriculumSnapshot content)
    {
        var courseIds = content.Courses.Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        var subjectIds = content.CodeSubjects.Select(s => s.Id).ToHashSet(StringComparer.Ordinal);
        if (subjectIds.Count == 0 || subjectIds.Count != content.CodeSubjects.Count ||
            content.CodeSubjects.Any(s => string.IsNullOrWhiteSpace(s.Id) || string.IsNullOrWhiteSpace(s.Title) ||
                s.CourseId is not null && !courseIds.Contains(s.CourseId)))
            throw new InvalidDataException("Code room subjects must be complete, unique, and reference valid courses.");

        var templateIds = content.CodeTemplates.Select(template => template.Id).ToHashSet(StringComparer.Ordinal);
        if (templateIds.Count == 0 || templateIds.Count != content.CodeTemplates.Count || content.CodeTemplates.Any(template =>
            string.IsNullOrWhiteSpace(template.Id) || string.IsNullOrWhiteSpace(template.Title) || string.IsNullOrWhiteSpace(template.Description)))
            throw new InvalidDataException("Code room templates must be complete and have unique keys.");

        if (content.CodeExercises.Select(exercise => exercise.Key).Distinct().Count() != content.CodeExercises.Count ||
            templateIds.Any(id => !content.CodeExercises.Any(exercise => exercise.Template == id)))
            throw new InvalidDataException("Code room keys must be unique and all templates must have an exercise.");

        var subjectById = content.CodeSubjects.ToDictionary(s => s.Id, StringComparer.Ordinal);
        var lessonsByCourse = content.Lessons
            .GroupBy(l => l.Subject, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => g.Select(l => l.Id).ToHashSet(StringComparer.Ordinal), StringComparer.Ordinal);

        foreach (var exercise in content.CodeExercises)
        {
            if (string.IsNullOrWhiteSpace(exercise.Subject) || !subjectById.TryGetValue(exercise.Subject, out var codeSubject) ||
                string.IsNullOrWhiteSpace(exercise.Technology) ||
                string.IsNullOrWhiteSpace(exercise.LessonId) || string.IsNullOrWhiteSpace(exercise.LessonTitle) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Id) || string.IsNullOrWhiteSpace(exercise.Activity.Title) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Prompt) || string.IsNullOrWhiteSpace(exercise.Activity.Explanation) ||
                string.IsNullOrWhiteSpace(exercise.Activity.Solution) ||
                exercise.Preparation is not null && string.IsNullOrWhiteSpace(exercise.Preparation) ||
                string.IsNullOrWhiteSpace(exercise.Template) || !templateIds.Contains(exercise.Template))
                throw new InvalidDataException("Incomplete code room exercise: " + exercise.Key);

            if (codeSubject.CourseId is { } activeCourse &&
                (!lessonsByCourse.TryGetValue(activeCourse, out var validLessonIds) || !validLessonIds.Contains(exercise.LessonId)))
                throw new InvalidDataException($"Code room exercise '{exercise.Key}' references unknown lesson '{exercise.LessonId}' for active course '{activeCourse}'.");
        }
    }
}
