using ShopCore.Api.Features.Orders.ReflectionCache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ReflectionCache;

public sealed class CSJ15Lab04InitialTests
{
    private sealed record OrderSampleDto(int OrderId, string Status);

    [Fact]
    public void UncachedReflectionCreatesDistinctArraysOnEveryCall()
    {
        string[] first = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));
        string[] second = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));

        Assert.NotSame(first, second);
        Assert.Equal(["OrderId", "Status"], first);
    }
}
