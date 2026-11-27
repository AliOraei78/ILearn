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
    public int TotalVariants => AssessmentVariants > 0 ? AssessmentVariants + 2 : 0;

    public bool CanAssess(int attempts) => AssessmentVariants > 0;

    public bool HasFreshAssessment(int attempts) => attempts < AssessmentVariants;

    public int AssessmentCycle(int attempts) =>
        AssessmentVariants > 0 && attempts >= AssessmentVariants ? attempts / AssessmentVariants : 0;

    public StudyQuestion[] GuidedPracticeVariant(int variantIndex) =>
        Questions(Math.Abs(variantIndex) % 2);

    public StudyQuestion[] IndependentVariant(int variantIndex) =>
        AssessmentVariants <= 0 ? [] : Questions(8 * (Math.Abs(variantIndex) % AssessmentVariants) + 3);
}
