namespace ILearn.Application.Reviewing;

public sealed record TutorContext(string Topic, string Prompt = "", string Code = "");
public sealed record TutorTurn(long Id, string Topic, string Question, string Answer);
public sealed record TutorHistory(IReadOnlyList<TutorTurn> Turns, bool HasOlder);

public interface ITutorModel
{
    Task<string> Reply(TutorContext context, string question, IReadOnlyList<TutorTurn> recent, CancellationToken ct);
}

public interface ITutorChatStore
{
    Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, long? before, int count, CancellationToken ct);
    Task<long> Append(Guid owner, string topic, string question, string answer, CancellationToken ct);
}

public sealed class TutorChat(Accounts.ICurrentPlayer current, ITutorChatStore store, ITutorModel model)
{
    public const int MaxQuestionLength = 4000;
    const int PageSize = 20;

    public async Task<TutorHistory> History(long? before, CancellationToken ct)
    {
        var owner = (await current.Get()).PlayerId;
        var newest = await store.ReadNewest(owner, before, PageSize + 1, ct);
        return new(newest.Take(PageSize).Reverse().ToArray(), newest.Count > PageSize);
    }

    public async Task<TutorTurn> Ask(TutorContext context, string question, CancellationToken ct)
    {
        question = question.Trim();
        if (question.Length is 0 or > MaxQuestionLength || question.Contains('\0'))
            throw new ArgumentException("متن سؤال معتبر نیست.", nameof(question));

        var owner = (await current.Get()).PlayerId;
        var recent = await store.ReadNewest(owner, null, 4, ct);
        var answer = await model.Reply(context, question, recent.Reverse().ToArray(), ct);
        if ((await current.Get()).PlayerId != owner) throw new UnauthorizedAccessException();
        var id = await store.Append(owner, context.Topic, question, answer, ct);
        return new(id, context.Topic, question, answer);
    }
}
