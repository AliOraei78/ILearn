namespace ILearn.Domain.Progress;

public enum StudyStage { Lesson, Practice, Assessment, Recovery, Review, Placement }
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
    public int DailyMinutes { get; set; } = 15;
    public Dictionary<DayOfWeek, int> WeekdayMinutes { get; set; } = [];
    public int? GrowthLimit { get; set; }
    public bool Suggestions { get; set; } = true;
    public int EmergencyMinutes { get; set; } = 2;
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
    public HashSet<int> CheckedProjectItems { get; set; } = [];
    public int WeakReviewStep { get; set; }
    public bool WeakReviewPending { get; set; }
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
    int LessonPosition = 0, int? LessonResumeIndex = null);

public sealed record StudyAttempt(StudyStage Stage, DateOnly Date, string[] Answers, int Score, string[] WeakSkills,
    string? Appeal = null, string? AppealResult = null, StudyRubricItem[]? Rubric = null)
{
    public bool Passed => WeakSkills.Length == 0;
}

public sealed record StudyRubricItem(string Skill, string Answer, string Feedback, string? Reference = null,
    string? Kind = null, string[]? AcceptedAnswers = null, string? Mode = null);
