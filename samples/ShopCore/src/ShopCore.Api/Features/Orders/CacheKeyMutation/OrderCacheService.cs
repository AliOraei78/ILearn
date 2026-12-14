using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.CacheKeyMutation;

public sealed class OrderCacheKey
{
    public string Code { get; set; } = "";
    public override bool Equals(object? obj) => obj is OrderCacheKey other && Code == other.Code;
    public override int GetHashCode() => Code.GetHashCode(StringComparison.Ordinal);
}

public static class OrderCacheService
{
    public static (bool FoundAfterMutate, int Count) ReproduceLookup()
    {
        var map = new Dictionary<OrderCacheKey, decimal>();
        var k = new OrderCacheKey { Code = "ORD-1" };
        map[k] = 500m;
        k.Code = "ORD-2";
        return (map.ContainsKey(k), map.Count);
    }
}
