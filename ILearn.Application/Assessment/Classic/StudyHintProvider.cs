using ILearn.Application.Curriculum;

namespace ILearn.Application.Assessment.Classic;

/// <summary>Generates progressive pedagogical hints for guided-practice and recovery stages.</summary>
public static class StudyHintProvider
{
    public static bool AllowsHelp(StudyStage stage) => stage is StudyStage.Practice or StudyStage.Recovery;

    public static string[] Hints(StudyTopic topic, StudyTopicProgress state)
    {
        if (!AllowsHelp(state.Stage)) return [];
        return HintsFor(StudyQuestionSelector.ForStage(topic, state));
    }

    public static string[] HintsFor(StudyQuestion[] questions)
    {
        if (questions.Length == 0) return [];
        var skills = string.Join(" و ", questions.Select(question => question.Skill));
        var kinds = questions.Select(q => q.EffectiveKind).ToHashSet(StringComparer.Ordinal);
        var step2 = kinds.Contains("bug-line")
            ? "کد را خط‌به‌خط با یک ورودی نمونه دنبال کن تا ببینی دقیقاً در کدام خط رفتار کد با شرط مسئله نمی‌خواند."
            : kinds.Contains("order")
                ? "وابستگی‌ها را بررسی کن: کدام قطعه باید اول آماده شود تا قطعه‌های بعدی بتوانند از نتیجهٔ آن استفاده کنند؟"
                : "ورودی و شرط هر سؤال را جدا بنویس. اگر کد دارد، مشخص کن هر خط یا بخش با ورودی چه می‌کند.";
        var step3 = kinds.Contains("multi-choice")
            ? "در سؤال چندانتخابی، هر گزینه را جداگانه مثل یک گزارهٔ درست/غلط بررسی کن؛ ممکن است بیش از یک گزینه درست باشد."
            : kinds.Any(k => k is "code-blank" or "code-fix" or "text")
                ? "قالب خواسته‌شده، نام‌های دقیق مسئله و رفتار مرزی را دوباره بخوان تا عبارت کوتاه یا اصلاحی کامل باشد."
                : "نتیجه‌ای را که انتظار داری یادداشت کن. گزینه‌هایی را کنار بگذار که با یکی از شرط‌های سؤال ناسازگارند.";
        return
        [
            $"این تمرین دربارهٔ {skills} است. برای هر سؤال مشخص کن دقیقاً چه چیزی باید به دست بیاوری.",
            step2,
            step3,
            "یکی از مثال‌های حل‌شدهٔ همین فصل را باز کن. ببین کدام گامِ مثال در این سؤال هم کاربرد دارد.",
            string.Join(" ", questions.Select(question =>
                $"{question.Skill} — پاسخ: {AssessmentGrader.ReferenceAnswer(question)}. {question.Feedback}"))
        ];
    }
}
