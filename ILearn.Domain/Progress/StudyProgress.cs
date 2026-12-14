namespace ILearn.Domain.Progress;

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
