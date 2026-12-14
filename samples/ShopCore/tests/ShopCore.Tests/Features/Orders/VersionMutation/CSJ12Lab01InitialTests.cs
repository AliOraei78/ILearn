using System;
using System.Collections.Generic;
using ShopCore.Api.Features.Orders.VersionMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VersionMutation;

public sealed class CSJ12Lab01InitialTests
{
    [Fact]
    public void RemovingDuringForeachIncrementsVersionAndThrows()
    {
        var lines = new List<OrderLine> { new("A", true), new("B", false), new("C", true) };
        Assert.Throws<InvalidOperationException>(() => OrderLineCleaner.RemoveCancelled(lines));
    }
}
