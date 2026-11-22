using ILearn.Application.Accounts;
using ILearn.Components.Learning;
using ILearn.Domain.Accounts;
using ILearn.Domain.Progress;
using ILearn.Domain.Reviewing;
using ILearn.Presentation;
using Microsoft.AspNetCore.Components;
using Microsoft.Extensions.Logging.Abstractions;

namespace ILearn.Tests;

public sealed class AnswerWorkspaceTests
{
    [Fact]
    public async Task NavigationFlushesEditsArrivingDuringAnOlderSave()
    {
        var repository = new Repository();
        var workspace = new Workspace(repository);
        var firstWrite = HoldNextSave(repository);

        var first = workspace.Edit("first");
        var navigating = workspace.Navigate();
        var second = workspace.Edit("latest");
        var secondWrite = HoldNextSave(repository);
        firstWrite.SetResult();
        await first;

        Assert.True(workspace.Dirty);
        Assert.Equal("در حال ذخیرهٔ پاسخ…", workspace.Status);
        Assert.False(navigating.IsCompleted);
        secondWrite.SetResult();
        await Task.WhenAll(navigating, second);

        Assert.Equal(new[] { "first", "latest" }, repository.SavedDrafts);
        Assert.False(workspace.Dirty);
        Assert.EndsWith("/study", workspace.Url);
    }

    [Fact]
    public async Task SaveFailureBlocksNavigationAndLeavesDraftAvailableForRetry()
    {
        var repository = new Repository();
        var workspace = new Workspace(repository);
        repository.NextSave = () => Task.FromException(new IOException());
        await workspace.Edit("keep this");
        repository.NextSave = () => Task.FromException(new IOException());
        await workspace.Navigate();

        Assert.True(workspace.Dirty);
        Assert.NotNull(workspace.Error);
        Assert.Equal("keep this", workspace.Answer.Draft);
        Assert.EndsWith("/interview", workspace.Url);

        await workspace.Navigate();

        Assert.Equal("keep this", Assert.Single(repository.SavedDrafts));
        Assert.False(workspace.Dirty);
        Assert.Null(workspace.Error);
        Assert.EndsWith("/study", workspace.Url);
    }

    [Fact]
    public async Task ExpiredSessionKeepsUnsavedDraftAndStopsWrites()
    {
        var repository = new Repository { NextSave = () => Task.FromException(new UnauthorizedAccessException()) };
        var workspace = new Workspace(repository);
        await workspace.Edit("copy this");
        await workspace.Edit("blocked");
        await workspace.Navigate();
        await workspace.DisposeAsync();

        Assert.True(workspace.Expired);
        Assert.True(workspace.Dirty);
        Assert.Equal("copy this", workspace.Answer.Draft);
        Assert.Empty(repository.SavedDrafts);
        Assert.EndsWith("/interview", workspace.Url);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task StaleReviewCannotOverwriteNewDraftOrFinishTheCurrentReview(bool staleSucceeded)
    {
        var repository = new Repository();
        var workspace = new Workspace(repository);
        var stale = new TaskCompletionSource<Review>(TaskCreationOptions.RunContinuationsAsynchronously);
        var current = new TaskCompletionSource<Review>(TaskCreationOptions.RunContinuationsAsynchronously);
        await workspace.Edit("first");
        var firstReview = workspace.Review((_, _) => stale.Task);
        await workspace.Edit("latest");
        var secondReview = workspace.Review((_, _) => current.Task);

        if (staleSucceeded) stale.SetResult(new Review(100, "stale", [], ""));
        else stale.SetException(new IOException());
        await firstReview;

        Assert.True(workspace.Reviewing);
        Assert.False(workspace.Answer.Complete);
        Assert.Empty(workspace.Answer.Feedback);

        current.SetResult(new Review(100, "current", [], ""));
        await secondReview;

        Assert.False(workspace.Reviewing);
        Assert.True(workspace.Answer.Complete);
        Assert.Contains("current", workspace.Answer.Feedback);
        Assert.False(workspace.Dirty);
    }

    static TaskCompletionSource HoldNextSave(Repository repository)
    {
        var completion = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        repository.NextSave = () => completion.Task;
        return completion;
    }

    sealed class Workspace : AnswerWorkspace
    {
        public Workspace(Repository repository)
        {
            Store = new(repository, new CurrentPlayer());
            Experience = new() { LocalProfile = true };
            Navigation = new TestNavigation();
            Logger = NullLogger<AnswerWorkspace>.Instance;
            progress = new();
        }

        protected override Entry? entry => GetEntry("answer");
        protected override string LoadError => "load failed";
        protected override string AnswerLabel => "پاسخ";
        public bool Dirty => HasUnsavedChanges;
        public bool Expired => sessionExpired;
        public bool Reviewing => busy;
        public Entry Answer => entry!;
        public string Status => saveStatus;
        public string? Error => error;
        public string Url => Navigation.Uri;
        public Task Edit(string value) => DraftChanged(new() { Value = value });
        public Task Navigate() => Go("/study");
        public Task Review(Func<string, CancellationToken, Task<Review>> request) => ReviewAnswer(request);
    }

    sealed class TestNavigation : NavigationManager
    {
        public TestNavigation() => Initialize("https://example.test/", "https://example.test/interview");
        protected override void NavigateToCore(string uri, bool forceLoad) => Uri = ToAbsoluteUri(uri).AbsoluteUri;
    }

    sealed class CurrentPlayer : ICurrentPlayer
    {
        public Task<SessionIdentity> Get() => Task.FromResult(new SessionIdentity(Guid.Empty, Guid.Empty, ""));
    }

    sealed class Repository : IPlayerRepository
    {
        public Func<Task>? NextSave { get; set; }
        public List<string> SavedDrafts { get; } = [];

        public async Task Save(Guid owner, Progress progress)
        {
            var snapshot = progress.Entries["answer"].Draft;
            var pending = NextSave;
            NextSave = null;
            if (pending is not null) await pending();
            SavedDrafts.Add(snapshot);
        }

        public Task<Player> Profile(Guid owner) => throw new NotSupportedException();
        public Task Avatar(Guid owner, string avatar) => throw new NotSupportedException();
        public Task<Progress> Load(Guid owner) => throw new NotSupportedException();
    }
}
