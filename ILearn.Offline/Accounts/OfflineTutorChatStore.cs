using Microsoft.JSInterop;

namespace ILearn.Offline.Accounts;

public sealed class OfflineTutorChatStore(IJSRuntime js) : ITutorChatStore
{
    public async Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, long? before, int count, CancellationToken ct)
        => await js.InvokeAsync<TutorTurn[]>("ilearnOffline.readChat", ct, before, count);

    public async Task<long> Append(Guid owner, string topic, string question, string answer, CancellationToken ct)
        => await js.InvokeAsync<long>("ilearnOffline.appendChat", ct, topic, question, answer);
}
