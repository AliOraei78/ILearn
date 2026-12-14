using ShopCore.Api.Features.Orders.ArrayMax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ArrayMax;

public sealed class CSJ00Lab02InitialTests
{
    [Fact]
    public void ZeroSeedProducesWrongZeroOnNegativeAndEmptyArrays()
    {
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(new[] { -20, -5, -90 }));
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(new int[0]));
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(null));
    }
}
