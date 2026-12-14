using System;
using ShopCore.Api.Features.Orders.RethrowStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RethrowStack;

public sealed class CSJ09Lab01InitialTests
{
    [Fact]
    public void ThrowExStripsOriginalThrowingMethodFromStackTrace()
    {
        var ex = Assert.Throws<InvalidOperationException>(() => OrderRethrowService.Run());
        Assert.DoesNotContain("InnerInventoryCheck", ex.StackTrace ?? "");
    }
}
