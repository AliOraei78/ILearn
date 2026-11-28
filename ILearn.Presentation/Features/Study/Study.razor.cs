using System.Globalization;
using System.Text.Json;
using ILearn.Features.Study.Views;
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

    [SupplyParameterFromQuery(Name = "section")] public string? Section { get; set; }
    [SupplyParameterFromQuery(Name = "unit")] public string? Unit { get; set; }
    [SupplyParameterFromQuery(Name = "course")] public string? CourseQuery { get; set; }
    [SupplyParameterFromQuery(Name = "session")] public string? PreviewSession { get; set; }

    StudyPlanner Planner = null!;
    StudySessionEngine Sessions = null!;
    static readonly StudyTime Time = new();
    string[] PathOptions = [];
    string[] CorePathOptions = [];
    string[] ReferencePathOptions = [];
    StudyTopic[] CoreCatalog = [];
    HashSet<string> CoreTopicIds = new(StringComparer.Ordinal);
    string browsePath = "";
    string? placementCourseId;
    string topicSearch = "";
    int browsePhase = -1;

    IReadOnlyList<string> PrimaryPathOptions => CorePathOptions.Length > 0 ? CorePathOptions : PathOptions;

    Course? PlacementCourse
    {
        get
        {
            if (view == "placement")
            {
                if (!string.IsNullOrWhiteSpace(CourseQuery) &&
                    Content.Courses.FirstOrDefault(c => c.Id == CourseQuery && c.PlacementQuestions is { Length: > 0 }) is { } queryCourse)
                    return queryCourse;
                if (!string.IsNullOrWhiteSpace(placementCourseId) &&
                    Content.Courses.FirstOrDefault(c => c.Id == placementCourseId && c.PlacementQuestions is { Length: > 0 }) is { } activePlacement)
                    return activePlacement;
            }
            if (Data is not null)
            {
                foreach (var path in Data.Settings?.Paths ?? [])
                {
                    if (Content.Courses.FirstOrDefault(c => c.Id == path) is { } selectedCourse &&
                        StudySessionEngine.NeedsCoursePlacement(selectedCourse, Data))
                        return selectedCourse;
                }
            }
            return Content.Courses.FirstOrDefault(c => c.IsCore && c.PlacementQuestions is { Length: > 0 });
        }
    }

    Course? PendingPlacementCourse => Data is null
        ? null
        : (Data.Settings?.Paths ?? [])
            .Select(path => Content.Courses.FirstOrDefault(c => c.Id == path))
            .FirstOrDefault(course => course is not null && StudySessionEngine.NeedsCoursePlacement(course, Data));

    StudyTopic? FeaturedTopic => string.IsNullOrWhiteSpace(Unit)
        ? null
        : Planner.Catalog.FirstOrDefault(topic => string.Equals(topic.Id, Unit, StringComparison.OrdinalIgnoreCase));

    readonly CancellationTokenSource lifetime = new();

    IJSObjectReference? module;
    Progress? progress;
    Player? player;
    int calendarOffset, calendarMonthOffset, todayDraft;
    int emergencyMinutesDraft = StudyPlanner.DefaultEmergencyMinutes;
    bool calendarWeeklyView;
    DateOnly? calendarSelectedDate;
    DateOnly today;
    string view = "today";
    bool busy, askingCoach, lighten, focusSession, blindMockRunning;
    string? error, notice, coach;
    (StudyAttempt Attempt, StudyQuestion[] Questions)? lastReview;
    StudyTopic? activeTopic;
    StudyTopic? continueTopic;
    (StudyTopic Topic, StudyStartOptions Options)? budgetBlockedStart;
    string[] answers = [];
    readonly Dictionary<string, StudyGuidedResponse> guidedDrafts = new(StringComparer.Ordinal);

    // Free practice / self-test transient state (never modifies StudyProgress)
    StudyTopic? freeTopic;
    StudyFreeMode freeMode;
    int freeVariantIndex, freeHintLevel;
    string[] freeAnswers = [];
    string? freeCoach, freeReturnUrl;

    StudyProgress? Data { get; set; }
    string EffectiveView => Data is not null && Data.Settings is null && view == "today" ? "settings" : view;
    StudyProgressSummary? ProgressSummary => Data is { } data ? StudyTracker.Summarize(data, Planner, today, DateTimeOffset.UtcNow) : null;
    StudyTopicProgress? Current => activeTopic is { } topic ? Data?.Topics.GetValueOrDefault(topic.Id) : null;
    StudyQuestion[] Questions => activeTopic is { } topic && Current is { } current ? StudySessionEngine.Questions(topic, current) : [];
    StudyQuestion[] FreeQuestions => freeTopic is { } topic
        ? StudySessionEngine.FreeQuestions(topic, Data?.Topics.GetValueOrDefault(topic.Id), freeMode, freeVariantIndex)
        : [];
    StudyDailyPlan? DailyPlan => Data is { } data ? Planner.BuildDailyPlan(data, today) : null;
    IReadOnlyList<StudyTask> Plan => Data is { } data ? Planner.Plan(data, today, DateTimeOffset.UtcNow) : [];
    IReadOnlyList<StudyPlannedStep> ProjectedPlan => DailyPlan?.RemainingSteps ?? [];
    StudyDayDiagnosis? Diagnosis => Data is { } data ? Planner.DiagnoseEmptyPlan(data, today, DateTimeOffset.UtcNow) : null;
    int RemainingMinutes => DailyPlan is { } daily ? Math.Max(0, daily.BudgetMinutes - daily.CompletedEstimatedMinutes) : 0;

    TutorContext? StudyChatContext
    {
        get
        {
            if (player is null || Data is null) return null;
            if (view == "mock" && blindMockRunning)
                return null;
            if (view == "session")
            {
                if (Current is { Stage: StudyStage.Assessment or StudyStage.Placement or StudyStage.Review })
                    return null;
                if (activeTopic is { } topic && Current is { } current)
                {
                    var stageLabel = current.Stage == StudyStage.Lesson ? "آموزش"
                        : current.Stage == StudyStage.Recovery ? "تمرین اصلاحی" : "تمرین";
                    return new($"{Content.CourseTitle(topic.Path)} · {topic.Title}", $"{stageLabel}: {topic.Goal}", topic.Source.Example);
                }
            }
            if (view == "free" && freeTopic is { } free)
            {
                if (freeMode == StudyFreeMode.SelfTest) return null;
                return new($"{Content.CourseTitle(free.Path)} · {free.Title}", $"تمرین آزاد: {free.Goal}", free.Source.Example);
            }
            if (view == "lesson" && FeaturedTopic is { } preview)
                return new($"{Content.CourseTitle(preview.Path)} · {preview.Title}", preview.Goal, preview.Source.Example);
            if (view == "paths" && FeaturedTopic is { } selected)
                return new($"{Content.CourseTitle(selected.Path)} · {selected.Title}", selected.Goal, selected.Source.Example);
            if (view == "today" && Plan.FirstOrDefault() is { } next)
                return new($"آموزشگاه · {next.Topic.Title}", next.Topic.Goal);
            return new("آموزشگاه و کارگاه");
        }
    }

    protected override async Task OnAfterRenderAsync(bool firstRender)
    {
        if (firstRender) await Load();
    }

    protected override void OnInitialized()
    {
        Planner = new(StudyCatalog.FromCurriculum(Content));
        Sessions = new(Planner);
        PathOptions = Content.Courses.Select(course => course.Id).ToArray();
        CorePathOptions = Content.Courses.Where(course => course.IsCore).Select(course => course.Id).ToArray();
        ReferencePathOptions = Content.Courses.Where(course => !course.IsCore).Select(course => course.Id).ToArray();
        var coreSet = CorePathOptions.ToHashSet(StringComparer.Ordinal);
        CoreCatalog = coreSet.Count > 0
            ? Planner.Catalog.Where(t => coreSet.Contains(t.Path)).ToArray()
            : [.. Planner.Catalog];
        CoreTopicIds = CoreCatalog.Select(t => t.Id).ToHashSet(StringComparer.Ordinal);
        browsePath = PrimaryPathOptions.FirstOrDefault() ?? "";
    }

    protected override void OnParametersSet()
    {
        if (Section is "practice" or "quiz" && FeaturedTopic is { } freeTarget)
        {
            var requestedMode = Section == "quiz" ? StudyFreeMode.SelfTest : StudyFreeMode.Practice;
            if (view != "free" || freeTopic?.Id != freeTarget.Id || freeMode != requestedMode)
                InitializeFree(freeTarget, requestedMode, StudyLinks.Chapter(freeTarget.Id));
            return;
        }

        view = Section is "calendar" or "paths" or "reference" or "mock" or "progress" or "settings" or "lesson" or "placement"
            ? Section
            : "today";
        if (view != "mock") blindMockRunning = false;
        if (view == "lesson" && FeaturedTopic?.Source is null) view = "paths";
        if (CourseQuery is not null && PathOptions.Contains(CourseQuery) && browsePath != CourseQuery)
        {
            browsePath = CourseQuery;
            browsePhase = -1;
        }
        else if (view == "paths" && CourseQuery is null && !PrimaryPathOptions.Contains(browsePath))
        {
            browsePath = PrimaryPathOptions.FirstOrDefault() ?? "";
            browsePhase = -1;
        }
        if (view == "calendar" && Data is { } data)
        {
            todayDraft = StudyPlanner.Budget(data, today);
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
            Data = loaded.Study;
            if (StudyPlanner.MigrateLegacyAcademyToCore(loaded, CorePathOptions, CoreTopicIds))
            {
                Planner.SyncDayPlan(loaded.Study, today);
                await Store.Save(loaded);
                notice = "آموزشگاه و کارگاه به مسیر مصاحبه‌محور جدید منتقل شد و پیشرفت‌های قدیمی پاک‌سازی شدند.";
            }
            todayDraft = StudyPlanner.Budget(Data, today);
            emergencyMinutesDraft = StudyPlanner.EffectiveEmergencyMinutes(Data.Settings);
            calendarSelectedDate ??= today;
            if (view == "free" && freeTopic is not null)
                ResetFreeAnswers();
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
        freeTopic = null;
        SetView(tab);
    }

    void SetView(string tab)
    {
        view = tab;
        var target = tab == "today" ? "/study" : "/study?section=" + tab;
        if (Navigation.ToBaseRelativePath(Navigation.Uri) != target[1..])
            Navigation.NavigateTo(target);
    }

    async Task BeforeNavigation(LocationChangingContext context)
    {
        var pause = await SavePaused();
        if (!pause.Saved) context.PreventNavigation();
        else if (pause.Notice is not null) notice = pause.Notice;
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
