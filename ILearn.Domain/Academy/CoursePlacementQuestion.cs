namespace ILearn.Domain.Academy;

public sealed record CoursePlacementQuestion(
    string Skill,
    string Prompt,
    string Code,
    string[] Options,
    string[] OptionHints,
    int AnswerIndex,
    string Feedback,
    string? RecommendedTopicId = null)
{
    public bool Equals(CoursePlacementQuestion? other) =>
        other is not null &&
        Skill == other.Skill &&
        Prompt == other.Prompt &&
        Code == other.Code &&
        Options.SequenceEqual(other.Options) &&
        OptionHints.SequenceEqual(other.OptionHints) &&
        AnswerIndex == other.AnswerIndex &&
        Feedback == other.Feedback &&
        RecommendedTopicId == other.RecommendedTopicId;

    public override int GetHashCode() => HashCode.Combine(Skill, Prompt, AnswerIndex, RecommendedTopicId);
}
