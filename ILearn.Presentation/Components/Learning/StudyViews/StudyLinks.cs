namespace ILearn.Components.Learning.StudyViews;

internal static class StudyLinks
{
    public static string Chapter(string id, int? session = null)
        => $"/study?section=lesson&unit={Uri.EscapeDataString(id)}" + (session is { } index ? $"&session={index}" : "");

    public static string StageLabel(StudyStage stage) => stage switch
    {
        StudyStage.Lesson => "آموزش",
        StudyStage.Practice => "تمرین",
        StudyStage.Assessment => "آزمون مستقل",
        StudyStage.Recovery => "تمرین اصلاحی",
        StudyStage.Review => "مرور",
        _ => "تعیین سطح"
    };
}
