namespace ILearn.Application.Academy;

public static class StudyCatalog
{
    public static IReadOnlyList<StudyTopic> FromCurriculum(IAcademyCatalog curriculum) =>
        [.. curriculum.Lessons.Select(lesson => FromLesson(lesson, curriculum.StudyAssessments.GetValueOrDefault(lesson.Id)))];

    static StudyTopic FromLesson(Lesson lesson, StudyQuestion[][]? variants)
    {
        var first = lesson.Sessions[0];
        return new(
            lesson.Id,
            lesson.Subject,
            lesson.Title,
            string.IsNullOrWhiteSpace(lesson.Objective) ? first.Goal : lesson.Objective,
            lesson.Prerequisites,
            seed => variants is null ? [] : (seed % 8) switch
            {
                0 => variants[0],
                1 => variants[1],
                _ => variants.ElementAtOrDefault(2 + seed / 8) ?? []
            },
            lesson,
            Math.Max(0, (variants?.Length ?? 2) - 2));
    }
}
