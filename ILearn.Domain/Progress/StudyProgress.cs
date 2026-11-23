namespace ILearn.Domain.Progress;

public enum StudyStage { Lesson, Practice, Assessment, Recovery, Review, Placement }
public enum StudyFeeling { Easy, Good, Hard, Exhausted }

public sealed class StudyProgress
{
    public StudySettings? Settings { get; set; }
    public Dictionary<string, StudyTopicProgress> Topics { get; set; } = [];
    public Dictionary<DateOnly, StudyDay> Days { get; set; } = [];
    public Dictionary<DateOnly, int> Overrides { get; set; } = [];
    public DateOnly? SuggestAfter { get; set; }
}

public sealed class StudySettings
{
    public string[] Paths { get; set; } = [];
    public int DailyMinutes { get; set; } = 15;
    public Dictionary<DayOfWeek, int> WeekdayMinutes { get; set; } = [];
    public int? GrowthLimit { get; set; }
    public bool Suggestions { get; set; } = true;
    public string Goal { get; set; } = "";
    public string LongTermGoal { get; set; } = "";
}

public sealed class StudyDay
{
    public int PlannedMinutes { get; set; }
    public List<string> Planned { get; set; } = [];
    public StudyFeeling? Feeling { get; set; }
}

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
    int LessonPosition = 0, int? LessonResumeIndex = null);

public sealed record StudyAttempt(StudyStage Stage, DateOnly Date, string[] Answers, int Score, string[] WeakSkills,
    string? Appeal = null, string? AppealResult = null, StudyRubricItem[]? Rubric = null)
{
    public bool Passed => WeakSkills.Length == 0;
}

public sealed record StudyRubricItem(string Skill, string Answer, string Feedback, string? Reference = null,
    string? Kind = null, string[]? AcceptedAnswers = null, string? Mode = null);
