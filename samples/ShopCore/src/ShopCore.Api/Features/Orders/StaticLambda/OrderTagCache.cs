using System;
using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Orders.StaticLambda;

public static class OrderTagCache
{
    public static (string Value, long AllocatedBytes) GetOrCreateFormatted(
        ConcurrentDictionary<int, string> cache,
        int orderId,
        string prefix)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string val = cache.GetOrAdd(orderId, id => $"{prefix}-{id}");
        return (val, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
