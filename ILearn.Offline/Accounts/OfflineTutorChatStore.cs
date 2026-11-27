using Microsoft.JSInterop;

namespace ILearn.Offline.Accounts;

public sealed class OfflineTutorChatStore(IJSRuntime js) : ITutorChatStore
{
    sealed record AppendedTurn(long Id, DateTimeOffset CreatedAt);

    public async Task<IReadOnlyList<TutorThread>> ListThreads(Guid owner, int limit, CancellationToken ct)
        => await js.InvokeAsync<TutorThread[]>("ilearnOffline.listChatThreads", ct, limit);

    public async Task<TutorThread?> GetThread(Guid owner, Guid threadId, CancellationToken ct)
        => await js.InvokeAsync<TutorThread?>("ilearnOffline.getChatThread", ct, threadId);

    public async Task<TutorThread> CreateThread(Guid owner, string title, string topic, CancellationToken ct)
        => await js.InvokeAsync<TutorThread>("ilearnOffline.createChatThread", ct, Guid.NewGuid(), title, topic);

    public async Task<bool> RenameThread(Guid owner, Guid threadId, string title, CancellationToken ct)
        => await js.InvokeAsync<bool>("ilearnOffline.renameChatThread", ct, threadId, title);

    public async Task<bool> DeleteThread(Guid owner, Guid threadId, CancellationToken ct)
        => await js.InvokeAsync<bool>("ilearnOffline.deleteChatThread", ct, threadId);

    public async Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, Guid threadId, long? before, int count, CancellationToken ct)
        => await js.InvokeAsync<TutorTurn[]>("ilearnOffline.readThreadTurns", ct, threadId, before, count);

    public async Task<(long Id, DateTimeOffset CreatedAt)> Append(Guid owner, Guid threadId, string topic, string question, string answer, CancellationToken ct)
    {
        var result = await js.InvokeAsync<AppendedTurn>("ilearnOffline.appendThreadTurn", ct, threadId, topic, question, answer);
        return (result.Id, result.CreatedAt);
    }
}
