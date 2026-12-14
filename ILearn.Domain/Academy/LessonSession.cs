namespace ILearn.Domain.Academy;

public sealed class LessonSession
{
    public int? ResumeIndex { get; init; }
    public StudySessionType SessionType { get; init; } = StudySessionType.Lesson;
    public int EstimatedMinutes { get; init; } = 15;
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool IsDeprecated { get; init; }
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

        if (subject == Lesson.DevFoundationsSubject)
        {
            if (prompt.Contains("Git", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("فرمان", StringComparison.Ordinal) ||
                prompt.Contains("دستور", StringComparison.Ordinal) ||
                prompt.Contains("dotnet", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("ترمینال", StringComparison.Ordinal))
                return "دستور ترمینال، Git یا dotnet CLI و توضیح کوتاه خروجی را اینجا بنویس";
            return "پاسخ فنی کوتاه و دقیق خود را اینجا بنویس";
        }

        if (subject == Lesson.PostgresSqlCoreSubject &&
            (prompt.Contains("SQL", StringComparison.OrdinalIgnoreCase) ||
             prompt.Contains("کوئری", StringComparison.Ordinal) ||
             prompt.Contains("جدول", StringComparison.Ordinal) ||
             prompt.Contains("ایندکس", StringComparison.Ordinal)))
            return "کوئری PostgreSQL یا تحلیل اجرا (EXPLAIN) را اینجا بنویس";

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
