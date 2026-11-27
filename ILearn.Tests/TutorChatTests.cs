using ILearn.Application.Accounts;
using ILearn.Application.Reviewing;
using ILearn.Presentation;

namespace ILearn.Tests;

public sealed class TutorChatTests
{
    sealed class FakePlayer(Guid id) : ICurrentPlayer
    {
        public Guid Id { get; set; } = id;
        public bool Revoked { get; set; }
        public Task<SessionIdentity> Get() => Revoked
            ? throw new UnauthorizedAccessException()
            : Task.FromResult(new SessionIdentity(Id, Id, "stamp"));
    }

    sealed class FakeModel : ITutorModel
    {
        public List<IReadOnlyList<TutorTurn>> RecordedRecent { get; } = [];
        public string NextReply { get; set; } = "پاسخ آزمایشی مربی";

        public Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct)
        {
            RecordedRecent.Add(recent);
            return Task.FromResult(NextReply);
        }
    }

    sealed class InMemoryStore : ITutorChatStore
    {
        readonly List<(Guid Owner, TutorThread Thread)> threads = [];
        readonly List<(Guid Owner, TutorTurn Turn)> turns = [];
        long nextTurnId = 1;

        public Task<IReadOnlyList<TutorThread>> ListThreads(Guid owner, int limit, CancellationToken ct) =>
            Task.FromResult<IReadOnlyList<TutorThread>>(threads
                .Where(row => row.Owner == owner)
                .Select(row => row.Thread)
                .OrderByDescending(t => t.UpdatedAt)
                .Take(limit)
                .ToArray());

        public Task<TutorThread?> GetThread(Guid owner, Guid threadId, CancellationToken ct)
        {
            var match = threads.FirstOrDefault(row => row.Owner == owner && row.Thread.Id == threadId);
            return Task.FromResult<TutorThread?>(match.Owner == owner ? match.Thread : null);
        }

        public Task<TutorThread> CreateThread(Guid owner, string title, string topic, CancellationToken ct)
        {
            var now = DateTimeOffset.UtcNow;
            var thread = new TutorThread(Guid.NewGuid(), title, topic, now, now, 0);
            threads.Add((owner, thread));
            return Task.FromResult(thread);
        }

        public Task<bool> RenameThread(Guid owner, Guid threadId, string title, CancellationToken ct)
        {
            var index = threads.FindIndex(row => row.Owner == owner && row.Thread.Id == threadId);
            if (index < 0) return Task.FromResult(false);
            threads[index] = (owner, threads[index].Thread with { Title = title });
            return Task.FromResult(true);
        }

        public Task<bool> DeleteThread(Guid owner, Guid threadId, CancellationToken ct)
        {
            var removed = threads.RemoveAll(row => row.Owner == owner && row.Thread.Id == threadId);
            if (removed == 0) return Task.FromResult(false);
            turns.RemoveAll(row => row.Owner == owner && row.Turn.ThreadId == threadId);
            return Task.FromResult(true);
        }

        public Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, Guid threadId, long? before, int count, CancellationToken ct) =>
            Task.FromResult<IReadOnlyList<TutorTurn>>(turns
                .Where(row => row.Owner == owner && row.Turn.ThreadId == threadId && (before is null || row.Turn.Id < before))
                .OrderByDescending(row => row.Turn.Id)
                .Take(count)
                .Select(row => row.Turn)
                .ToArray());

        public Task<(long Id, DateTimeOffset CreatedAt)> Append(Guid owner, Guid threadId, string topic, string question, string answer, CancellationToken ct)
        {
            var index = threads.FindIndex(row => row.Owner == owner && row.Thread.Id == threadId);
            if (index < 0) throw new UnauthorizedAccessException();
            var now = DateTimeOffset.UtcNow;
            var id = nextTurnId++;
            turns.Add((owner, new(id, topic, question, answer, threadId, now)));
            var old = threads[index].Thread;
            threads[index] = (owner, old with { UpdatedAt = now, TurnCount = old.TurnCount + 1 });
            return Task.FromResult((id, now));
        }
    }

    [Fact]
    public async Task ThreadsAreCreatedLazilyAndContextIsStrictlyIsolatedBetweenThreadsAndPlayers()
    {
        var store = new InMemoryStore();
        var model = new FakeModel();
        var firstId = Guid.NewGuid();
        var secondId = Guid.NewGuid();
        var current = new FakePlayer(firstId);
        var chat = new TutorChat(current, store, model);

        var firstResult = await chat.Ask(null, new("C# · async"), "  فرق Task  و   ValueTask چیه؟ ", default);
        Assert.Equal("فرق Task و ValueTask چیه؟", firstResult.Thread.Title);
        Assert.Empty(model.RecordedRecent[0]);

        var longQuestion = new string('ب', 90);
        var secondResult = await chat.Ask(null, new("PostgreSQL · ایندکس"), longQuestion, default);
        Assert.NotEqual(firstResult.Thread.Id, secondResult.Thread.Id);
        Assert.Equal(60, secondResult.Thread.Title.Length);
        Assert.EndsWith("…", secondResult.Thread.Title);
        Assert.Empty(model.RecordedRecent[1]);

        await chat.Ask(firstResult.Thread.Id, new("C# · async"), "مثال می‌زنی؟", default);
        var recentForThread1 = Assert.Single(model.RecordedRecent[2]);
        Assert.Equal(firstResult.Turn.Id, recentForThread1.Id);
        Assert.DoesNotContain(model.RecordedRecent[2], t => t.ThreadId == secondResult.Thread.Id);

        Assert.True(await chat.Rename(firstResult.Thread.Id, "  بحث async  ", default));
        Assert.Equal("بحث async", (await chat.Threads(default)).Single(t => t.Id == firstResult.Thread.Id).Title);
        await Assert.ThrowsAsync<ArgumentException>(() => chat.Rename(firstResult.Thread.Id, "   ", default));
        await Assert.ThrowsAsync<ArgumentException>(() => chat.Rename(firstResult.Thread.Id, new string('س', 81), default));

        current.Id = secondId;
        var modelCallsBefore = model.RecordedRecent.Count;
        await Assert.ThrowsAsync<UnauthorizedAccessException>(() =>
            chat.Ask(firstResult.Thread.Id, new("C#"), "سؤال غیرمجاز", default));
        Assert.Equal(modelCallsBefore, model.RecordedRecent.Count);
        await Assert.ThrowsAsync<UnauthorizedAccessException>(() =>
            chat.History(firstResult.Thread.Id, null, default));
        Assert.False(await chat.Delete(firstResult.Thread.Id, default));

        current.Id = firstId;
        Assert.True(await chat.Delete(secondResult.Thread.Id, default));
        Assert.Single(await chat.Threads(default));
    }

    [Fact]
    public void TutorContextStateTracksOpenMinimizeSendingAndUnreadReply()
    {
        var state = new TutorContextState();
        var source = new object();
        var events = 0;
        state.Changed += () => events++;

        state.Set(source, new TutorContext("C# · Async"));
        Assert.NotNull(state.Current);
        Assert.False(state.IsOpen);
        Assert.False(state.IsMinimized);
        Assert.Equal(1, events);

        state.Toggle(default);
        Assert.True(state.IsOpen);
        Assert.False(state.IsMinimized);

        state.SetSending(true);
        Assert.True(state.IsSending);

        // Reply arriving while panel is open does not mark unread.
        state.MarkUnreadReply();
        Assert.False(state.HasUnreadReply);

        state.Minimize();
        Assert.False(state.IsOpen);
        Assert.True(state.IsMinimized);
        Assert.True(state.IsSending);

        // Reply arriving while minimized marks unread until restored or closed.
        state.SetSending(false);
        state.MarkUnreadReply();
        Assert.True(state.HasUnreadReply);

        state.Restore();
        Assert.True(state.IsOpen);
        Assert.False(state.IsMinimized);
        Assert.False(state.HasUnreadReply);

        state.Minimize();
        state.MarkUnreadReply();
        Assert.True(state.HasUnreadReply);
        state.Close();
        Assert.False(state.IsOpen);
        Assert.False(state.IsMinimized);
        Assert.False(state.HasUnreadReply);

        state.SetSending(true);
        state.Clear(source);
        Assert.Null(state.Current);
        Assert.False(state.IsSending);
        Assert.False(state.HasUnreadReply);
    }
}
