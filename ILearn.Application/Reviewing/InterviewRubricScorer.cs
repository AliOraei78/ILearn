namespace ILearn.Application.Reviewing;

public sealed record InterviewCriterionCandidate(
    string? Criterion,
    int EarnedPoints,
    bool Covered,
    string? Note);

public sealed record InterviewEvaluationCandidate(
    int Score,
    string Summary,
    InterviewCriterionCandidate[]? CriterionScores,
    string[]? MissingPoints,
    string[]? DetectedRedFlags,
    string? FollowUpFeedback,
    string? NextHint);

public static class InterviewRubricScorer
{
    public static InterviewEvaluationResult Evaluate(
        InterviewChallenge challenge,
        InterviewEvaluationCandidate candidate,
        int passScore = InterviewEvaluationResult.DefaultPassScore)
    {
        var modelCriteria = candidate.CriterionScores ?? [];
        var mappedCriteria = new InterviewCriterionScore[challenge.Rubric.Length];
        var weightedTotal = 0;

        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            var expected = challenge.Rubric[i];
            var match = modelCriteria.FirstOrDefault(c =>
                            !string.IsNullOrWhiteSpace(c.Criterion) &&
                            string.Equals(c.Criterion.Trim(), expected.Criterion.Trim(), StringComparison.OrdinalIgnoreCase))
                        ?? modelCriteria.FirstOrDefault(c =>
                            !string.IsNullOrWhiteSpace(c.Criterion) &&
                            (c.Criterion.Contains(expected.Criterion, StringComparison.OrdinalIgnoreCase) ||
                             expected.Criterion.Contains(c.Criterion, StringComparison.OrdinalIgnoreCase)))
                        ?? (i < modelCriteria.Length ? modelCriteria[i] : null);

            var earned = match is null
                ? 0
                : Math.Clamp(match.EarnedPoints, 0, expected.Weight);
            var covered = match is not null && (match.Covered || earned >= (int)Math.Ceiling(expected.Weight * 0.7));
            var note = string.IsNullOrWhiteSpace(match?.Note)
                ? (covered ? "پوشش قابل قبول" : "نیازمند توضیح دقیق‌تر")
                : match.Note.Trim();
            weightedTotal += earned;
            mappedCriteria[i] = new InterviewCriterionScore(expected.Criterion, expected.Weight, earned, covered, note);
        }

        var redFlags = (candidate.DetectedRedFlags ?? [])
            .Where(s => !string.IsNullOrWhiteSpace(s))
            .Select(s => s.Trim())
            .Take(4)
            .ToArray();
        var missing = (candidate.MissingPoints ?? [])
            .Where(s => !string.IsNullOrWhiteSpace(s))
            .Select(s => s.Trim())
            .Take(5)
            .ToArray();

        if (missing.Length == 0)
            missing = mappedCriteria.Where(c => !c.Covered).Select(c => c.Criterion).Take(5).ToArray();

        var rawScore = modelCriteria.Length > 0 ? weightedTotal : Math.Clamp(candidate.Score, 0, 100);
        if (candidate.Score >= 0 && candidate.Score <= 100 && Math.Abs(rawScore - candidate.Score) <= 10 && modelCriteria.Length > 0)
            rawScore = weightedTotal;
        if (redFlags.Length > 0)
            rawScore = Math.Min(rawScore, 74);

        var finalScore = Math.Clamp(rawScore, 0, 100);
        var passed = InterviewEvaluationResult.IsPassed(finalScore, redFlags, passScore);
        var verdict = passed ? "قبول (تسلط مصاحبه‌ای)" : "نیازمند مرور تقویتی";

        return new InterviewEvaluationResult(
            finalScore,
            verdict,
            candidate.Summary.Trim(),
            mappedCriteria,
            missing,
            redFlags,
            string.IsNullOrWhiteSpace(candidate.FollowUpFeedback) ? "پاسخ پیگیری ثبت و بررسی شد." : candidate.FollowUpFeedback.Trim(),
            string.IsNullOrWhiteSpace(candidate.NextHint) ? "نکات جاافتاده در Rubric را با مثال واقعی تمرین کن." : candidate.NextHint.Trim());
    }
}
