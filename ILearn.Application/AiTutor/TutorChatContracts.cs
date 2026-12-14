namespace ILearn.Application.AiTutor;

public sealed record TutorContext(string Topic, string Prompt = "", string Code = "");

public sealed record TutorTurn(long Id, string Topic, string Question, string Answer, Guid ThreadId = default, DateTimeOffset CreatedAt = default);

public sealed record TutorThread(Guid Id, string Title, string Topic, DateTimeOffset CreatedAt, DateTimeOffset UpdatedAt, int TurnCount);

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
