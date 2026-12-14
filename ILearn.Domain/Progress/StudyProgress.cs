namespace ILearn.Domain.Progress;

public enum StudyStage
{
    Lesson = 0,
    Practice = 1,
    Assessment = 2,
    Recovery = 3,
    Review = 4,
    ChapterBriefing = 5,
    PracticalLab = 6
}
public enum StudyFeeling { Easy, Good, Hard, Exhausted }
public enum TopicStudyMode { New, Review }

public sealed class StudyProgress
{
    public StudySettings? Settings { get; set; }
    public Dictionary<string, StudyTopicProgress> Topics { get; set; } = [];
    public Dictionary<string, CoursePlacementResult> CoursePlacements { get; set; } = [];
    public Dictionary<DateOnly, StudyDay> Days { get; set; } = [];
    public Dictionary<DateOnly, int> Overrides { get; set; } = [];
    public DateOnly? SuggestAfter { get; set; }
    public Dictionary<string, UserLabProgress> LabProgress { get; set; } = [];
    public List<UserAssessmentAttempt> AssessmentAttempts { get; set; } = [];
}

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

public sealed class StudySettings
{
    public string[] Paths { get; set; } = [];
    public int DailyMinutes { get; set; } = 30;
    public Dictionary<DayOfWeek, int> WeekdayMinutes { get; set; } = [];
    public int? GrowthLimit { get; set; }
    public bool Suggestions { get; set; } = true;
    public int EmergencyMinutes { get; set; } = 10;
    public int PassThresholdPercent { get; set; } = InterviewEvaluationResult.DefaultPassScore;
    public string Goal { get; set; } = "";
    public string LongTermGoal { get; set; } = "";
}

public sealed class StudyDay
{
    public int PlannedMinutes { get; set; }
    public List<string> Planned { get; set; } = [];
    public StudyFeeling? Feeling { get; set; }
    public bool EmergencyMode { get; set; }
    public int? EmergencyMinutes { get; set; }
    public bool Completed { get; set; }
    public List<StudyExtraRecord> ExtraPractices { get; set; } = [];
}

public sealed record StudyExtraRecord(string Key, string Kind, string TopicId, string Title, int Xp);

public sealed class StudyTopicProgress
{
    public StudyStage Stage { get; set; }
    public int LessonPosition { get; set; }
    public int? LessonResumeIndex { get; set; }
    public Dictionary<string, StudyGuidedResponse> GuidedResponses { get; set; } = [];
    public bool Open { get; set; }
    public string[] Draft { get; set; } = [];
    public int[] DraftQuestionVersions { get; set; } = [];
    public int PracticeTries { get; set; }
    public int Help { get; set; }
    public int HintLevel { get; set; }
    public bool AlternateGuidedPractice { get; set; }
    public DateOnly? ReviewOn { get; set; }
    public int ReviewStep { get; set; }
    public bool Mastered { get; set; }
    public string[] WeakSkills { get; set; } = [];
    public TopicStudyMode? PreferredMode { get; set; }
    public int WeakReviewStep { get; set; }
    public bool WeakReviewPending { get; set; }
    public bool EverMastered { get; set; }
    public bool Skipped { get; set; }
    public bool BriefingCompleted { get; set; }
    public bool SkippedBriefing { get; set; }
    public HashSet<int> SkippedLessonResumeIndices { get; set; } = [];
    public HashSet<string> SkippedLabIds { get; set; } = [];
    public HashSet<int> RemedialLessonResumeIndices { get; set; } = [];
    public HashSet<string> RemedialLabIds { get; set; } = [];
    public bool RemedialReturnToInterview { get; set; }
    public string? ActiveLabId { get; set; }
    public List<InterviewSimulationRecord> InterviewAttempts { get; set; } = [];
    public List<StudyAttempt> Attempts { get; set; } = [];
    public List<StudySession> Sessions { get; set; } = [];
    public DateTimeOffset? ActiveSince { get; set; }
    public DateOnly? ActiveOn { get; set; }
}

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

public sealed record StudyGuidedResponse(string Draft, string[] Choices, bool Checked)
{
    public int ContentVersion { get; init; }
}

public sealed record StudySession(StudyStage Stage, DateOnly Date, bool Completed, int Seconds, int Help,
    int LessonPosition = 0, int? LessonResumeIndex = null, int CreditedMinutes = 0, string? LabId = null,
    bool CountsTowardDailyBudget = true);

public sealed record StudyAttempt(StudyStage Stage, DateOnly Date, string[] Answers, int Score, string[] WeakSkills,
    string? Appeal = null, string? AppealResult = null, StudyRubricItem[]? Rubric = null, int? PassThreshold = null)
{
    public bool Passed => PassThreshold is { } threshold
        ? Score >= threshold
        : WeakSkills.Length == 0;
}

public sealed record StudyRubricItem(string Skill, string Answer, string Feedback, string? Reference = null,
    string? Kind = null, string[]? AcceptedAnswers = null, string? Mode = null);
