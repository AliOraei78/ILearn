namespace ILearn.Features.Study;

public partial class Study
{
    async Task SaveSettings(StudySettings settings)
    {
        if (!await Update((data, now) =>
        {
            Planner.Configure(data, settings);
            if (StudyPlanner.IsEmergencyActive(data, today))
                StudyPlanner.SetEmergencyMinutes(data, today, settings.EmergencyMinutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyPlanner.Budget(Data!, today);
        emergencyMinutesDraft = StudyPlanner.EffectiveEmergencyMinutes(Data!.Settings);
        if (PendingPlacementCourse is { } placementCourse)
        {
            placementCourseId = placementCourse.Id;
            SetView("placement");
            notice = "پیش از شروع اولین جلسه، آزمون تعیین سطح این مسیر را انجام بده تا در صورت نیاز جلسهٔ مقدمات و بیگ‌پیکچر فعال شود.";
            return;
        }
        SetView("today");
        notice = "برنامه به‌روز شد.";
    }

    async Task SaveOverride(int? minutes)
    {
        if (!await Update((data, now) =>
        {
            StudyPlanner.Override(data, today, minutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyPlanner.Budget(Data!, today);
        lighten = false;
        notice = "برنامهٔ درسی امروز متناسب با زمان جدید به‌روز شد.";
    }

    async Task ToggleEmergency()
    {
        if (Data is null) return;
        var wasActive = StudyPlanner.IsEmergencyActive(Data, today);
        if (!await Update((data, now) =>
        {
            if (StudyPlanner.IsEmergencyActive(data, today))
                StudyPlanner.DeactivateEmergency(data, today);
            else
                StudyPlanner.ActivateEmergency(data, today);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyPlanner.Budget(Data!, today);
        emergencyMinutesDraft = StudyPlanner.EffectiveEmergencyMinutes(Data!.Settings);
        lighten = false;
        notice = wasActive
            ? "برنامهٔ عادی دوباره فعال شد و درس‌های امروز متناسب با زمان معمول به‌روز شد."
            : $"تایم اضطراری ({todayDraft} دقیقه) فعال شد و درس اضطراری امروز مشخص شد.";
    }

    async Task SaveEmergencyMinutes(int minutes)
    {
        if (!await Update((data, now) =>
        {
            StudyPlanner.SetEmergencyMinutes(data, today, minutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        emergencyMinutesDraft = StudyPlanner.EffectiveEmergencyMinutes(Data!.Settings);
        todayDraft = StudyPlanner.Budget(Data!, today);
        notice = $"تایم اضطراری روی {emergencyMinutesDraft} دقیقه تنظیم شد و برنامهٔ امروز به‌روز شد.";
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
        todayDraft = StudyPlanner.Budget(Data!, today);
        notice = "انتخابت ذخیره شد.";
    }
}
