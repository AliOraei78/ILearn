using System;
using ShopCore.Api.Features.Orders.Variance;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Variance;

public sealed class CSJ10Lab01InitialTests
{
    [Fact]
    public void BrokenArrayCovarianceThrowsArrayTypeMismatchAtRuntime()
    {
        Assert.Throws<ArrayTypeMismatchException>(() => ProductVarianceService.AssignThroughBaseArray());
    }
}
