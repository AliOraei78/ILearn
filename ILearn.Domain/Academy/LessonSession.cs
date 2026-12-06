namespace ILearn.Domain.Academy;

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
    public Activity AsExercise(int resumeIndex, string? subject = null) => new()
    {
        Id = FormattableString.Invariant($"section-practice/{resumeIndex}"),
        Kind = "explain",
        Title = "تمرین کوتاه",
        Prompt = Prompt,
        Placeholder = DefaultPlaceholder(Prompt, subject),
        Solution = Criteria
    };

    static string DefaultPlaceholder(string prompt, string? subject)
    {
        if (string.IsNullOrWhiteSpace(prompt))
            return "پاسخ کوتاه و مشخص خود را اینجا بنویس";

        if (subject == Lesson.RestApiCoreSubject &&
            (prompt.Contains("درخواست HTTP", StringComparison.Ordinal) ||
             prompt.Contains("پاسخ HTTP", StringComparison.Ordinal) ||
             prompt.Contains("سربرگ", StringComparison.Ordinal) ||
             prompt.Contains("کد وضعیت", StringComparison.Ordinal) ||
             prompt.Contains("Endpoint", StringComparison.OrdinalIgnoreCase) ||
             prompt.Contains("Middleware", StringComparison.OrdinalIgnoreCase)))
            return "درخواست/پاسخ HTTP یا کد ASP.NET Core و دلیل انتخاب خود را اینجا بنویس";

        if (subject == Lesson.CSharpCoreSubject)
        {
            if (prompt.Contains("کد آزمون", StringComparison.Ordinal))
                return "کد آزمون و نتیجهٔ مورد انتظار را اینجا بنویس";
            if (prompt.Contains("کد C#", StringComparison.Ordinal) ||
                prompt.Contains("فرمان‌های", StringComparison.Ordinal) ||
                prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("متد", StringComparison.Ordinal) ||
                prompt.Contains("دستور", StringComparison.Ordinal))
                return "کد، فرمان یا پاسخ خواسته‌شده را اینجا بنویس";
            return "پاسخ خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (prompt.Contains("کد C#", StringComparison.Ordinal) ||
            prompt.Contains("فرمان‌های", StringComparison.Ordinal) ||
            prompt.Contains("کد", StringComparison.Ordinal) ||
            prompt.Contains("متد", StringComparison.Ordinal) ||
            prompt.Contains("دستور", StringComparison.Ordinal))
            return "کد، فرمان یا پاسخ خواسته‌شده را اینجا بنویس";

        return "پاسخ خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
    }
}
