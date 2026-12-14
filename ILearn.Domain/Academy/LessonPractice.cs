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

    static string DefaultPlaceholder(string prompt, string? subject)
    {
        if (string.IsNullOrWhiteSpace(prompt))
            return "پاسخ کوتاه و مشخص خود را اینجا بنویس";

        if (subject == CourseSubjects.RestApiCore && ContainsAny(prompt, ["درخواست HTTP", "پاسخ HTTP", "سربرگ", "کد وضعیت", "Endpoint", "Middleware"], StringComparison.OrdinalIgnoreCase))
            return "درخواست/پاسخ HTTP یا کد ASP.NET Core و دلیل انتخاب خود را اینجا بنویس";

        if (subject == CourseSubjects.DevFoundations)
        {
            return ContainsAny(prompt, ["Git", "فرمان", "دستور", "dotnet", "ترمینال"], StringComparison.OrdinalIgnoreCase)
                ? "دستور ترمینال، Git یا dotnet CLI و توضیح کوتاه خروجی را اینجا بنویس"
                : "پاسخ فنی کوتاه و دقیق خود را اینجا بنویس";
        }

        if (subject == CourseSubjects.PostgresSqlCore && ContainsAny(prompt, ["SQL", "کوئری", "جدول", "ایندکس"], StringComparison.OrdinalIgnoreCase))
            return "کوئری PostgreSQL یا تحلیل اجرا (EXPLAIN) را اینجا بنویس";

        if (subject == CourseSubjects.CSharpCore && prompt.Contains("کد آزمون", StringComparison.Ordinal))
            return "کد آزمون و نتیجهٔ مورد انتظار را اینجا بنویس";

        if (ContainsAny(prompt, ["کد C#", "فرمان‌های", "کد", "متد", "دستور"], StringComparison.Ordinal))
            return "کد، فرمان یا پاسخ خواسته‌شده را اینجا بنویس";

        return "پاسخ خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
    }

    static bool ContainsAny(string text, ReadOnlySpan<string> needles, StringComparison comparison)
    {
        foreach (var needle in needles)
        {
            if (text.Contains(needle, comparison))
                return true;
        }
        return false;
    }
}
