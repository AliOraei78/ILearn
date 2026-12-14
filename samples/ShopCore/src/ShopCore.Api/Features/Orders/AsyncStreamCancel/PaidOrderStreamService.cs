using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncStreamCancel;

public sealed class AsyncAuditScope : IAsyncDisposable
{
    public bool AsyncDisposed { get; private set; }
    public ValueTask DisposeAsync()
    {
        AsyncDisposed = true;
        return ValueTask.CompletedTask;
    }
}

public static class PaidOrderStreamService
{
    public static async IAsyncEnumerable<long> StreamPaidOrderIdsAsync(
        IReadOnlyList<long> ids,
        CancellationToken ct = default)
    {
        await using var audit = new AsyncAuditScope();
        foreach (long id in ids)
        {
            ct.ThrowIfCancellationRequested();
            await Task.Yield();
            yield return id;
        }
    }
}
