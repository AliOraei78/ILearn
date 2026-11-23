namespace ILearn.Application.Academy;

public interface IAcademyCatalog
{
    IReadOnlyList<Course> Courses { get; }
    IReadOnlyList<Lesson> Lessons { get; }
    IReadOnlyDictionary<string, StudyQuestion[][]> StudyAssessments { get; }
    IReadOnlyDictionary<string, int> RetiredActivityXp { get; }

    string CourseTitle(string id) => Courses.FirstOrDefault(course => course.Id == id)?.Title ?? id;
}
