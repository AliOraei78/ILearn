namespace ILearn.Domain.Learning;

public sealed class CodeExercise
{
    public string Subject { get; set; } = "";
    public string Technology { get; set; } = "";
    public string LessonId { get; set; } = "";
    public string LessonTitle { get; set; } = "";
    public string Template { get; set; } = "";
    public string? Preparation { get; set; }
    public Activity Activity { get; set; } = new();
    public string Key => $"code-room/{Subject}/{LessonId}/{Activity.Id}";
    public int Xp => 10;
}

public sealed record CodeTemplate(string Id, string Title, string Description, bool CodeAnswer = true);
