using System.Text.Json.Serialization;

namespace ILearn.Domain.Progress;

[JsonConverter(typeof(JsonStringEnumConverter))]
public enum AssessmentAttemptMode
{
    Official,
    Review,
    TestOut,
    BlindMock,
    Practice
}

/// <summary>Append-only record of an interview or assessment evaluation with targeted remedial routing.</summary>
public sealed record UserAssessmentAttempt(
    Guid Id,
    string ChapterId,
    int ScenarioOrder,
    AssessmentAttemptMode AttemptMode,
    string EvaluationMode,
    string MainAnswer,
    string[] FollowUpAnswers,
    int[] CheckedRubricIndices,
    int[] TriggeredRedFlagIndices,
    int Score,
    int PassThreshold,
    bool Passed,
    string[] MissedCriteria,
    int[] RoutedLessonResumeIndices,
    string[] RoutedLabIds,
    DateTimeOffset CreatedAt,
    DateOnly? StudyDate = null)
{
    public bool Equals(UserAssessmentAttempt? other) =>
        other is not null &&
        Id == other.Id &&
        ChapterId == other.ChapterId &&
        ScenarioOrder == other.ScenarioOrder &&
        AttemptMode == other.AttemptMode &&
        EvaluationMode == other.EvaluationMode &&
        MainAnswer == other.MainAnswer &&
        (FollowUpAnswers ?? []).SequenceEqual(other.FollowUpAnswers ?? []) &&
        (CheckedRubricIndices ?? []).SequenceEqual(other.CheckedRubricIndices ?? []) &&
        (TriggeredRedFlagIndices ?? []).SequenceEqual(other.TriggeredRedFlagIndices ?? []) &&
        Score == other.Score &&
        PassThreshold == other.PassThreshold &&
        Passed == other.Passed &&
        (MissedCriteria ?? []).SequenceEqual(other.MissedCriteria ?? []) &&
        (RoutedLessonResumeIndices ?? []).SequenceEqual(other.RoutedLessonResumeIndices ?? []) &&
        (RoutedLabIds ?? []).SequenceEqual(other.RoutedLabIds ?? []) &&
        CreatedAt == other.CreatedAt &&
        StudyDate == other.StudyDate;

    public override int GetHashCode() =>
        HashCode.Combine(Id, ChapterId, ScenarioOrder, AttemptMode, Score, Passed, CreatedAt, StudyDate);
}
