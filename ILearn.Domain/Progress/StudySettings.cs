namespace ILearn.Domain.Progress;

public sealed class StudySettings
{
    public string[] Paths { get; set; } = [];
    public int DailyMinutes { get; set; } = 30;
    public Dictionary<DayOfWeek, int> WeekdayMinutes { get; set; } = [];
    public int? GrowthLimit { get; set; }
    public bool Suggestions { get; set; } = true;
    public int EmergencyMinutes { get; set; } = 10;
    public int PassThresholdPercent { get; set; } = InterviewEvaluationResult.DefaultPassScore;
    public double ReviewMultiplier { get; set; } = 2.0;
    public int ReviewMaxIntervalDays { get; set; } = 90;
    public string Goal { get; set; } = "";
    public string LongTermGoal { get; set; } = "";
}
