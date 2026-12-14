using System.Globalization;

namespace ILearn.Features.Study;

internal static class StudyLinks
{
    public static string Chapter(string id, int? session = null) =>
        $"/study?section=lesson&unit={Uri.EscapeDataString(id)}" +
        (session is { } index ? $"&session={index}" : "");

    public static string ChapterTab(string id, string tab) =>
        $"/study?section=lesson&unit={Uri.EscapeDataString(id)}&tab={Uri.EscapeDataString(tab)}";

    public static string StageLabel(StudyStage stage, StudyTopic? topic = null)
    {
        if (topic?.Source.JobReady?.Interview is not null)
        {
            if (stage == StudyStage.Assessment) return "شبیه‌ساز مصاحبه";
            if (stage == StudyStage.Review) return "مرور مصاحبه‌ای";
        }
        return stage switch
        {
            StudyStage.ChapterBriefing => "معارفه و نقشهٔ فصل",
            StudyStage.Lesson => "آموزش",
            StudyStage.PracticalLab => "آزمایشگاه عملی",
            StudyStage.Practice => "تمرین",
            StudyStage.Assessment => "آزمون مستقل",
            StudyStage.Recovery => "تمرین اصلاحی",
            _ => "مرور"
        };
    }

    public static string FormatReviewAnswer(StudyQuestion question, string given)
    {
        if (string.IsNullOrWhiteSpace(given)) return "—";
        return question.EffectiveKind switch
        {
            "choice" when question.Options is { } options &&
                          int.TryParse(given.Trim(), CultureInfo.InvariantCulture, out var idx) &&
                          idx >= 0 && idx < options.Length
                => options[idx],
            "multi-choice" when question.Options is { } options => string.Join(" ، ",
                given.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)
                    .Select(p => int.TryParse(p, CultureInfo.InvariantCulture, out var idx) &&
                                 idx >= 0 && idx < options.Length ? options[idx] : p)),
            "order" when question.Options is { } options => string.Join(" ؛ سپس: ",
                given.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)
                    .Select((p, pos) =>
                        $"{pos + 1}) {(int.TryParse(p, CultureInfo.InvariantCulture, out var idx) && idx >= 0 && idx < options.Length ? options[idx] : p)}")),
            "bug-line" => $"خط {given.Trim()}",
            _ => given
        };
    }

    public static string FormatRubricGivenAnswer(StudyRubricItem item, string? given)
    {
        if (string.IsNullOrWhiteSpace(given)) return "—";
        return item.Kind switch
        {
            "bug-line" => $"خط {given.Trim()}",
            "choice" or "multi-choice" or "order" when item.Reference is not null && given == item.Answer => item.Reference,
            _ => given
        };
    }
}
