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
            var thresholdRatio = Math.Clamp(passScore, 50, 100) / 100.0;
            var covered = match is not null && (match.Covered || (earned > 0 && earned >= (int)Math.Ceiling(expected.Weight * thresholdRatio)));
            var note = string.IsNullOrWhiteSpace(match?.Note)
                ? (covered ? "پوشش قابل قبول" : "نیازمند توضیح دقیق‌تر")
                : ClipText(match.Note, 400);
            weightedTotal += earned;
            mappedCriteria[i] = new InterviewCriterionScore(expected.Criterion, expected.Weight, earned, covered, note);
        }

        var redFlags = (candidate.DetectedRedFlags ?? [])
            .Select(s => ClipText(s, 180))
            .Where(s => s.Length > 0)
            .Take(4)
            .ToArray();
        var missing = (candidate.MissingPoints ?? [])
            .Select(s => ClipText(s, 180))
            .Where(s => s.Length > 0)
            .Take(5)
            .ToArray();

        var rawScore = modelCriteria.Length > 0 ? weightedTotal : Math.Clamp(candidate.Score, 0, 100);
        if (candidate.Score >= 0 && candidate.Score <= 100 && Math.Abs(rawScore - candidate.Score) <= 10 && modelCriteria.Length > 0)
            rawScore = weightedTotal;
        if (redFlags.Length > 0)
            rawScore = Math.Min(rawScore, Math.Max(0, passScore - 6));

        var finalScore = Math.Clamp(rawScore, 0, 100);
        var passed = InterviewEvaluationResult.IsPassed(finalScore, redFlags, passScore);

        if (missing.Length == 0)
        {
            missing = mappedCriteria.Where(c => !c.Covered).Select(c => c.Criterion).Take(5).ToArray();
            if (missing.Length == 0 && !passed)
            {
                missing = mappedCriteria
                    .Where(c => c.EarnedPoints < c.MaxPoints)
                    .OrderBy(c => (double)c.EarnedPoints / Math.Max(1, c.MaxPoints))
                    .Select(c => c.Criterion)
                    .Take(5)
                    .ToArray();
            }
        }
        var verdict = passed ? "قبول (تسلط مصاحبه‌ای)" : "نیازمند مرور تقویتی";

        return new InterviewEvaluationResult(
            finalScore,
            verdict,
            ClipText(candidate.Summary, 800),
            mappedCriteria,
            missing,
            redFlags,
            string.IsNullOrWhiteSpace(candidate.FollowUpFeedback) ? "پاسخ پیگیری ثبت و بررسی شد." : ClipText(candidate.FollowUpFeedback, 400),
            string.IsNullOrWhiteSpace(candidate.NextHint) ? "نکات جاافتاده در Rubric را با مثال واقعی تمرین کن." : ClipText(candidate.NextHint, 400),
            passScore);
    }

    static string ClipText(string? value, int maxLength)
    {
        if (string.IsNullOrWhiteSpace(value)) return "";
        var trimmed = value.Trim();
        return trimmed.Length <= maxLength ? trimmed : trimmed[..maxLength].TrimEnd();
    }
}
