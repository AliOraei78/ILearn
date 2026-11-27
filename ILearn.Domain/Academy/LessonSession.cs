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

        if (subject is Lesson.SqlSubject or Lesson.PostgreSqlSubject or Lesson.SqlServerSubject)
        {
            if (prompt.Contains("کوئری", StringComparison.Ordinal) ||
                prompt.Contains("دستورهای SQL", StringComparison.Ordinal) ||
                prompt.Contains("دستور SQL", StringComparison.Ordinal) ||
                prompt.Contains("SQL", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("T-SQL", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("SELECT", StringComparison.Ordinal) ||
                prompt.Contains("EXEC", StringComparison.Ordinal) ||
                prompt.Contains("TRY", StringComparison.Ordinal) ||
                prompt.Contains("STATISTICS", StringComparison.Ordinal) ||
                prompt.Contains("EXPLAIN", StringComparison.Ordinal) ||
                prompt.Contains("ROLLBACK", StringComparison.Ordinal) ||
                prompt.Contains("COMMIT", StringComparison.Ordinal))
                return "کوئری یا دستورهای SQL و نتیجهٔ مورد انتظار را اینجا بنویس";
            return "پاسخ تحلیلی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.RestApiSubject)
        {
            if (prompt.Contains("درخواست", StringComparison.Ordinal) ||
                prompt.Contains("پاسخ HTTP", StringComparison.Ordinal) ||
                prompt.Contains("سربرگ", StringComparison.Ordinal) ||
                prompt.Contains("کد وضعیت", StringComparison.Ordinal) ||
                prompt.Contains("HTTP", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("curl", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("مسیر", StringComparison.Ordinal) ||
                prompt.Contains("endpoint", StringComparison.OrdinalIgnoreCase))
                return "درخواست/پاسخ HTTP یا تحلیل خواسته‌شده را اینجا بنویس";
            return "پاسخ فنی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.EfCoreSubject)
        {
            if (prompt.Contains("SQL", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("پلن", StringComparison.Ordinal) ||
                prompt.Contains("EXPLAIN", StringComparison.Ordinal) ||
                prompt.Contains("STATISTICS", StringComparison.Ordinal))
                return "کد EF Core، SQL تولیدی یا تحلیل خواسته‌شده را اینجا بنویس";
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("متد", StringComparison.Ordinal) ||
                prompt.Contains("کوئری", StringComparison.Ordinal) ||
                prompt.Contains("دستور", StringComparison.Ordinal) ||
                prompt.Contains("LINQ", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("DbContext", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Migration", StringComparison.OrdinalIgnoreCase))
                return "کد EF Core یا فرمان خواسته‌شده و نتیجهٔ آن را اینجا بنویس";
            return "پاسخ تحلیلی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.DapperSubject)
        {
            if (prompt.Contains("SQL", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("SELECT", StringComparison.Ordinal) ||
                prompt.Contains("unnest", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("TVP", StringComparison.Ordinal))
                return "کد Dapper، کوئری SQL یا تحلیل خواسته‌شده را اینجا بنویس";
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("متد", StringComparison.Ordinal) ||
                prompt.Contains("کوئری", StringComparison.Ordinal) ||
                prompt.Contains("دستور", StringComparison.Ordinal) ||
                prompt.Contains("CommandDefinition", StringComparison.Ordinal) ||
                prompt.Contains("TypeHandler", StringComparison.Ordinal))
                return "کد C# و Dapper یا توضیح دقیق رفتار آن را اینجا بنویس";
            return "پاسخ تحلیلی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.AuthSecuritySubject)
        {
            if (prompt.Contains("پاسخ HTTP", StringComparison.Ordinal) ||
                prompt.Contains("کد وضعیت", StringComparison.Ordinal) ||
                prompt.Contains("هدر", StringComparison.Ordinal) ||
                prompt.Contains("سربرگ", StringComparison.Ordinal) ||
                prompt.Contains("۴۰۱", StringComparison.Ordinal) ||
                prompt.Contains("۴۰۳", StringComparison.Ordinal) ||
                prompt.Contains("ProblemDetails", StringComparison.OrdinalIgnoreCase))
                return "کد وضعیت HTTP، هدرها یا تحلیل امنیتی خواسته‌شده را اینجا بنویس";
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("تنظیم", StringComparison.Ordinal) ||
                prompt.Contains("پیکربندی", StringComparison.Ordinal) ||
                prompt.Contains("سیاست", StringComparison.Ordinal) ||
                prompt.Contains("Policy", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("JWT", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Cookie", StringComparison.OrdinalIgnoreCase))
                return "کد امنیتی ASP.NET Core یا تحلیل خواسته‌شده را اینجا بنویس";
            return "پاسخ تحلیلی امنیتی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.DockerSubject)
        {
            if (prompt.Contains("Dockerfile", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("compose", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("YAML", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("دستور docker", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("کانتینر", StringComparison.Ordinal) ||
                prompt.Contains("healthcheck", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("ENTRYPOINT", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("volume", StringComparison.OrdinalIgnoreCase))
                return "قطعه Dockerfile، فایل compose.yaml یا فرمان Docker خواسته‌شده را اینجا بنویس";
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("تنظیم", StringComparison.Ordinal) ||
                prompt.Contains("پیکربندی", StringComparison.Ordinal) ||
                prompt.Contains("پروکسی", StringComparison.Ordinal) ||
                prompt.Contains("Nginx", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("UseForwardedHeaders", StringComparison.OrdinalIgnoreCase))
                return "پیکربندی کانتینری یا کد ASP.NET Core خواسته‌شده را اینجا بنویس";
            return "تحلیل فنی Docker و Docker Compose خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }
        if (subject == Lesson.DiTestingTddSubject)
        {
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("بنویس", StringComparison.Ordinal) ||
                prompt.Contains("تکمیل", StringComparison.Ordinal) ||
                prompt.Contains("اصلاح", StringComparison.Ordinal) ||
                prompt.Contains("تست", StringComparison.Ordinal) ||
                prompt.Contains("xUnit", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Moq", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Testcontainers", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("TimeProvider", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("ServiceScopeFactory", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("WebApplicationFactory", StringComparison.OrdinalIgnoreCase))
                return "کد C#، پیکربندی DI یا تست xUnit خواسته‌شده را اینجا بنویس";
            return "تحلیل فنی DI، تست‌نویسی یا TDD خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.ArchitecturePatternsSubject)
        {
            if (prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("بنویس", StringComparison.Ordinal) ||
                prompt.Contains("تکمیل", StringComparison.Ordinal) ||
                prompt.Contains("اصلاح", StringComparison.Ordinal) ||
                prompt.Contains("Scrutor", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Decorate", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Result", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Channel", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("XDocument", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("Architecture", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("GetReferencedAssemblies", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("AddKeyedSingleton", StringComparison.OrdinalIgnoreCase))
                return "کد C#، قرارداد معماری یا آزمون xUnit خواسته‌شده را اینجا بنویس";
            return "تحلیل معماری یا تصمیم طراحی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject == Lesson.GitSubject)
        {
            if (prompt.Contains("دستور", StringComparison.Ordinal) ||
                prompt.Contains("کد", StringComparison.Ordinal) ||
                prompt.Contains("بنویس", StringComparison.Ordinal) ||
                prompt.Contains("تکمیل", StringComparison.Ordinal) ||
                prompt.Contains("اصلاح", StringComparison.Ordinal) ||
                prompt.Contains("git", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("rebase", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("merge", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("bisect", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("reflog", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("gitignore", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("gitattributes", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("worktree", StringComparison.OrdinalIgnoreCase) ||
                prompt.Contains("cherry-pick", StringComparison.OrdinalIgnoreCase))
                return "دستورهای Git، پیکربندی مخزن یا پاسخ فنی خواسته‌شده را اینجا بنویس";
            return "تحلیل فنی Git و جریان کار تیمی خود را با پوشش همهٔ موارد خواسته‌شده اینجا بنویس";
        }

        if (subject is Lesson.CSharpSubject or Lesson.CSharpCoreSubject)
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

        if (prompt.Contains("درخواست HTTP", StringComparison.Ordinal) ||
            prompt.Contains("پاسخ HTTP", StringComparison.Ordinal) ||
            prompt.Contains("سربرگ", StringComparison.Ordinal) ||
            prompt.Contains("کد وضعیت", StringComparison.Ordinal))
            return "درخواست/پاسخ HTTP یا تحلیل خواسته‌شده را اینجا بنویس";
        if (prompt.Contains("کوئری SQL", StringComparison.Ordinal) ||
            prompt.Contains("دستورهای SQL", StringComparison.Ordinal) ||
            prompt.Contains("دستور SQL", StringComparison.Ordinal) ||
            prompt.Contains("SELECT ", StringComparison.Ordinal))
            return "کوئری یا دستورهای SQL و نتیجهٔ مورد انتظار را اینجا بنویس";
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
}
