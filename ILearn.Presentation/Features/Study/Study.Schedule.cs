namespace ILearn.Features.Study;

public partial class Study
{
    async Task SaveSettings(StudySettings settings)
    {
        if (!await Update((data, now) =>
        {
            StudyScheduleSettings.Configure(data, settings, Planner.Catalog, Planner.PathLimit);
            if (StudyScheduleSettings.IsEmergencyActive(data, today))
                StudyScheduleSettings.SetEmergencyMinutes(data, today, settings.EmergencyMinutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyScheduleSettings.Budget(Data!, today);
        emergencyMinutesDraft = StudyScheduleSettings.EffectiveEmergencyMinutes(Data!.Settings);
        if (PendingPlacementCourse is { } placementCourse)
        {
            placementCourseId = placementCourse.Id;
            await SetView("placement");
            notice = "برای شروع مسیر، تعیین سطح را انجام بده یا گزینهٔ «تازه‌کارم» را انتخاب کن.";
            return;
        }
        await SetView("today");
        notice = "برنامه به‌روز شد.";
    }

    async Task SaveOverride(int? minutes)
    {
        if (!await Update((data, now) =>
        {
            StudyScheduleSettings.Override(data, today, minutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyScheduleSettings.Budget(Data!, today);
        lighten = false;
        notice = "برنامهٔ درسی امروز متناسب با زمان جدید به‌روز شد.";
    }

    async Task ToggleEmergency()
    {
        if (Data is null) return;
        var wasActive = StudyScheduleSettings.IsEmergencyActive(Data, today);
        if (!await Update((data, now) =>
        {
            if (StudyScheduleSettings.IsEmergencyActive(data, today))
                StudyScheduleSettings.DeactivateEmergency(data, today);
            else
                StudyScheduleSettings.ActivateEmergency(data, today);
            Planner.SyncDayPlan(data, today);
        })) return;
        todayDraft = StudyScheduleSettings.Budget(Data!, today);
        emergencyMinutesDraft = StudyScheduleSettings.EffectiveEmergencyMinutes(Data!.Settings);
        lighten = false;
        notice = wasActive
            ? "برنامهٔ عادی دوباره فعال شد و درس‌های امروز متناسب با زمان معمول به‌روز شد."
            : $"تایم اضطراری ({PersianDates.ToPersianDigits(todayDraft)} دقیقه) فعال شد و درس اضطراری امروز مشخص شد.";
    }

    async Task SaveEmergencyMinutes(int minutes)
    {
        if (!await Update((data, now) =>
        {
            StudyScheduleSettings.SetEmergencyMinutes(data, today, minutes);
            Planner.SyncDayPlan(data, today);
        })) return;
        emergencyMinutesDraft = StudyScheduleSettings.EffectiveEmergencyMinutes(Data!.Settings);
        todayDraft = StudyScheduleSettings.Budget(Data!, today);
        notice = $"تایم اضطراری روی {PersianDates.ToPersianDigits(emergencyMinutesDraft)} دقیقه تنظیم شد و برنامهٔ امروز به‌روز شد.";
    }

    async Task Feel(StudyFeeling feeling) => await Update((data, now) =>
    {
        Remember(data, now);
        StudyScheduleSettings.Day(data, today).Feeling = feeling;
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
        todayDraft = StudyScheduleSettings.Budget(Data!, today);
        notice = "انتخابت ذخیره شد.";
    }
}
