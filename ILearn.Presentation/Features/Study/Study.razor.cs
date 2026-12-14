using System.Globalization;
using System.Text.Json;
using ILearn.Features.Study.Interview;
using ILearn.Features.Study.Session;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Routing;
using Microsoft.JSInterop;

namespace ILearn.Features.Study;

public partial class Study : IAsyncDisposable
{
    [Inject] PlayerStore Store { get; set; } = null!;
    [Inject] IAcademyCatalog Content { get; set; } = null!;
    [Inject] NavigationManager Navigation { get; set; } = null!;
    [Inject] IJSRuntime Js { get; set; } = null!;
    [Inject] ITutorModel Tutor { get; set; } = null!;
    [Inject] ILogger<Study> Logger { get; set; } = null!;
    [Inject] ExperienceCalculator ExperienceCalc { get; set; } = null!;
    [Inject] StudyPlanner Planner { get; set; } = null!;
    [Inject] StudySessionEngine Sessions { get; set; } = null!;
    [Inject] CoursePlacementService Placements { get; set; } = null!;
    [Inject] InterviewSimulatorService Interviews { get; set; } = null!;
    [Inject] StudyTime Time { get; set; } = null!;

    [SupplyParameterFromQuery(Name = "section")] public string? Section { get; set; }
    [SupplyParameterFromQuery(Name = "unit")] public string? Unit { get; set; }
    [SupplyParameterFromQuery(Name = "course")] public string? CourseQuery { get; set; }
    [SupplyParameterFromQuery(Name = "session")] public string? PreviewSession { get; set; }

    string[] PathOptions = [];
    HashSet<string> ValidTopicIds = new(StringComparer.Ordinal);
    string browsePath = "";
    string? placementCourseId;
    string topicSearch = "";
    int browsePhase = -1;

    Course? PlacementCourse
    {
        get
        {
            if (view == "placement")
            {
                if (!string.IsNullOrWhiteSpace(CourseQuery) &&
                    Content.Courses.FirstOrDefault(c => c.Id == CourseQuery) is { } queryCourse)
                    return queryCourse;
                if (!string.IsNullOrWhiteSpace(placementCourseId) &&
                    Content.Courses.FirstOrDefault(c => c.Id == placementCourseId) is { } activePlacement)
                    return activePlacement;
            }
            if (Data is not null)
            {
                foreach (var path in Data.Settings?.Paths ?? [])
                {
                    if (Content.Courses.FirstOrDefault(c => c.Id == path) is { } selectedCourse &&
                        CoursePlacementService.NeedsCoursePlacement(selectedCourse, Data))
                        return selectedCourse;
                }
            }
            return Content.Courses.FirstOrDefault();
        }
    }

    Course? PendingPlacementCourse => Data is null
        ? null
        : (Data.Settings?.Paths ?? [])
            .Select(path => Content.Courses.FirstOrDefault(c => c.Id == path))
            .FirstOrDefault(course => course is not null && CoursePlacementService.NeedsCoursePlacement(course, Data));

    StudyTopic? FeaturedTopic => string.IsNullOrWhiteSpace(Unit)
        ? null
        : Planner.Catalog.FirstOrDefault(topic => string.Equals(topic.Id, Unit, StringComparison.OrdinalIgnoreCase));

    readonly CancellationTokenSource lifetime = new();

    IJSObjectReference? module;
    Progress? progress;
    Player? player;
    int calendarOffset, calendarMonthOffset, todayDraft;
    int emergencyMinutesDraft = StudyScheduleSettings.DefaultEmergencyMinutes;
    bool calendarWeeklyView;
    DateOnly? calendarSelectedDate;
    DateOnly today;
    string view = "today";
    bool busy, askingCoach, lighten, focusSession, blindMockRunning, activeIsTestOut, interviewResultActive;
    string? error, notice, coach;
    (StudyAttempt Attempt, StudyQuestion[] Questions)? lastReview;
    StudyTopic? activeTopic;
    StudyTopicProgress? transientTestOutState;
    StudyTopic? continueTopic;
    (StudyTopic Topic, StudyStartOptions Options)? budgetBlockedStart;
    string[] answers = [];
    PracticalLabView.LabCheckpointSaveRequest? pendingLabDraft;
    string[]? pendingInterviewDraft;
    readonly Dictionary<string, StudyGuidedResponse> guidedDrafts = new(StringComparer.Ordinal);

    StudyProgress? Data { get; set; }
    int EffectivePassThreshold => StudyScheduleSettings.EffectivePassThreshold(Data?.Settings);
    string EffectiveView => Data is not null && Data.Settings is null && view == "today" ? "settings" : view;
    StudyTopicProgress? Current => activeTopic is { } topic
        ? Data?.Topics.GetValueOrDefault(topic.Id) ?? (activeIsTestOut ? transientTestOutState : null)
        : null;
    StudyQuestion[] Questions => activeTopic is { } topic && Current is { } current ? StudySessionEngine.Questions(topic, current) : [];
    StudyDailyPlan? DailyPlan => Data is { } data ? Planner.BuildDailyPlan(data, today) : null;
    IReadOnlyList<StudyTask> Plan => Data is { } data ? Planner.Plan(data, today, DateTimeOffset.UtcNow) : [];
    int RemainingMinutes => DailyPlan?.RemainingBudgetMinutes ?? 0;

    sealed record StudyRenderSnapshot(
        StudyDailyPlan DailyPlan,
        IReadOnlyList<StudyTask> Plan,
        StudyDayDiagnosis Diagnosis,
        StudyProgressSummary Summary,
        StudyDayStatus TodayStatus);

    StudyRenderSnapshot? BuildRenderSnapshot()
    {
        if (Data is not { } data) return null;
        var now = DateTimeOffset.UtcNow;
        var daily = Planner.BuildDailyPlan(data, today);
        var actionable = daily.RemainingSteps.Where(step => step.ActionableNow).Select(step => step.Task).ToArray();
        var diagnosis = data.Settings is null
            ? new StudyDayDiagnosis(EmptyPlanReason.NotConfigured, 0, 0)
            : daily.RemainingSteps.Count > 0 && !daily.IsRestDay
                ? new StudyDayDiagnosis(EmptyPlanReason.None, daily.BudgetMinutes, daily.RemainingBudgetMinutes, NextTask: daily.RemainingSteps[0].Task)
                : Planner.DiagnoseEmptyPlan(data, today, now);
        var summary = StudyTracker.Summarize(data, Planner, today, now);
        var todayStatus = StudyTracker.DayStatus(data, Planner, today, today, now);
        return new(daily, actionable, diagnosis, summary, todayStatus);
    }

    TutorContext? StudyChatContextFor(StudyRenderSnapshot? snapshot)
    {
        if (player is null || Data is null) return null;
        if (view == "mock" && blindMockRunning)
            return null;
        if (view == "session")
        {
            if (activeIsTestOut || interviewResultActive || Current is { Stage: StudyStage.Assessment or StudyStage.Review })
                return null;
            if (activeTopic is { } topic && Current is { } current)
            {
                var stageLabel = current.Stage switch
                {
                    StudyStage.ChapterBriefing => "معارفهٔ فصل",
                    StudyStage.PracticalLab => "آزمایشگاه عملی",
                    StudyStage.Lesson => "آموزش",
                    StudyStage.Recovery => "تمرین اصلاحی",
                    _ => "تمرین"
                };
                return new($"{Content.CourseTitle(topic.Path)} · {topic.Title}", $"{stageLabel}: {topic.Goal}", topic.Source.Example);
            }
        }
        if (view == "lesson" && FeaturedTopic is { } preview)
            return new($"{Content.CourseTitle(preview.Path)} · {preview.Title}", preview.Goal, preview.Source.Example);
        if (view == "paths" && FeaturedTopic is { } selected)
            return new($"{Content.CourseTitle(selected.Path)} · {selected.Title}", selected.Goal, selected.Source.Example);
        if (view == "today" && snapshot?.Plan.FirstOrDefault() is { } next)
            return new($"آموزشگاه · {next.Topic.Title}", next.Topic.Goal);
        return new("آموزشگاه و کارگاه");
    }

    protected override async Task OnAfterRenderAsync(bool firstRender)
    {
        if (firstRender) await Load();
    }

    protected override void OnInitialized()
    {
        PathOptions = Content.Courses.Select(course => course.Id).ToArray();
        ValidTopicIds = Planner.Catalog.Select(t => t.Id).ToHashSet(StringComparer.Ordinal);
        browsePath = PathOptions.FirstOrDefault() ?? "";
    }

    protected override void OnParametersSet()
    {
        activeTopic = null;
        activeIsTestOut = false;
        interviewResultActive = false;
        coach = null;
        view = Section is "calendar" or "paths" or "mock" or "progress" or "settings" or "lesson" or "placement"
            ? Section
            : "today";
        if (view != "mock") blindMockRunning = false;
        if (view == "lesson" && FeaturedTopic?.Source is null) view = "paths";
        if (CourseQuery is not null && PathOptions.Contains(CourseQuery) && browsePath != CourseQuery)
        {
            browsePath = CourseQuery;
            browsePhase = -1;
        }
        else if (view == "paths" && CourseQuery is null && !PathOptions.Contains(browsePath))
        {
            browsePath = PathOptions.FirstOrDefault() ?? "";
            browsePhase = -1;
        }
        if (view == "calendar" && Data is { } data)
        {
            todayDraft = StudyScheduleSettings.Budget(data, today);
            calendarSelectedDate ??= today;
        }
    }

    async Task Load()
    {
        if (busy) return;
        busy = true;
        error = null;
        try
        {
            module ??= await Js.InvokeAsync<IJSObjectReference>("import", "./_content/ILearn.Presentation/study.js");
            await ReadDate();
            var loaded = await Store.Load();
            player = await Store.Profile();
            // A restored tab can resume its saved draft without counting idle time as study.
            foreach (var state in loaded.Study.Topics.Values.Where(state => state.ActiveSince is not null))
                StudySessionEngine.Pause(state, state.ActiveSince!.Value);
            progress = loaded;
            foreach (var lesson in Content.Lessons.Where(l => l.IsModularV4))
                ProgressMigrator.ReconcileModularChapterState(lesson, loaded.Study);
            Data = loaded.Study;
            if (StudyScheduleSettings.PruneUnknownContent(loaded.Study, PathOptions, ValidTopicIds))
            {
                Planner.SyncDayPlan(loaded.Study, today);
                await Store.Save(loaded);
            }
            todayDraft = StudyScheduleSettings.Budget(Data, today);
            emergencyMinutesDraft = StudyScheduleSettings.EffectiveEmergencyMinutes(Data.Settings);
            calendarSelectedDate ??= today;
            if (CourseQuery is null && Data.Settings?.Paths.FirstOrDefault(PathOptions.Contains) is { } primaryPath)
                browsePath = primaryPath;
        }
        catch (Exception ex) { RecordError(ex); }
        finally
        {
            busy = false;
            StateHasChanged();
        }
    }

    async Task ReadDate() =>
        today = DateOnly.ParseExact(await module!.InvokeAsync<string>("localDate"), "yyyy-MM-dd", CultureInfo.InvariantCulture);

    async Task<bool> Update(Action<StudyProgress, DateTimeOffset> change)
    {
        if (busy || progress is null || Data is not { } previous) return false;
        busy = true;
        notice = null;
        lastReview = null;
        error = null;
        budgetBlockedStart = null;
        continueTopic = null;
        try
        {
            await ReadDate();
            var candidate = JsonSerializer.Deserialize<StudyProgress>(JsonSerializer.Serialize(previous))!;
            change(candidate, DateTimeOffset.UtcNow);
            progress.Study = candidate;
            await Store.Save(progress);
            Data = candidate;
            return true;
        }
        catch (Exception ex)
        {
            progress.Study = previous;
            RecordError(ex);
            return false;
        }
        finally { busy = false; }
    }

    void RecordError(Exception ex)
    {
        Logger.LogWarning(ex, "Study action failed.");
        error = ex is ArgumentException or InvalidOperationException && ex.Message.Any(c => c is >= '\u0600' and <= '\u06ff')
            ? ex.Message
            : "ذخیره یا بارگذاری انجام نشد. دوباره تلاش کن.";
    }

    async Task Show(string tab)
    {
        var pause = await SavePaused();
        if (!pause.Saved) return;
        notice = pause.Notice;
        lastReview = null;
        error = null;
        budgetBlockedStart = null;
        continueTopic = null;
        activeIsTestOut = false;
        interviewResultActive = false;
        await SetView(tab);
    }

    async Task SetView(string tab)
    {
        view = tab;
        var target = tab == "today" ? "/study" : "/study?section=" + tab;
        if (Navigation.ToBaseRelativePath(Navigation.Uri) != target[1..])
        {
            StateHasChanged();
            await Task.Yield();
            Navigation.NavigateTo(target);
        }
    }

    async Task BeforeNavigation(LocationChangingContext context)
    {
        var pause = await SavePaused();
        if (!pause.Saved)
        {
            context.PreventNavigation();
            return;
        }
        activeTopic = null;
        activeIsTestOut = false;
        interviewResultActive = false;
        coach = null;
        if (pause.Notice is not null) notice = pause.Notice;
    }

    IReadOnlyList<StudyTopic> ChaptersNear(StudyTopic? next) =>
        Data is null ? [] : Planner.ChaptersNear(Data, next);

    async Task Appeal(StudyTopic topic, int index, string reason)
    {
        if (await Update((data, _) => AssessmentGrader.Appeal(data.Topics[topic.Id], index, reason)))
            notice = "بازبینی ثبت شد. بازخورد را در همین بخش ببین.";
    }

    void Remember(StudyProgress data, DateTimeOffset now) =>
        Planner.SyncDayPlan(data, today);

    static string FeelingLabel(StudyFeeling feeling) => feeling switch
    {
        StudyFeeling.Easy => "آسان بود",
        StudyFeeling.Good => "مناسب بود",
        StudyFeeling.Hard => "کمی سخت بود",
        _ => "خیلی خسته‌کننده بود"
    };

    public async ValueTask DisposeAsync()
    {
        await lifetime.CancelAsync();
        lifetime.Dispose();
        if (module is null) return;
        try { await module.DisposeAsync(); }
        catch (JSDisconnectedException) { }
    }
}
