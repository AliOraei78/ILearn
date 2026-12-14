using System.Text.Json.Serialization;

namespace ILearn.Domain.Academy;

[JsonConverter(typeof(JsonStringEnumConverter))]
public enum StudySessionType
{
    ChapterBriefing,
    Lesson,
    PracticalLab,
    Interview
}

[JsonConverter(typeof(JsonStringEnumConverter))]
public enum LabTier
{
    MicroLab,
    CrisisLab
}

[JsonConverter(typeof(JsonStringEnumConverter))]
public enum LabArchetype
{
    TechniqueVsWithout,
    BugAndFix,
    PerformanceBenchmark,
    ComparisonXY
}

/// <summary>Structured PRIMM practical lab attached to a chapter and zero, one, or two related lessons.</summary>
public sealed record PracticalLab(
    string Id,
    int SortOrder,
    string Title,
    LabTier LabTier,
    LabArchetype LabArchetype,
    int EstimatedMinutes,
    int[] LinkedLessonResumeIndices,
    string IsolatedModulePath,
    string RequiredPackagesAndSetup,
    string? InitialExperimentCode,
    string PredictPrompt,
    string HowToRunAndObserve,
    string ExpectedInitialOutput,
    string FixOrNextMissionAndAcceptanceCriteria,
    string? InterviewTrapHandsOnTest,
    string? AntiPatternAndWhenNotToUse,
    string? FailureModeAndEdgeCase,
    string? TradeoffAndTestabilityCheck,
    string ReferenceSolutionSpoiler,
    string ReadmeLogTemplate)
{
    public bool Equals(PracticalLab? other) =>
        other is not null &&
        Id == other.Id &&
        SortOrder == other.SortOrder &&
        Title == other.Title &&
        LabTier == other.LabTier &&
        LabArchetype == other.LabArchetype &&
        EstimatedMinutes == other.EstimatedMinutes &&
        (LinkedLessonResumeIndices ?? []).SequenceEqual(other.LinkedLessonResumeIndices ?? []) &&
        IsolatedModulePath == other.IsolatedModulePath &&
        RequiredPackagesAndSetup == other.RequiredPackagesAndSetup &&
        InitialExperimentCode == other.InitialExperimentCode &&
        PredictPrompt == other.PredictPrompt &&
        HowToRunAndObserve == other.HowToRunAndObserve &&
        ExpectedInitialOutput == other.ExpectedInitialOutput &&
        FixOrNextMissionAndAcceptanceCriteria == other.FixOrNextMissionAndAcceptanceCriteria &&
        InterviewTrapHandsOnTest == other.InterviewTrapHandsOnTest &&
        AntiPatternAndWhenNotToUse == other.AntiPatternAndWhenNotToUse &&
        FailureModeAndEdgeCase == other.FailureModeAndEdgeCase &&
        TradeoffAndTestabilityCheck == other.TradeoffAndTestabilityCheck &&
        ReferenceSolutionSpoiler == other.ReferenceSolutionSpoiler &&
        ReadmeLogTemplate == other.ReadmeLogTemplate;

    public override int GetHashCode() => HashCode.Combine(Id, SortOrder, Title, LabTier, LabArchetype, EstimatedMinutes);
}
