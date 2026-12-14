using System.Text.RegularExpressions;

namespace ILearn.Infrastructure.Curriculum;

/// <summary>Validates imported/published curriculum integrity across courses, chapters, labs, and dependency graphs.</summary>
static partial class AcademyValidator
{
    [GeneratedRegex("^[a-z0-9][a-z0-9-]*$")]
    internal static partial Regex CourseIdRegex();

    [GeneratedRegex("^[A-Z0-9][A-Z0-9-]*$")]
    internal static partial Regex ChapterIdRegex();

    [GeneratedRegex("^[A-Z0-9][A-Z0-9_-]*$")]
    internal static partial Regex PracticalLabIdRegex();

    public static void Validate(IReadOnlyList<Course> courses, IReadOnlyList<Lesson> lessons)
    {
        if (courses is null || lessons is null || courses.Any(c => c is null) || lessons.Any(l => l is null))
            throw new InvalidDataException("Curriculum courses and lessons must be non-null.");

        var ids = lessons.Select(lesson => lesson.Id).ToHashSet(StringComparer.Ordinal);
        if (ids.Count == 0 || ids.Count != lessons.Count)
            throw new InvalidDataException("Curriculum lessons must be present and unique. Import the curriculum before starting ILearn.");

        var courseIds = courses.Select(course => course.Id).ToHashSet(StringComparer.Ordinal);
        var activeCourses = lessons.Select(lesson => lesson.Subject);
        if (courseIds.Count == 0 || courseIds.Count != courses.Count || !courseIds.SetEquals(activeCourses) ||
            courses.Any(course => string.IsNullOrWhiteSpace(course.Id) || !CourseIdRegex().IsMatch(course.Id) ||
                string.IsNullOrWhiteSpace(course.Title) || string.IsNullOrWhiteSpace(course.DisplayTitle) ||
                course.Summary is null))
            throw new InvalidDataException("Each curriculum course must have a valid id, title, and at least one active chapter.");

        var globalLabIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var lesson in lessons)
        {
            var activeResumeIndices = LessonValidator.Validate(lesson, ids, courseIds);
            PracticalLabValidator.ValidateLabsAndJobReady(lesson, activeResumeIndices, globalLabIds);
        }

        if (lessons.GroupBy(lesson => (lesson.Subject, lesson.Phase))
            .Any(phase => phase.Select(lesson => lesson.PhaseTitle).Distinct().Count() != 1))
            throw new InvalidDataException("Chapters in a course phase must share the phase title.");

        PrerequisiteCycleValidator.ValidateNoCycles(lessons);
    }
}
