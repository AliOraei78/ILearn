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

    Task<IJSObjectReference> GetModuleAsync() =>
        moduleTask ??= JS.InvokeAsync<IJSObjectReference>("import", "./_content/ILearn.Presentation/tutor-chat.js?v=3").AsTask();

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

    [JSInvokable]
    public void CancelFromDialog()
    {
        if (!open) return;
        if (renamingThreadId is not null || deletingThreadId is not null)
        {
            CancelInlineAction();
            return;
        }
        Close();
    }

    [JSInvokable]
    public void CancelInlineAction()
    {
        if (renamingThreadId is null && deletingThreadId is null) return;
        CancelInlineActions();
        StateHasChanged();
    }

    [JSInvokable]
    public void CloseFromBackdrop()
    {
        if (!open) return;
        Close();
    }

    void CancelInlineActions()
    {
        renamingThreadId = null;
        deletingThreadId = null;
        renameDraft = "";
    }

    void Minimize()
    {
        Context.SetActiveThreadTitle(ActiveThread?.Title);
        Context.Minimize();
    }

    void ToggleHistory() => historyOpen = !historyOpen;

    void ClearThreadSearch() => threadSearch = "";

    async Task ToggleWide()
    {
        sizeMode = sizeMode == "wide" ? "compact" : "wide";
        lastNonFullscreenMode = sizeMode;
        if (sizeMode == "compact") historyOpen = false;
        var module = await TryGetLoadedModuleAsync();
        if (module is not null)
            await module.InvokeVoidAsync("applySizeMode", dialog, sizeMode, true);
    }

    async Task ToggleFullscreen()
    {
        if (sizeMode == "fullscreen")
            sizeMode = lastNonFullscreenMode;
        else
        {
            lastNonFullscreenMode = sizeMode == "wide" ? "wide" : "compact";
            sizeMode = "fullscreen";
        }
        if (sizeMode == "compact") historyOpen = false;
        var module = await TryGetLoadedModuleAsync();
        if (module is not null)
            await module.InvokeVoidAsync("applySizeMode", dialog, sizeMode, false);
    }

    async Task LoadThreads(bool selectLatestIfUnset)
    {
        if (loadingThreads) return;
        loadingThreads = true;
        error = null;
        try
        {
            var loaded = await Chat.Threads(lifetime.Token);
            threads.Clear();
            threads.AddRange(loaded);
            if (threads.Count == 0) threadSearch = "";
            threadsLoaded = true;
            if (selectLatestIfUnset && threads.Count > 0)
            {
                activeThreadId = threads[0].Id;
                await LoadHistory(threads[0].Id, null);
            }
            else if (activeThreadId is null)
            {
                turns.Clear();
                turnsLoaded = true;
                hasOlder = false;
            }
            else if (activeThreadId is { } currentId && threads.All(t => t.Id != currentId))
            {
                activeThreadId = null;
                turns.Clear();
                turnsLoaded = true;
                hasOlder = false;
            }
        }
        catch (UnauthorizedAccessException) { Expire(); }
        catch (OperationCanceledException) when (lifetime.IsCancellationRequested) { }
        catch (Exception ex)
        {
            if (disposed) return;
            error = "فهرست گفت‌وگوها باز نشد. دوباره تلاش کن.";
            Logger.LogWarning(ex, "Tutor thread list load failed");
        }
        finally { loadingThreads = false; }
    }

    async Task SelectThread(TutorThread thread)
    {
        if (sending) return;
        CancelInlineActions();
        error = null;
        failedQuestion = null;
        showScrollBottom = false;
        activeThreadId = thread.Id;
        turns.Clear();
        turnsLoaded = false;
        hasOlder = false;
        Context.SetActiveThreadTitle(thread.Title);
        var loaded = await LoadHistory(thread.Id, null);
        if (loaded && activeThreadId == thread.Id)
        {
            var module = await TryGetLoadedModuleAsync();
            if (module is not null && !await module.InvokeAsync<bool>("isSplitHistory", dialog))
            {
                historyOpen = false;
                focusComposer = !expired;
            }
        }
    }

    async Task StartNewChat()
    {
        if (sending) return;
        historyRequestVersion++;
        historyCts?.Cancel();
        activeThreadId = null;
        Context.SetActiveThreadTitle(null);
        CancelInlineActions();
        turns.Clear();
        turnsLoaded = true;
        hasOlder = false;
        error = null;
        failedQuestion = null;
        transientNotice = "";
        showScrollBottom = false;
        var module = await TryGetLoadedModuleAsync();
        if (module is not null && !await module.InvokeAsync<bool>("isSplitHistory", dialog))
            historyOpen = false;
        focusComposer = !expired;
        StateHasChanged();
    }

    void BeginRename(TutorThread thread)
    {
        if (sending) return;
        deletingThreadId = null;
        renamingThreadId = thread.Id;
        renameDraft = thread.Title;
        focusRenameInput = true;
    }

    void CancelRename()
    {
        renamingThreadId = null;
        renameDraft = "";
    }

    async Task SubmitRename(Guid threadId)
    {
        if (sending) return;
        var trimmed = renameDraft.Trim();
        if (trimmed.Length == 0 || trimmed.Length > TutorChat.MaxTitleLength) return;
        try
        {
            if (await Chat.Rename(threadId, trimmed, lifetime.Token))
            {
                var index = threads.FindIndex(t => t.Id == threadId);
                if (index >= 0) threads[index] = threads[index] with { Title = trimmed };
                if (activeThreadId == threadId) Context.SetActiveThreadTitle(trimmed);
                renamingThreadId = null;
                renameDraft = "";
                error = null;
            }
        }
        catch (UnauthorizedAccessException) { Expire(); }
        catch (Exception ex)
        {
            error = "تغییر نام انجام نشد. دوباره تلاش کن.";
            Logger.LogWarning(ex, "Tutor thread rename failed");
        }
    }

    void BeginDelete(TutorThread thread)
    {
        if (sending) return;
        renamingThreadId = null;
        deletingThreadId = thread.Id;
    }

    void CancelDelete() => deletingThreadId = null;

    async Task ConfirmDelete(Guid threadId)
    {
        if (sending) return;
        try
        {
            if (await Chat.Delete(threadId, lifetime.Token))
            {
                threads.RemoveAll(t => t.Id == threadId);
                if (threads.Count == 0) threadSearch = "";
                deletingThreadId = null;
                if (activeThreadId == threadId)
                {
                    activeThreadId = null;
                    Context.SetActiveThreadTitle(null);
                    turns.Clear();
                    turnsLoaded = true;
                    hasOlder = false;
                    showScrollBottom = false;
                }
                error = null;
                ShowTransientNotice("گفت‌وگو حذف شد.");
            }
        }
        catch (UnauthorizedAccessException) { Expire(); }
        catch (Exception ex)
        {
            error = "حذف گفت‌وگو انجام نشد. دوباره تلاش کن.";
            Logger.LogWarning(ex, "Tutor thread delete failed");
        }
    }

    async Task RetryLoad()
    {
        if (!threadsLoaded)
            await LoadThreads(selectLatestIfUnset: activeThreadId is null);
        else if (activeThreadId is { } id)
            await LoadHistory(id, null);
    }

    Task LoadOlder() => activeThreadId is { } id && turns.Count > 0
        ? LoadHistory(id, turns[0].Id)
        : Task.CompletedTask;

    async Task<bool> LoadHistory(Guid threadId, long? before)
    {
        if (before is not null && loadingTurns) return false;
        if (before is null) historyCts?.Cancel();
        historyCts?.Dispose();
        historyCts = CancellationTokenSource.CreateLinkedTokenSource(lifetime.Token);
        var token = historyCts.Token;
        var version = ++historyRequestVersion;

        loadingTurns = true;
        error = null;
        try
        {
            var history = await Chat.History(threadId, before, token);
            if (version != historyRequestVersion || activeThreadId != threadId) return false;
            if (before is null) turns.Clear();
            turns.InsertRange(0, history.Turns);
            turnsLoaded = true;
            hasOlder = history.HasOlder;
            scrollBefore = before;
            scroll = true;
            if (before is not null) ShowTransientNotice("پیام‌های قبلی بارگذاری شد.");
            return true;
        }
        catch (UnauthorizedAccessException) { Expire(); return false; }
        catch (OperationCanceledException) when (token.IsCancellationRequested) { return false; }
        catch (Exception ex)
        {
            if (disposed || version != historyRequestVersion) return false;
            error = "تاریخچه باز نشد. دوباره تلاش کن.";
            Logger.LogWarning(ex, "Tutor history load failed");
            return false;
        }
        finally
        {
            if (version == historyRequestVersion) loadingTurns = false;
        }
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
                    ? $"اتصال به سرویس هوش مصنوعی برقرار نشد{(httpEx.StatusCode is { } statusCode ? $" (کد {(int)statusCode})" : "")}. کلید، Endpoint یا سرویس محلی را بررسی کن."
                    : $"اتصال به سرویس هوش مصنوعی برقرار نشد{(httpEx.StatusCode is { } otherCode ? $" (کد {(int)otherCode})" : "")}. تنظیمات هوش مصنوعی یا اینترنت را بررسی کن."
            };
        }
        if (ex is OperationCanceledException or TimeoutException)
            return "مهلت انتظار پاسخ تمام شد؛ لحظاتی بعد دوباره تلاش کن.";
        return Experience.LocalProfile
            ? "پاسخ دریافت یا ذخیره نشد. تنظیمات هوش مصنوعی (کلید، Endpoint یا سرویس محلی) را بررسی کن و دوباره تلاش کن."
            : "پاسخ دریافت یا ذخیره نشد. تنظیمات هوش مصنوعی یا اتصال سرویس را بررسی کن و دوباره تلاش کن.";
    }

    void ShowTransientNotice(string message)
    {
        transientNotice = message;
        noticeCts?.Cancel();
        noticeCts?.Dispose();
        noticeCts = CancellationTokenSource.CreateLinkedTokenSource(lifetime.Token);
        var token = noticeCts.Token;
        _ = ClearNoticeAfterDelay(message, token);
    }

    async Task ClearNoticeAfterDelay(string message, CancellationToken token)
    {
        try
        {
            await Task.Delay(3000, token);
            if (!disposed && transientNotice == message)
            {
                transientNotice = "";
                await InvokeAsync(StateHasChanged);
            }
        }
        catch (OperationCanceledException) { }
    }

    async Task<bool> CopyCodeBlock(string code)
    {
        var module = await TryGetLoadedModuleAsync();
        return module is not null && await module.InvokeAsync<bool>("copyText", code);
    }

    Task CopyReplyArgs((long TurnId, string Answer) args) => CopyReply(args.TurnId, args.Answer);

    async Task CopyReply(long turnId, string answer)
    {
        var module = await TryGetLoadedModuleAsync();
        if (module is null) return;
        if (await module.InvokeAsync<bool>("copyText", answer))
        {
            copiedTurnId = turnId;
            copyBadgeCts?.Cancel();
            copyBadgeCts?.Dispose();
            copyBadgeCts = CancellationTokenSource.CreateLinkedTokenSource(lifetime.Token);
            _ = ClearCopyBadgeAfterDelay(turnId, copyBadgeCts.Token);
        }
    }

    async Task ClearCopyBadgeAfterDelay(long turnId, CancellationToken token)
    {
        try
        {
            await Task.Delay(2000, token);
            if (!disposed && copiedTurnId == turnId)
            {
                copiedTurnId = null;
                await InvokeAsync(StateHasChanged);
            }
        }
        catch (OperationCanceledException) { }
    }

    async Task ScrollToBottom()
    {
        showScrollBottom = false;
        var module = await TryGetLoadedModuleAsync();
        if (module is not null)
            await module.InvokeVoidAsync("scrollToBottom", transcript);
    }

    [JSInvokable]
    public void SetScrollBottomVisible(bool visible)
    {
        if (showScrollBottom == visible) return;
        showScrollBottom = visible;
        StateHasChanged();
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
        return $" · {local:HH:mm}";
    }

    async Task<IJSObjectReference?> TryGetLoadedModuleAsync()
    {
        if (moduleTask is null) return null;
        try { return await moduleTask; }
        catch { return null; }
    }

    protected override async Task OnAfterRenderAsync(bool firstRender)
    {
        if (Context.Current is null)
        {
            if (panelInitialized)
            {
                panelInitialized = false;
                var loaded = await TryGetLoadedModuleAsync();
                if (loaded is not null)
                {
                    try { await loaded.InvokeVoidAsync("disposePanel", dialog); }
                    catch (JSDisconnectedException) { }
                }
            }
            return;
        }

        var composerInput = composer?.Input ?? default;
        var renameInput = sidebar?.RenameInput ?? default;

        var shouldClose = closeDialog;
        var shouldFocusLauncher = focusLauncher;
        var shouldInit = open && !panelInitialized;
        var shouldOpenDialog = open && openDialog;
        var shouldResetComposer = open && resetComposer;
        var shouldClearComposerDom = clearComposerDom;
        var shouldFocusComposer = open && focusComposer;
        var shouldFocusHeading = open && focusHeading;
        var shouldFocusRename = open && focusRenameInput;
        var shouldScroll = open && scroll;
        var targetScrollBefore = scrollBefore;

        if (!shouldClose && !shouldFocusLauncher && !shouldInit && !shouldOpenDialog &&
            !shouldResetComposer && !shouldFocusComposer && !shouldFocusHeading && !shouldFocusRename && !shouldScroll)
            return;

        if (shouldClose)
        {
            closeDialog = false;
            focusLauncher = false;
        }
        if (shouldInit) panelInitialized = true;
        if (shouldOpenDialog) openDialog = false;
        if (shouldResetComposer)
        {
            resetComposer = false;
            clearComposerDom = false;
        }
        if (shouldFocusComposer) focusComposer = false;
        if (shouldFocusHeading) focusHeading = false;
        if (shouldFocusRename) focusRenameInput = false;
        if (shouldScroll) scroll = false;

        try
        {
            var module = await GetModuleAsync();
            selfRef ??= DotNetObjectReference.Create(this);

            if (shouldClose)
            {
                await module.InvokeVoidAsync("setOpen", dialog, false);
                if (shouldFocusLauncher && !string.IsNullOrEmpty(Context.Launcher.Id))
                    await module.InvokeVoidAsync("focusElement", Context.Launcher, false);
            }

            if (!open || Context.Current is null) return;

            if (shouldInit)
            {
                var init = await module.InvokeAsync<PanelInitResult>("initPanel", dialog, selfRef);
                tzOffsetMinutes = init.TzOffsetMinutes;
                if (init.Mode is "compact" or "wide" or "fullscreen" && init.Mode != sizeMode)
                {
                    sizeMode = init.Mode;
                    if (sizeMode != "fullscreen") lastNonFullscreenMode = sizeMode;
                    StateHasChanged();
                }
                await module.InvokeVoidAsync("watchScroll", transcript, selfRef);
            }

            if (shouldOpenDialog)
                await module.InvokeVoidAsync("setOpen", dialog, true);

            if (shouldResetComposer && !string.IsNullOrEmpty(composerInput.Id))
                await module.InvokeVoidAsync("resetComposerHeight", composerInput, shouldClearComposerDom);

            if (shouldFocusComposer && !string.IsNullOrEmpty(composerInput.Id))
                await module.InvokeVoidAsync("focusElement", composerInput, false);
            else if (shouldFocusHeading)
                await module.InvokeVoidAsync("focusElement", heading, false);

            if (shouldFocusRename && !string.IsNullOrEmpty(renameInput.Id))
                await module.InvokeVoidAsync("focusElement", renameInput, true);

            if (shouldScroll)
                await module.InvokeVoidAsync("showTurn", transcript, targetScrollBefore);
        }
        catch (JSDisconnectedException) { }
    }

    public async ValueTask DisposeAsync()
    {
        Context.Changed -= ContextChanged;
        disposed = true;
        sendCts?.Cancel();
        sendCts?.Dispose();
        historyCts?.Cancel();
        historyCts?.Dispose();
        noticeCts?.Cancel();
        noticeCts?.Dispose();
        copyBadgeCts?.Cancel();
        copyBadgeCts?.Dispose();
        lifetime.Cancel();
        lifetime.Dispose();
        try
        {
            var module = await TryGetLoadedModuleAsync();
            if (module is not null)
            {
                await module.InvokeVoidAsync("disposePanel", dialog);
                await module.DisposeAsync();
            }
        }
        catch (JSDisconnectedException) { }
        selfRef?.Dispose();
    }
}
