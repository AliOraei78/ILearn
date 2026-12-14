using Microsoft.JSInterop;

namespace ILearn.Features.Tutor;

public partial class TutorChatPanel
{
    Task<IJSObjectReference> GetModuleAsync() =>
        moduleTask ??= JS.InvokeAsync<IJSObjectReference>("import", "./_content/ILearn.Presentation/tutor-chat.js?v=3").AsTask();

    async Task<IJSObjectReference?> TryGetLoadedModuleAsync()
    {
        if (moduleTask is null) return null;
        try { return await moduleTask; }
        catch { return null; }
    }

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
