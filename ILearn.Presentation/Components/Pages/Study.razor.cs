using System.Globalization;
using System.Text.Json;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Routing;
using Microsoft.Extensions.Logging;
using Microsoft.JSInterop;

namespace ILearn.Components.Pages;

public partial class Study : IAsyncDisposable
{
    [Inject] PlayerStore Store { get; set; } = null!;
    [Inject] ICurriculum Content { get; set; } = null!;
    [Inject] NavigationManager Navigation { get; set; } = null!;
    [Inject] IJSRuntime Js { get; set; } = null!;
    [Inject] ITutorModel Tutor { get; set; } = null!;
    [Inject] ILogger<Study> Logger { get; set; } = null!;

    [SupplyParameterFromQuery(Name = "section")] public string? Section { get; set; }
    [SupplyParameterFromQuery(Name = "unit")] public string? Unit { get; set; }
    [SupplyParameterFromQuery(Name = "course")] public string? CourseQuery { get; set; }
    [SupplyParameterFromQuery(Name = "session")] public string? PreviewSession { get; set; }
    StudyPlanner Planner = null!;
    StudySessionEngine Sessions = null!;
    static readonly StudyTime Time = new();
    string[] PathOptions = [];
    string browsePath = Lesson.CSharpSubject;
    string topicSearch = "";
    int browsePhase = -1;
    StudyTopic? FeaturedTopic => string.IsNullOrWhiteSpace(Unit) ? null :
        Planner.Catalog.FirstOrDefault(topic => string.Equals(topic.Id, Unit, StringComparison.OrdinalIgnoreCase));
    IEnumerable<StudyTopic> BrowseTopics => FeaturedTopic is { } featured ? [featured] :
        Planner.Catalog.Where(topic => topic.Path == browsePath &&
            (browsePhase == -1 || TopicPhase(topic) == browsePhase) &&
            (string.IsNullOrWhiteSpace(topicSearch) || topic.Id.Contains(topicSearch.Trim(), StringComparison.OrdinalIgnoreCase) ||
             topic.Title.Contains(topicSearch.Trim(), StringComparison.CurrentCultureIgnoreCase)));
    int[] Phases => Planner.Catalog.Where(topic => topic.Path == browsePath).Select(TopicPhase)
        .Distinct().Order().ToArray();
    static int TopicPhase(StudyTopic topic) => topic.Source!.Phase;
    string PhaseName(int phase) =>
        Planner.Catalog.First(topic => topic.Path == browsePath && TopicPhase(topic) == phase).Source!.PhaseTitle;
    readonly CancellationTokenSource lifetime = new();

    IJSObjectReference? module;
    Progress? progress;
    Player? player;
    int calendarOffset, todayDraft;
    DateOnly today;
    ElementReference sessionHeading;
    string view = "today";
    bool busy, lighten, focusSession;
    string? error, notice, coach;
    (StudyAttempt Attempt, StudyQuestion[] Questions)? lastReview;
    string appealReason = "";
    (string, int) appealTarget;
    StudyTopic? activeTopic;
    string[] answers = [];
    readonly Dictionary<string, StudyGuidedResponse> guidedDrafts = new(StringComparer.Ordinal);
    StudyProgress? Data { get; set; }
    StudyTopicProgress? Current => activeTopic is { } topic ? Data?.Topics.GetValueOrDefault(topic.Id) : null;
    StudyQuestion[] Questions => activeTopic is { } topic && Current is { } current ? StudySessionEngine.Questions(topic, current) : [];
    IReadOnlyList<StudyTask> Plan => Data is { } data ? Planner.Plan(data, today, DateTimeOffset.UtcNow) : [];
    int RemainingMinutes => Data is { } data
        ? Math.Max(0, StudyPlanner.Budget(data, today) - (int)Math.Ceiling(StudyPlanner.SecondsUsed(data, today, DateTimeOffset.UtcNow) / 60d)) : 0;

    protected override async Task OnAfterRenderAsync(bool firstRender)
    {
        if (firstRender) await Load();
        if (view == "session" && focusSession)
        {
            focusSession = false;
            await sessionHeading.FocusAsync();
        }
    }

    protected override void OnInitialized()
    {
        Planner = new(StudyCatalog.FromCurriculum(Content));
        Sessions = new(Planner);
        PathOptions = Content.Courses.Select(course => course.Id).ToArray();
    }

    protected override void OnParametersSet()
    {
        view = Section is "calendar" or "paths" or "progress" or "settings" or "lesson" ? Section : "today";
        if (view == "lesson" && FeaturedTopic?.Source is null) view = "paths";
        if (CourseQuery is not null && PathOptions.Contains(CourseQuery) && browsePath != CourseQuery)
        {
            browsePath = CourseQuery;
            browsePhase = -1;
        }
        if (view == "calendar" && Data is { } data) todayDraft = StudyPlanner.Budget(data, today);
    }

    void BrowsePath(ChangeEventArgs e)
    {
        browsePath = e.Value?.ToString() ?? Lesson.CSharpSubject;
        browsePhase = -1;
        topicSearch = "";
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
            todayDraft = StudyPlanner.Budget(Data, today);
        }
        catch (Exception ex) { RecordError(ex); }
        finally
        {
            busy = false;
            StateHasChanged();
        }
    }

    async Task ReadDate()
        => today = DateOnly.ParseExact(await module!.InvokeAsync<string>("localDate"), "yyyy-MM-dd", CultureInfo.InvariantCulture);

    async Task<bool> Update(Action<StudyProgress, DateTimeOffset> change)
    {
        if (busy || progress is null || Data is not { } previous) return false;
        busy = true;
        notice = null;
        lastReview = null;
        error = null;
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
            ? ex.Message : "ذخیره یا بارگذاری انجام نشد. دوباره تلاش کن.";
    }

    async Task Show(string tab)
    {
        if (!await SavePaused()) return;
        notice = null;
        lastReview = null;
        error = null;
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
        if (!await SavePaused()) context.PreventNavigation();
    }

    IReadOnlyList<StudyTopic> ChaptersNear(StudyTopic? next)
    {
        var path = next?.Path ?? Data?.Settings?.Paths.FirstOrDefault();
        var chapters = Planner.Catalog.Where(topic => topic.Path == path).ToArray();
        var position = Array.FindIndex(chapters, topic => topic.Id == next?.Id);
        return chapters.Skip(Math.Max(0, position - 2)).Take(4).ToArray();
    }

    void OpenAppeal(string id, int index)
    {
        appealTarget = (id, index);
        appealReason = "";
    }

    async Task Appeal(StudyTopic topic, int index)
    {
        if (await Update((data, _) => StudySessionEngine.Appeal(data.Topics[topic.Id], index, appealReason)))
            notice = "بازبینی ثبت شد. بازخورد را در همین بخش ببین.";
    }

    void Remember(StudyProgress data, DateTimeOffset now)
        => StudyPlanner.RememberPlan(data, today, Planner.Plan(data, today, now));

    string Prerequisites(StudyTopic topic) => string.Join("، ", Planner.Catalog
        .Where(item => topic.Prerequisites.Contains(item.Id)).Select(item => item.Title));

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
