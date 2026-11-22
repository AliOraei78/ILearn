namespace ILearn.Application.Learning;

public interface ICurriculum
{
    IReadOnlyList<Course> Courses { get; }
    IReadOnlyList<Lesson> Lessons { get; }
    IReadOnlyList<CodeTemplate> CodeTemplates { get; }
    IReadOnlyList<CodeExercise> CodeExercises { get; }
    IReadOnlyList<InterviewSubject> Interviews { get; }
    IReadOnlyDictionary<string, StudyQuestion[][]> StudyAssessments { get; }
    IReadOnlyDictionary<string, int> RetiredActivityXp { get; }

    string CourseTitle(string id) => Courses.FirstOrDefault(course => course.Id == id)?.Title ?? id;
}
