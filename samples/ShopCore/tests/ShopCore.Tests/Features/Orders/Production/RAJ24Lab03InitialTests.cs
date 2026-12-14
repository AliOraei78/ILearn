using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab03InitialTests
{
    [Fact]
    public void PerItemFetcherTriggersSixRoundTripsForSixIds()
    {
        var loader = new UserBatchDataLoader(ids => ids.ToDictionary(id => id, id => $"User-{id}"));
        var users = loader.LoadMany([1, 2, 1, 3, 2, 4]);

        Assert.Equal(6, loader.BatchRoundTrips);
        Assert.Equal("User-3", users[3]);
    }
}
