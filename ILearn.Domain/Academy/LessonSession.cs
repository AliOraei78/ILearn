using System.Text.Json.Serialization;

namespace ILearn.Domain.Academy;

public sealed class LessonSession
{
    public int? ResumeIndex { get; init; }
    public StudySessionType SessionType { get; init; } = StudySessionType.Lesson;
    public int EstimatedMinutes { get; init; } = 15;
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public bool IsDeprecated { get; init; }
    public string Title { get; init; } = "";
    public string Goal { get; init; } = "";
    public string Text { get; init; } = "";
    public string CommonMistake { get; init; } = "";
    public LessonPractice? Practice { get; set; }
    public string[] ActivityIds { get; init; } = [];
}
