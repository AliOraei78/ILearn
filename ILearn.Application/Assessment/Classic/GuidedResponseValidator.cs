using System.Globalization;
using ILearn.Application.Curriculum;

namespace ILearn.Application.Assessment.Classic;

/// <summary>Validates and persists guided activity responses during interactive lesson sessions.</summary>
public static class GuidedResponseValidator
{
    public static void Record(StudyTopic topic, StudyTopicProgress state, string id, StudyGuidedResponse response)
    {
        if (!state.Open || state.ActiveSince is null || state.Stage != StudyStage.Lesson)
            throw new InvalidOperationException("این تمرین را از بخش فعال درس باز کن.");

        var chapter = topic.Source;
        var position = Math.Clamp(state.LessonPosition, 0, chapter.Sessions.Length - 1);
        var part = chapter.Sessions[position];
        var activity = part.ActivityIds.Contains(id)
            ? chapter.Activities.Single(item => item.Id == id)
            : part.Practice?.AsExercise(chapter.GetSessionResumeIndex(position), chapter.Subject);
        if (activity is null || activity.Id != id)
            throw new InvalidOperationException("این تمرین را از بخش فعال درس باز کن.");

        if (!response.Checked && string.IsNullOrWhiteSpace(response.Draft) && response.Choices.Length == 0)
        {
            state.GuidedResponses.Remove(id);
            return;
        }

        ValidateResponse(activity, response);
        state.GuidedResponses[id] = response with { ContentVersion = activity.ContentVersion };
    }

    static void ValidateResponse(Activity activity, StudyGuidedResponse response)
    {
        switch (activity.Kind)
        {
            case "choice":
                if (response.Choices.Length == 0 || !activity.Multiple && response.Choices.Length != 1 ||
                    response.Choices.Distinct().Count() != response.Choices.Length ||
                    response.Choices.Any(v => !IsIndexInRange(v, activity.Options.Length)))
                    throw new ArgumentException("یک انتخاب معتبر ثبت کن.");
                break;

            case "bug-line":
                var lineCount = activity.Code.Replace("\r\n", "\n").Split('\n').Length;
                if (response.Choices.Length != 1 ||
                    !int.TryParse(ActivityEvaluation.NormalizeDigits(response.Choices[0]).Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out var line) ||
                    line < 1 || line > lineCount)
                    throw new ArgumentException("شمارهٔ خط معیوب را از کد انتخاب کن.");
                break;

            case "order":
                if (response.Choices.Length != activity.Options.Length ||
                    response.Choices.Distinct().Count() != activity.Options.Length ||
                    response.Choices.Any(v => !IsIndexInRange(v, activity.Options.Length)))
                    throw new ArgumentException("ترتیب همهٔ قطعه‌ها را مشخص کن.");
                break;

            case "match":
                var seenRows = new HashSet<int>();
                if (response.Choices.Length != activity.Rows.Length || response.Choices.Any(value =>
                    value.Split(':') is not [var rowText, var optText] ||
                    !int.TryParse(rowText, NumberStyles.None, CultureInfo.InvariantCulture, out var row) ||
                    !int.TryParse(optText, NumberStyles.None, CultureInfo.InvariantCulture, out var opt) ||
                    row >= activity.Rows.Length || opt >= activity.Options.Length || !seenRows.Add(row)))
                    throw new ArgumentException("برای همهٔ ردیف‌ها یک گزینه انتخاب کن.");
                break;

            default:
                if (string.IsNullOrWhiteSpace(response.Draft) || response.Draft.Length > 16000)
                    throw new ArgumentException("پاسخ تمرین را در حداکثر ۱۶ هزار نویسه بنویس.");
                break;
        }
    }

    static bool IsIndexInRange(string value, int count) =>
        int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out var index) && index < count;
}
