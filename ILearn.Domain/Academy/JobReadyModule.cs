using System.Text.Json.Serialization;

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

public sealed record InterviewRubricItem(
    string Criterion,
    int Weight,
    string RedFlagHint = "");

public sealed record InterviewChallenge(
    string ScenarioTitle,
    string MainQuestion,
    string Code,
    string[] FollowUps,
    string ModelAnswer,
    InterviewRubricItem[] Rubric)
{
    public bool Equals(InterviewChallenge? other) =>
        other is not null &&
        ScenarioTitle == other.ScenarioTitle &&
        MainQuestion == other.MainQuestion &&
        Code == other.Code &&
        FollowUps.SequenceEqual(other.FollowUps) &&
        ModelAnswer == other.ModelAnswer &&
        Rubric.SequenceEqual(other.Rubric);

    public override int GetHashCode() => HashCode.Combine(ScenarioTitle, MainQuestion);
}

public sealed record JobReadyModuleMeta(
    bool IsFoundationPrimer,
    string ProblemSolved,
    string WhenNotToUse,
    string EssentialPrerequisitesNote,
    string ReviewDeepSummary,
    string[] RedFlags,
    string[] ProjectChecklist,
    InterviewChallenge? Interview = null,
    InterviewChallenge[]? AdditionalInterviews = null)
{
    [JsonIgnore]
    public IReadOnlyList<InterviewChallenge> AllInterviews =>
        Interview is null
            ? (AdditionalInterviews ?? [])
            : AdditionalInterviews is { Length: > 0 } extra
                ? [Interview, .. extra]
                : [Interview];

    public bool Equals(JobReadyModuleMeta? other) =>
        other is not null &&
        IsFoundationPrimer == other.IsFoundationPrimer &&
        ProblemSolved == other.ProblemSolved &&
        WhenNotToUse == other.WhenNotToUse &&
        EssentialPrerequisitesNote == other.EssentialPrerequisitesNote &&
        ReviewDeepSummary == other.ReviewDeepSummary &&
        RedFlags.SequenceEqual(other.RedFlags) &&
        ProjectChecklist.SequenceEqual(other.ProjectChecklist) &&
        EqualityComparer<InterviewChallenge?>.Default.Equals(Interview, other.Interview) &&
        (AdditionalInterviews ?? []).SequenceEqual(other.AdditionalInterviews ?? []);

    public override int GetHashCode() => HashCode.Combine(IsFoundationPrimer, ProblemSolved, WhenNotToUse, AdditionalInterviews?.Length ?? 0);
}
