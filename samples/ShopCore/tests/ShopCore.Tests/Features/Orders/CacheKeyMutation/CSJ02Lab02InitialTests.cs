using ShopCore.Api.Features.Orders.CacheKeyMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CacheKeyMutation;

public sealed class CSJ02Lab02InitialTests
{
    [Fact]
    public void MutatingKeyPropertyInsideDictionaryOrphansEntry()
    {
        var (found, count) = OrderCacheService.ReproduceLookup();
        Assert.False(found);
        Assert.Equal(1, count);
    }
}
