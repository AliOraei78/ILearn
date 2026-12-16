namespace ILearn.Domain.Academy;

public sealed record LessonPractice(string Prompt, string Criteria, bool ShowWithActivity = true)
{
    public Activity AsExercise(int resumeIndex, string? subject = null) => new()
    {
        Id = FormattableString.Invariant($"section-practice/{resumeIndex}"),
        Kind = "explain",
        Title = "تمرین کوتاه",
        Prompt = Prompt,
        Placeholder = DefaultPlaceholder(Prompt, subject),
        Solution = Criteria
    };

    static string DefaultPlaceholder(string prompt, string? subject) => "پاسخ کوتاه…";
}
