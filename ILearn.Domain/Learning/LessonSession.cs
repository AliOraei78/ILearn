namespace ILearn.Domain.Learning;

public sealed class LessonSession
{
    public int? ResumeIndex { get; init; }
    public string Title { get; init; } = "";
    public string Goal { get; init; } = "";
    public string Text { get; init; } = "";
    public string CommonMistake { get; init; } = "";
    public LessonPractice? Practice { get; set; }
    public string[] ActivityIds { get; init; } = [];
}

public sealed record LessonPractice(string Prompt, string Criteria, bool ShowWithActivity = true)
{
    public Activity AsExercise(int resumeIndex) => new()
    {
        Id = FormattableString.Invariant($"section-practice/{resumeIndex}"),
        Kind = "explain",
        Title = "تمرین کوتاه",
        Prompt = Prompt,
        Solution = Criteria
    };
}
