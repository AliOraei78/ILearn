using System.Collections.Concurrent;
using ShopCore.Api.Features.Orders.StaticLambda;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticLambda;

public sealed class CSJ11Lab02InitialTests
{
    [Fact]
    public void CapturingLambdaAllocatesClosureObjectEvenOnCacheHit()
    {
        var cache = new ConcurrentDictionary<int, string> { [42] = "ORD-42" };
        _ = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");

        var (_, alloc) = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");
        Assert.True(alloc > 0, $"Expected >0 closure allocation on cache hit, got {alloc}");
    }
}
