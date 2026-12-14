using System;
using ShopCore.Api.Features.Orders.TimeTesting;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TimeTesting;

public sealed class CSJ04Lab03InitialTests
{
    [Fact]
    public void StaticUtcNowCannotBeControlledOrFastForwardedInTests()
    {
        var svc = new CartExpiryService();
        var futureExpiry = DateTimeOffset.UtcNow.AddMinutes(30);
        Assert.False(svc.IsExpired(futureExpiry));
        Assert.Empty(typeof(CartExpiryService).GetConstructors().SelectMany(c => c.GetParameters()));
    }
}
