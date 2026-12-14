using ShopCore.Api.Features.Orders.DiscountTdd;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DiscountTdd;

public sealed class CSJ25Lab01InitialTests
{
    [Fact]
    public void OffByOneThresholdAndUncappedVipBonusShowInitialContractDefects()
    {
        Assert.Equal(0m, OrderTierDiscountCalculator.CalculateDiscount(1000m, false));
        Assert.Equal(50m, OrderTierDiscountCalculator.CalculateDiscount(0m, true));
    }
}
