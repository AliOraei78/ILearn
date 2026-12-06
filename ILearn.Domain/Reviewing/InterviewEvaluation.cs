namespace ILearn.Domain.Reviewing;

public sealed record InterviewCriterionScore(
    string Criterion,
    int MaxPoints,
    int EarnedPoints,
    bool Covered,
    string Note);

public sealed record InterviewEvaluationResult(
    int Score,
    string Verdict,
    string Summary,
    InterviewCriterionScore[] CriterionScores,
    string[] MissingPoints,
    string[] DetectedRedFlags,
    string FollowUpFeedback,
    string NextHint)
{
    public const int DefaultPassScore = 80;

    public bool Passed => IsPassed(Score, DetectedRedFlags);

    public static bool IsPassed(int score, string[] detectedRedFlags, int passScore = DefaultPassScore) =>
        score >= passScore && detectedRedFlags.Length == 0;
}
