namespace ILearn.Application.Academy;

public sealed record StudyTopic(
    string Id,
    string Path,
    string Title,
    string Goal,
    string[] Prerequisites,
    Func<int, StudyQuestion[]> Questions,
    Lesson Source,
    int AssessmentVariants)
{
    public bool CanAssess(int attempts) => attempts < AssessmentVariants;
}
