namespace ILearn.Application.Learning;

public sealed record StudyTopic(
    string Id, string Path, string Title, string Goal, string Why, string[] Prerequisites,
    string Lesson, string Example, string Output, string CommonMistake, string[] Hints,
    Func<int, StudyQuestion[]> Questions,
    Lesson? Source = null, int? AssessmentVariants = null)
{
    public string Language => Path == Domain.Learning.Lesson.CSharpSubject ? "csharp" : "sql";
    public bool CanAssess(int attempts) => AssessmentVariants is null || attempts < AssessmentVariants;
}
