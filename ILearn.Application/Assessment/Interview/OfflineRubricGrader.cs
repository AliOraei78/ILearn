namespace ILearn.Application.Assessment;

/// <summary>Grades structured interview rubrics offline and maps matched/flag items to rubric indices.</summary>
internal static class OfflineRubricGrader
{
    public static (int Score, string[] MetCriteria, string[] MissedCriteria, string[] TriggeredRedFlags, string Summary, string NextHint) Grade(
        InterviewChallenge challenge,
        bool[] metMask,
        bool[] redFlagMask,
        bool isPrimaryScenario,
        bool repeatFoundationPractice,
        int passScore)
    {
        if (metMask.Length != challenge.Rubric.Length)
            throw new ArgumentException("طول آرایهٔ معیارهای Rubric نامعتبر است.");

        var met = new List<string>();
        var missed = new List<string>();
        var score = 0;
        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            if (metMask[i])
            {
                met.Add(challenge.Rubric[i].Criterion);
                score += challenge.Rubric[i].Weight;
            }
            else
            {
                missed.Add(challenge.Rubric[i].Criterion);
            }
        }

        var flags = new List<string>();
        for (var i = 0; i < Math.Min(redFlagMask.Length, challenge.Rubric.Length); i++)
        {
            var hint = challenge.Rubric[i].RedFlagHint;
            if (redFlagMask[i] && !string.IsNullOrWhiteSpace(hint))
            {
                flags.Add(hint);
                score -= 15;
            }
        }

        if (flags.Count > 0)
            score = Math.Min(score, Math.Max(0, passScore - 6));

        score = Math.Clamp(score, 0, 100);
        var passed = InterviewEvaluationResult.IsPassed(score, [.. flags], passScore);
        var failSuffix = repeatFoundationPractice
            ? "تمرین مقدمات را دوباره انجام بده و امروز دوباره پاسخ بده."
            : isPrimaryScenario
                ? "برنامهٔ مرور یا رفع ضعف خودکار ثبت شد."
                : "می‌توانی بدون تغییر وضعیت تسلط فصل، دوباره این سناریوی تکمیلی را تمرین کنی.";
        var summary = passed
            ? $"خودارزیابی Rubric: پوشش قوی ({PersianDates.ToPersianDigits(met.Count)} از {PersianDates.ToPersianDigits(challenge.Rubric.Length)} معیار، امتیاز {PersianDates.ToPersianDigits(score)} از ۱۰۰)."
            : $"خودارزیابی Rubric: امتیاز {PersianDates.ToPersianDigits(score)} از ۱۰۰ ({PersianDates.ToPersianDigits(missed.Count)} معیار نیازمند تقویت{(flags.Count > 0 ? $"، {PersianDates.ToPersianDigits(flags.Count)} دام مصاحبه" : "")}). {failSuffix}";
        var nextHint = missed.Count > 0
            ? $"مورد کلیدی برای مرور بعدی: {missed[0]}"
            : flags.Count > 0
                ? $"دام مصاحبه برای اصلاح: {flags[0]}"
                : "عالی! اگر آزمایش عملی جدید یا تغییر کوچکی در مخزن تمرین (ShopCore) باقی مانده است، یادداشت کوتاهش را ثبت کن.";

        return (score, [.. met], [.. missed], [.. flags], summary, nextHint);
    }

    public static (int[] CheckedIndices, int[] FlagIndices) MapRubricIndices(
        InterviewChallenge challenge,
        string[] metCriteria,
        string[] detectedRedFlags)
    {
        var metSet = new HashSet<string>(metCriteria, StringComparer.Ordinal);
        var flagSet = new HashSet<string>(detectedRedFlags, StringComparer.Ordinal);
        var checkedIndices = new List<int>();
        var flagIndices = new List<int>();
        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            if (metSet.Contains(challenge.Rubric[i].Criterion))
                checkedIndices.Add(i);
            if (!string.IsNullOrWhiteSpace(challenge.Rubric[i].RedFlagHint) &&
                flagSet.Contains(challenge.Rubric[i].RedFlagHint!))
                flagIndices.Add(i);
        }
        return ([.. checkedIndices], [.. flagIndices]);
    }
}
