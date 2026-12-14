using System.Text.Json.Serialization;

namespace ILearn.Domain.Academy;

public sealed record InterviewRubricItem(
    string Criterion,
    int Weight,
    string RedFlagHint = "",
    int? LinkedLessonResumeIndex = null,
    string? LinkedLabId = null);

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
    InterviewChallenge? Interview = null,
    InterviewChallenge[]? AdditionalInterviews = null,
    string CoreQuestion = "",
    string BigPicture = "",
    int BriefingEstimatedMinutes = 7,
    int InterviewEstimatedMinutes = 20,
    bool UsesModularFlow = false)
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
        EqualityComparer<InterviewChallenge?>.Default.Equals(Interview, other.Interview) &&
        (AdditionalInterviews ?? []).SequenceEqual(other.AdditionalInterviews ?? []) &&
        CoreQuestion == other.CoreQuestion &&
        BigPicture == other.BigPicture &&
        BriefingEstimatedMinutes == other.BriefingEstimatedMinutes &&
        InterviewEstimatedMinutes == other.InterviewEstimatedMinutes &&
        UsesModularFlow == other.UsesModularFlow;

    public override int GetHashCode() => HashCode.Combine(
        IsFoundationPrimer, ProblemSolved, WhenNotToUse, AdditionalInterviews?.Length ?? 0,
        CoreQuestion, BriefingEstimatedMinutes, InterviewEstimatedMinutes, UsesModularFlow);
}
