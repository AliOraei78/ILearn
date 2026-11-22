using ILearn.Presentation;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Routing;
using Microsoft.AspNetCore.Components.Web;

namespace ILearn.Components.Learning;

public abstract class AnswerWorkspace : ComponentBase, IAsyncDisposable
{
    internal const int DraftLimit = 16000;

    [Inject] protected PlayerStore Store { get; set; } = null!;
    [Inject] protected IReviewer Reviewer { get; set; } = null!;
    [Inject] protected LearningUiOptions Experience { get; set; } = null!;
    [Inject] protected NavigationManager Navigation { get; set; } = null!;
    [Inject] protected ILogger<AnswerWorkspace> Logger { get; set; } = null!;

    protected Player? player;
    protected Progress? progress;
    protected string? error;
    protected bool busy, sessionExpired;
    protected string saveStatus = "";
    protected ElementReference errorNotice;
    protected abstract Entry? entry { get; }
    protected abstract string LoadError { get; }
    protected abstract string AnswerLabel { get; }
    protected bool HasUnsavedChanges => stateVersion != savedVersion;
    protected string LoginUrl => "/login?returnUrl=" + Uri.EscapeDataString(new Uri(Navigation.Uri).PathAndQuery);

    private readonly SemaphoreSlim saveGate = new(1, 1);
    private long stateVersion, savedVersion;
    private CancellationTokenSource? autosave, reviewCancellation;
    private bool disposing, focusError;

    protected Entry? GetEntry(string? key)
    {
        if (progress is null || key is null) return null;
        if (!progress.Entries.TryGetValue(key, out var value)) progress.Entries[key] = value = new();
        return value;
    }

    protected override Task OnInitializedAsync() => Load();

    private async Task Load()
    {
        try
        {
            player = await Store.Profile();
            progress = await Store.Load();
            RefreshSavedProgress();
            error = null;
        }
        catch (UnauthorizedAccessException) { RequireLogin(); }
        catch (Exception ex)
        {
            Logger.LogWarning(ex, "Could not load {Workspace} progress", GetType().Name);
            error = LoadError;
        }
    }

    // Pages can publish derived state only when the corresponding progress is loaded or saved.
    protected virtual void RefreshSavedProgress() { }

    protected async Task Reload()
    {
        await Load();
        await OnParametersSetAsync();
    }

    protected void MarkChanged() => stateVersion++;

    protected Task<bool> Save(bool announce = true) => Save(announce, CancellationToken.None);

    private async Task<bool> Save(bool announce, CancellationToken waiting)
    {
        await saveGate.WaitAsync(waiting);
        try
        {
            if (progress is null || sessionExpired) return false;
            if (!HasUnsavedChanges) return true;
            var version = stateVersion;
            await Store.Save(progress);
            savedVersion = version;
            error = null;
            if (!HasUnsavedChanges)
            {
                RefreshSavedProgress();
                saveStatus = announce ? "ذخیره شد" : "";
            }
            return true;
        }
        catch (UnauthorizedAccessException) { RequireLogin(); }
        catch (Exception ex)
        {
            Logger.LogWarning(ex, "Could not save {Workspace} progress", GetType().Name);
            error = "ذخیره نشد. نوشته‌ات در این صفحه باقی است. پیش از بستن صفحه، دوباره تلاش کن یا متن را کپی کن.";
            saveStatus = "";
        }
        finally { saveGate.Release(); }
        return false;
    }

    protected async Task DraftChanged(ChangeEventArgs e)
    {
        if (disposing || sessionExpired || entry is not { } target) return;
        CancelReview();
        var value = e.Value?.ToString() ?? "";
        target.Draft = value[..Math.Min(value.Length, DraftLimit)];
        target.Feedback = "";
        target.FeedbackError = false;
        MarkChanged();
        saveStatus = $"در حال ذخیرهٔ {AnswerLabel}…";
        autosave?.Cancel();
        autosave?.Dispose();
        autosave = new();
        var token = autosave.Token;
        try
        {
            await Task.Delay(Experience.AutosaveDelay, token);
            await Save(true, token);
        }
        catch (OperationCanceledException) when (token.IsCancellationRequested) { }
    }

    protected void CancelReview()
    {
        reviewCancellation?.Cancel();
        busy = false;
    }

    protected async Task SelfComplete()
    {
        if (!Experience.LocalProfile || disposing || busy || sessionExpired ||
            entry is not { } target || string.IsNullOrWhiteSpace(target.Draft)) return;
        LearningService.Complete(target);
        MarkChanged();
        await Save();
    }

    protected async Task ReviewAnswer(Func<string, CancellationToken, Task<Review>> request)
    {
        if (disposing || busy || sessionExpired || entry is not { } target || string.IsNullOrWhiteSpace(target.Draft)) return;
        var draft = target.Draft;
        busy = true;
        if (target.Feedback.Length > 0)
        {
            target.Feedback = "";
            MarkChanged();
        }
        autosave?.Cancel();
        using var cancellation = new CancellationTokenSource();
        reviewCancellation = cancellation;
        var token = cancellation.Token;
        try
        {
            if (!await Save() || !IsCurrent()) return;
            var result = await request(draft, token);
            if (!IsCurrent()) return;
            target.Feedback = result.Feedback;
            target.FeedbackError = target.NeedsReview = !result.sufficient;
            if (result.sufficient)
            {
                target.Complete = true;
                target.Source = result.Source;
            }
            MarkChanged();
            await Save();
        }
        catch (OperationCanceledException)
        {
            if (IsCurrent()) await RecordFailure($"زمان بررسی تمام شد. {AnswerLabel} محفوظ است. دوباره تلاش کن.");
        }
        catch (Exception ex)
        {
            if (IsCurrent())
            {
                Logger.LogWarning(ex, "Could not review {Workspace} answer", GetType().Name);
                await RecordFailure($"هوش مصنوعی در دسترس نیست یا پاسخ معتبر نداد. {AnswerLabel} محفوظ است. دوباره بررسی کن.");
            }
        }
        finally
        {
            if (reviewCancellation == cancellation)
            {
                reviewCancellation = null;
                busy = false;
            }
        }

        bool IsCurrent() => !token.IsCancellationRequested && ReferenceEquals(entry, target) && target.Draft == draft;

        async Task RecordFailure(string message)
        {
            target.Feedback = message;
            target.FeedbackError = true;
            MarkChanged();
            await Save();
        }
    }

    private void RequireLogin()
    {
        sessionExpired = true;
        focusError = true;
        CancelReview();
        error = "نشست حسابت پایان یافته است. پیش از ورود دوباره، پاسخ ذخیره‌نشده را کپی کن.";
    }

    protected override async Task OnAfterRenderAsync(bool firstRender)
    {
        if (focusError)
        {
            focusError = false;
            await errorNotice.FocusAsync();
        }
    }

    protected async Task Go(string url)
    {
        if (await FlushDraft()) Navigation.NavigateTo(url);
    }

    protected async Task BeforeInternalNavigation(LocationChangingContext context)
    {
        if (!await FlushDraft(allowExpiredSession: true)) context.PreventNavigation();
    }

    private async Task<bool> FlushDraft(bool allowExpiredSession = false)
    {
        CancelReview();
        autosave?.Cancel();
        if (sessionExpired) return allowExpiredSession || !HasUnsavedChanges;
        // Edits can arrive while a write is in flight. Navigation must flush the newest version.
        while (HasUnsavedChanges)
            if (!await Save(false)) return false;
        return true;
    }

    public async ValueTask DisposeAsync()
    {
        disposing = true;
        await FlushDraft();
        autosave?.Dispose();
    }
}
