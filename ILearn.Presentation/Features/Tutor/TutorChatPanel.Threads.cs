using Microsoft.JSInterop;

namespace ILearn.Features.Tutor;

public partial class TutorChatPanel
{
    void CancelInlineActions()
    {
        renamingThreadId = null;
        deletingThreadId = null;
        renameDraft = "";
    }

    void ToggleHistory() => historyOpen = !historyOpen;

    void ClearThreadSearch() => threadSearch = "";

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
}
