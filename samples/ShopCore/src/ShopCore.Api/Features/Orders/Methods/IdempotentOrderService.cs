using System.Threading;

namespace ShopCore.Api.Features.Orders.Methods;

public sealed record IdempotencyReceipt(int StatusCode, string PayloadHash, long OrderId);

public sealed class IdempotentOrderService
{
    private long _nextId;

    public IdempotencyReceipt SubmitOrder(string idempotencyKey, string canonicalBody)
    {
        long id = Interlocked.Increment(ref _nextId);
        return new IdempotencyReceipt(201, $"{idempotencyKey}:{canonicalBody}", id);
    }

    public int CreatedCount => (int)Volatile.Read(ref _nextId);
}
