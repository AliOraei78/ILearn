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
    string NextHint,
    int PassScore = InterviewEvaluationResult.DefaultPassScore)
{
    public const int DefaultPassScore = 70;

    public bool Passed => IsPassed(Score, DetectedRedFlags, PassScore);

    public static bool IsPassed(int score, string[] detectedRedFlags, int passScore = DefaultPassScore) =>
        score >= passScore && detectedRedFlags.Length == 0;
}
