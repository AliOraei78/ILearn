namespace ILearn.Domain.Progress;

public sealed record InterviewSimulationRecord(
    DateOnly Date,
    string MainAnswer,
    string[] FollowUpAnswers,
    int Score,
    bool Passed,
    string EvaluationMode,
    string Summary,
    string[] MetCriteria,
    string[] MissedCriteria,
    string[] DetectedRedFlags,
    string NextHint,
    int ScenarioIndex = 0);

public sealed record StudyAttempt(StudyStage Stage, DateOnly Date, string[] Answers, int Score, string[] WeakSkills,
    string? Appeal = null, string? AppealResult = null, StudyRubricItem[]? Rubric = null, int? PassThreshold = null)
{
    public bool Passed => PassThreshold is { } threshold
        ? Score >= threshold
        : WeakSkills.Length == 0;
}

public sealed record StudyRubricItem(string Skill, string Answer, string Feedback, string? Reference = null,
    string? Kind = null, string[]? AcceptedAnswers = null, string? Mode = null);
