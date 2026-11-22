namespace ILearn.Components.Pages;

public partial class Study
{
    async Task SaveSettings(StudySettings settings)
    {
        if (!await Update((data, now) =>
        {
            Planner.Configure(data, settings);
            Remember(data, now);
        })) return;
        SetView("today");
        notice = "برنامه به‌روز شد.";
    }

    async Task SaveOverride(int? minutes)
    {
        if (!await Update((data, now) =>
        {
            StudyPlanner.Override(data, today, minutes);
            Remember(data, now);
        })) return;
        todayDraft = StudyPlanner.Budget(Data!, today);
        lighten = false;
        notice = "برنامهٔ امروز به‌روز شد.";
    }

    async Task Feel(StudyFeeling feeling) => await Update((data, now) =>
    {
        Remember(data, now);
        StudyPlanner.Day(data, today).Feeling = feeling;
    });

    async Task TooHeavy()
    {
        await Feel(StudyFeeling.Hard);
        lighten = error is null;
    }

    async Task AcceptSuggestion(StudyTimeSuggestion suggestion)
    {
        if (suggestion.TodayOnly) await SaveOverride(suggestion.Minutes);
        else await Decide(StudyTimeDecision.Accept, suggestion.Minutes);
    }

    async Task KeepBudget()
    {
        if (lighten) lighten = false;
        else await Decide(StudyTimeDecision.Keep);
    }

    async Task Decide(StudyTimeDecision decision, int? agreedMinutes = null)
    {
        if (!await Update((data, now) =>
        {
            Time.Decide(data, today, decision, agreedMinutes);
            Remember(data, now);
        })) return;
        notice = "انتخابت ذخیره شد.";
    }
}
