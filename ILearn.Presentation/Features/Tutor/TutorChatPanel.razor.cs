using System.Net;
using ILearn.Presentation;
using Microsoft.AspNetCore.Components;
using Microsoft.JSInterop;

namespace ILearn.Features.Tutor;

public partial class TutorChatPanel
{
    static readonly string[] QuickStarters =
    [
        "برای شروع این بخش یک سرنخ کوتاه بده",
        "مفهوم اصلی این موضوع را خیلی ساده توضیح بده",
        "یک مثال کوچک با کد برای درک بهتر بزن"
    ];

    sealed record PanelInitResult(string Mode, int TzOffsetMinutes);

    [Inject] TutorContextState Context { get; set; } = null!;
    [Inject] TutorChat Chat { get; set; } = null!;
    [Inject] LearningUiOptions Experience { get; set; } = null!;
    [Inject] NavigationManager Navigation { get; set; } = null!;
    [Inject] IJSRuntime JS { get; set; } = null!;
    [Inject] ILogger<TutorChatPanel> Logger { get; set; } = null!;

    readonly CancellationTokenSource lifetime = new();
    readonly List<TutorThread> threads = [];
    readonly List<TutorTurn> turns = [];
    ElementReference dialog, heading, transcript;
    TutorThreadSidebar? sidebar;
    TutorComposer? composer;
    Task<IJSObjectReference>? moduleTask;
    DotNetObjectReference<TutorChatPanel>? selfRef;
    CancellationTokenSource? sendCts, historyCts, noticeCts, copyBadgeCts;

    Guid? activeThreadId, renamingThreadId, deletingThreadId;
    long? scrollBefore, copiedTurnId;
    int? tzOffsetMinutes;
    long historyRequestVersion;
    string sizeMode = "compact", lastNonFullscreenMode = "compact";
    string draft = "", transientNotice = "", liveAnnouncement = "", threadSearch = "", renameDraft = "";
    string? error, pendingQuestion, pendingTopic, failedQuestion;
    DateTimeOffset pendingCreatedAt;
    bool open, loadingThreads, threadsLoaded, loadingTurns, turnsLoaded, sending, expired, hasOlder, disposed;
    bool openDialog, closeDialog, focusLauncher, focusHeading, focusComposer, focusRenameInput, scroll, panelInitialized, historyOpen, showScrollBottom, resetComposer, clearComposerDom;

    TutorThread? ActiveThread => activeThreadId is { } id ? threads.FirstOrDefault(t => t.Id == id) : null;
    string PanelClass => $"tutor-panel tutor-mode-{sizeMode}";
    string LoginRedirectUrl => "/login?returnUrl=" + Uri.EscapeDataString(new Uri(Navigation.Uri).PathAndQuery);

    protected override void OnInitialized() => Context.Changed += ContextChanged;

    void ContextChanged() => _ = InvokeAsync(async () =>
    {
        if (Context.Current is null)
        {
            open = openDialog = focusHeading = focusComposer = closeDialog = focusLauncher = false;
            StateHasChanged();
            return;
        }
        var opening = Context.IsOpen && !open;
        var closing = !Context.IsOpen && open;
        if (closing)
        {
            open = openDialog = focusHeading = focusComposer = false;
            closeDialog = true;
            focusLauncher = !Context.IsMinimized;
        }
        if (opening)
        {
            var loadingWork = Open();
            StateHasChanged();
            await loadingWork;
        }
        StateHasChanged();
    });

    async Task Open()
    {
        open = true;
        openDialog = true;
        focusComposer = !expired;
        focusHeading = expired;
        closeDialog = false;
        error = null;
        if (!sending && !loadingThreads && !loadingTurns && !expired)
        {
            if (!threadsLoaded)
                await LoadThreads(selectLatestIfUnset: activeThreadId is null);
            else if (activeThreadId is { } id && !turnsLoaded)
                await LoadHistory(id, null);
        }
        Context.SetActiveThreadTitle(ActiveThread?.Title);
    }

    void Close() => Context.Close();

    void Minimize()
    {
        Context.SetActiveThreadTitle(ActiveThread?.Title);
        Context.Minimize();
    }

    Task UseStarter(string prompt) => SendCore(prompt);

    Task Send() => SendCore(draft);

    [JSInvokable]
    public Task SubmitFromComposer(string text) => InvokeAsync(() => SendCore(text));

    void CancelSend() => sendCts?.Cancel();

    async Task RetryFailedSend()
    {
        if (failedQuestion is not { } retryText || sending) return;
        await SendCore(retryText);
    }

    async Task SendCore(string rawText)
    {
        var question = rawText.Trim();
        if (question.Length > TutorChat.MaxQuestionLength)
            question = question[..TutorChat.MaxQuestionLength];
        if (sending || loadingTurns || loadingThreads || expired || question.Length == 0 || Context.Current is not { } context)
            return;

        sending = true;
        error = null;
        failedQuestion = null;
        transientNotice = "";
        liveAnnouncement = "در حال دریافت پاسخ مربی…";
        pendingQuestion = question;
        pendingTopic = context.Topic;
        pendingCreatedAt = DateTimeOffset.UtcNow;
        draft = "";
        resetComposer = true;
        clearComposerDom = true;
        scrollBefore = null;
        scroll = true;
        showScrollBottom = false;
        Context.SetSending(true);

        sendCts?.Dispose();
        sendCts = CancellationTokenSource.CreateLinkedTokenSource(lifetime.Token);
        var currentSendCts = sendCts;

        StateHasChanged();

        try
        {
            var result = await Chat.Ask(activeThreadId, context, question, currentSendCts.Token);
            pendingQuestion = null;
            pendingTopic = null;
            activeThreadId = result.Thread.Id;
            Context.SetActiveThreadTitle(result.Thread.Title);
            threadsLoaded = true;
            threads.RemoveAll(t => t.Id == result.Thread.Id);
            threads.Insert(0, result.Thread);
            turns.Add(result.Turn);
            turnsLoaded = true;
            scrollBefore = null;
            scroll = true;
            showScrollBottom = false;
            liveAnnouncement = "پاسخ مربی آماده است.";
            if (!open)
                Context.MarkUnreadReply();
            else
                focusComposer = true;
        }
        catch (UnauthorizedAccessException)
        {
            pendingQuestion = null;
            pendingTopic = null;
            RestoreDraft(question);
            Expire();
        }
        catch (OperationCanceledException) when (currentSendCts.IsCancellationRequested && !lifetime.IsCancellationRequested)
        {
            pendingQuestion = null;
            pendingTopic = null;
            RestoreDraft(question);
            liveAnnouncement = "پاسخ‌دهی متوقف شد.";
            ShowTransientNotice("پاسخ‌دهی متوقف شد.");
            if (open) focusComposer = true;
        }
        catch (Exception ex)
        {
            if (disposed) return;
            pendingQuestion = null;
            pendingTopic = null;
            failedQuestion = question;
            RestoreDraft(question);
            error = DescribeError(ex);
            liveAnnouncement = error;
            Logger.LogWarning(ex, "Tutor reply failed");
        }
        finally
        {
            sending = false;
            Context.SetSending(false);
            if (ReferenceEquals(sendCts, currentSendCts))
            {
                sendCts.Dispose();
                sendCts = null;
            }
        }
    }

    void RestoreDraft(string question)
    {
        if (string.IsNullOrWhiteSpace(draft))
        {
            draft = question;
            resetComposer = true;
            clearComposerDom = false;
        }
    }

    string DescribeError(Exception ex)
    {
        if (ex is InvalidOperationException or ArgumentException && ex.Message.Any(c => c is >= '\u0600' and <= '\u06ff'))
            return ex.Message;
        if (ex is HttpRequestException httpEx)
        {
            return httpEx.StatusCode switch
            {
                HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden =>
                    "احراز هویت سرویس هوش مصنوعی ناموفق بود (۴۰۱/۴۰۳)؛ کلید API را در تنظیمات بررسی کن.",
                HttpStatusCode.PaymentRequired =>
                    "اعتبار سرویس هوش مصنوعی کافی نیست یا مدل پولی است (۴۰۲).",
                HttpStatusCode.NotFound =>
                    "مدل یا نشانی سرویس هوش مصنوعی پیدا نشد (۴۰۴)؛ تنظیمات هوش مصنوعی را بررسی کن.",
                HttpStatusCode.TooManyRequests =>
                    "درخواست‌های سرویس هوش مصنوعی موقتاً به سقف رسیده (۴۲۹)؛ چند لحظه بعد دوباره تلاش کن.",
                _ => Experience.LocalProfile
                    ? $"اتصال به سرویس هوش مصنوعی برقرار نشد{(httpEx.StatusCode is { } statusCode ? $" (کد {PersianDates.ToPersianDigits((int)statusCode)})" : "")}. کلید، Endpoint یا سرویس محلی را بررسی کن."
                    : $"اتصال به سرویس هوش مصنوعی برقرار نشد{(httpEx.StatusCode is { } otherCode ? $" (کد {PersianDates.ToPersianDigits((int)otherCode)})" : "")}. تنظیمات هوش مصنوعی یا اینترنت را بررسی کن."
            };
        }
        if (ex is OperationCanceledException or TimeoutException)
            return "مهلت انتظار پاسخ تمام شد؛ لحظاتی بعد دوباره تلاش کن.";
        return Experience.LocalProfile
            ? "پاسخ دریافت یا ذخیره نشد. تنظیمات هوش مصنوعی (کلید، Endpoint یا سرویس محلی) را بررسی کن و دوباره تلاش کن."
            : "پاسخ دریافت یا ذخیره نشد. تنظیمات هوش مصنوعی یا اتصال سرویس را بررسی کن و دوباره تلاش کن.";
    }

    void Expire()
    {
        expired = true;
        threads.Clear();
        turns.Clear();
        activeThreadId = null;
        hasOlder = false;
        transientNotice = "";
        failedQuestion = null;
        error = "نشست حسابت پایان یافته. اگر سؤالت ذخیره نشده، پیش از ورود دوباره آن را کپی کن.";
    }

    string TimeLabel(DateTimeOffset value)
    {
        if (value == default) return "";
        var local = tzOffsetMinutes.HasValue
            ? value.ToOffset(TimeSpan.FromMinutes(-tzOffsetMinutes.Value))
            : value.ToLocalTime();
        return PersianDates.ToPersianDigits($"{local:HH:mm}");
    }
}
