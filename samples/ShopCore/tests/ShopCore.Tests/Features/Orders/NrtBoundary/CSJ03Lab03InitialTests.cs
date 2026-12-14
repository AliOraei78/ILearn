using System;
using ShopCore.Api.Features.Orders.NrtBoundary;
using Xunit;

namespace ShopCore.Tests.Features.Orders.NrtBoundary;

public sealed class CSJ03Lab03InitialTests
{
    [Fact]
    public void NullForgivingOperatorMasksWarningAndThrowsAtRuntime()
    {
        var payload = new CouponPayload(null);
        Assert.Throws<NullReferenceException>(() => CouponPayloadGuard.NormalizeCode(payload));
    }
}
