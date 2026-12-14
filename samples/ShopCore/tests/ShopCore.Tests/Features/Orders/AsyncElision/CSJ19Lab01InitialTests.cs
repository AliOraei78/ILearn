using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncElision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncElision;

public sealed class CSJ19Lab01InitialTests
{
    [Fact]
    public async Task ElidingAwaitInsideUsingDisposesResourcePrematurely()
    {
        var res = new TrackableStreamResource();
        await Assert.ThrowsAsync<ObjectDisposedException>(() => OrderPayloadLoader.LoadPayloadAsync(res));
        Assert.True(res.Disposed);
    }
}
