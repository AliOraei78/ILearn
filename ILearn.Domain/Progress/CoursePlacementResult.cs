namespace ILearn.Domain.Progress;

public sealed record CoursePlacementResult(
    DateOnly Date,
    int Score,
    int CorrectCount,
    int TotalCount,
    bool NeedsFoundationPrimer,
    string[] RecommendedReviewTopics,
    string[] RecommendedNewTopics,
    bool SkippedAsBeginner = false,
    int UnknownCount = 0);
