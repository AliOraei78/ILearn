namespace ILearn.Features.Study.Interview;

public sealed record InterviewSubmissionPayload(
    string MainAnswer,
    string[] FollowUpAnswers,
    int Score,
    string EvaluationMode,
    string Summary,
    string[] MetCriteria,
    string[] MissedCriteria,
    string[] DetectedRedFlags,
    string NextHint,
    int ScenarioIndex = 0,
    int ElapsedSeconds = 0,
    bool CountAsOfficialReview = false);
