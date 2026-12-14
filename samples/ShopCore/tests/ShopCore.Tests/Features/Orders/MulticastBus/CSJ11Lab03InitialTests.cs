using System;
using ShopCore.Api.Features.Orders.MulticastBus;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MulticastBus;

public sealed class CSJ11Lab03InitialTests
{
    [Fact]
    public void DirectEventInvokeAbortsRemainingSubscribersWhenFirstThrows()
    {
        bool secondCalled = false;
        var bus = new OrderEventBus();
        bus.OrderPlaced += _ => throw new InvalidOperationException("SMTP down");
        bus.OrderPlaced += _ => secondCalled = true;

        Assert.Throws<InvalidOperationException>(() => bus.Publish(101));
        Assert.False(secondCalled);
    }
}
