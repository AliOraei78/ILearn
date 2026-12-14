using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab01InitialTests
{
    [Fact]
    public async Task PodWithoutSharedL2DoesNotSeeUpdatesWrittenOnOtherPod()
    {
        var sharedL2 = new InMemorySharedRedisCache();
        await using var podA = ClusterAwarePriceService.BuildPod(sharedL2);
        await using var podB = ClusterAwarePriceService.BuildPod(sharedL2);

        var svcA = podA.GetRequiredService<ClusterAwarePriceService>();
        var svcB = podB.GetRequiredService<ClusterAwarePriceService>();

        await svcA.UpdateAndInvalidateAsync(1, "250");
        string priceOnB = await svcB.GetOrReadAsync(1, _ => ValueTask.FromResult("STALE"));
        Assert.Equal("STALE", priceOnB);
    }
}
