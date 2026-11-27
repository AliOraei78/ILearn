namespace ILearn.Application.Reviewing;

public sealed record TutorContext(string Topic, string Prompt = "", string Code = "");
public sealed record TutorThread(Guid Id, string Title, string Topic, DateTimeOffset CreatedAt, DateTimeOffset UpdatedAt, int TurnCount);
public sealed record TutorTurn(long Id, string Topic, string Question, string Answer, Guid ThreadId = default, DateTimeOffset CreatedAt = default);
public sealed record TutorHistory(IReadOnlyList<TutorTurn> Turns, bool HasOlder, Guid? ThreadId = null);
public sealed record TutorAskResult(TutorThread Thread, TutorTurn Turn);

public interface ITutorModel
{
    Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct);
}

public interface ITutorChatStore
{
    Task<IReadOnlyList<TutorThread>> ListThreads(Guid owner, int limit, CancellationToken ct);
    Task<TutorThread?> GetThread(Guid owner, Guid threadId, CancellationToken ct);
    Task<TutorThread> CreateThread(Guid owner, string title, string topic, CancellationToken ct);
    Task<bool> RenameThread(Guid owner, Guid threadId, string title, CancellationToken ct);
    Task<bool> DeleteThread(Guid owner, Guid threadId, CancellationToken ct);
    Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, Guid threadId, long? before, int count, CancellationToken ct);
    Task<(long Id, DateTimeOffset CreatedAt)> Append(Guid owner, Guid threadId, string topic, string question, string answer, CancellationToken ct);
}

public sealed class TutorChat(Accounts.ICurrentPlayer current, ITutorChatStore store, ITutorModel model)
{
    public const int MaxQuestionLength = 4000;
    public const int MaxTitleLength = 80;
    const int PageSize = 20;
    const int MaxThreads = 100;

    public async Task<IReadOnlyList<TutorThread>> Threads(CancellationToken ct)
    {
        var owner = (await current.Get()).PlayerId;
        return await store.ListThreads(owner, MaxThreads, ct);
    }

    public async Task<TutorHistory> History(Guid threadId, long? before, CancellationToken ct)
    {
        var owner = (await current.Get()).PlayerId;
        var thread = await store.GetThread(owner, threadId, ct) ?? throw new UnauthorizedAccessException();
        var newest = await store.ReadNewest(owner, thread.Id, before, PageSize + 1, ct);
        return new(newest.Take(PageSize).Reverse().ToArray(), newest.Count > PageSize, thread.Id);
    }

    public async Task<TutorAskResult> Ask(Guid? threadId, TutorContext context, string question, CancellationToken ct)
    {
        question = question.Trim();
        if (question.Length is 0 or > MaxQuestionLength || question.Contains('\0'))
            throw new ArgumentException("متن سؤال معتبر نیست.", nameof(question));

        var owner = (await current.Get()).PlayerId;
        TutorThread? existingThread = null;
        IReadOnlyList<TutorTurn> recent = [];
        if (threadId is { } existingId)
        {
            existingThread = await store.GetThread(owner, existingId, ct) ?? throw new UnauthorizedAccessException();
            recent = await store.ReadNewest(owner, existingId, null, 4, ct);
        }

        var answer = await model.Reply(context, question, recent.Reverse().ToArray(), ct);
        if ((await current.Get()).PlayerId != owner) throw new UnauthorizedAccessException();

        var targetThread = existingThread ?? await store.CreateThread(owner, SummarizeTitle(question, context.Topic), context.Topic, ct);
        var (id, createdAt) = await store.Append(owner, targetThread.Id, context.Topic, question, answer, ct);
        return new(
            targetThread with { UpdatedAt = createdAt, TurnCount = targetThread.TurnCount + 1 },
            new(id, context.Topic, question, answer, targetThread.Id, createdAt));
    }

    public async Task<bool> Rename(Guid threadId, string title, CancellationToken ct)
    {
        title = NormalizeText(title);
        if (title.Length is 0 or > MaxTitleLength || title.Contains('\0'))
            throw new ArgumentException("عنوان گفت‌وگو معتبر نیست.", nameof(title));
        var owner = (await current.Get()).PlayerId;
        return await store.RenameThread(owner, threadId, title, ct);
    }

    public async Task<bool> Delete(Guid threadId, CancellationToken ct)
    {
        var owner = (await current.Get()).PlayerId;
        return await store.DeleteThread(owner, threadId, ct);
    }

    static string SummarizeTitle(string question, string fallbackTopic)
    {
        var clean = NormalizeText(question);
        if (clean.Length == 0) clean = NormalizeText(fallbackTopic);
        if (clean.Length == 0) return "گفت‌وگوی جدید";
        return Clip(clean, 60);
    }

    static string NormalizeText(string text) =>
        string.Join(' ', text.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));

    static string Clip(string text, int maxLength)
    {
        if (text.Length <= maxLength) return text;
        var cut = maxLength - 1;
        if (cut > 0 && char.IsHighSurrogate(text[cut - 1])) cut--;
        return text[..cut].TrimEnd() + "…";
    }
}
