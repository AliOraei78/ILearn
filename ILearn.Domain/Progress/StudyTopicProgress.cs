namespace ILearn.Domain.Progress;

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
    public int ReviewIntervalDays { get; set; }
    public DateOnly? LastLapseOn { get; set; }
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

public sealed record StudyGuidedResponse(string Draft, string[] Choices, bool Checked)
{
    public int ContentVersion { get; init; }
}

public sealed record StudySession(StudyStage Stage, DateOnly Date, bool Completed, int Seconds, int Help,
    int LessonPosition = 0, int? LessonResumeIndex = null, int CreditedMinutes = 0, string? LabId = null,
    bool CountsTowardDailyBudget = true);
