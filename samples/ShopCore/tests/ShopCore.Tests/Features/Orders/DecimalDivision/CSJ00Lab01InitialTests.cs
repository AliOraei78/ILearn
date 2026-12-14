using ShopCore.Api.Features.Orders.DecimalDivision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DecimalDivision;

public sealed class CSJ00Lab01InitialTests
{
    [Fact]
    public void IntegerDivisionTruncatesDiscountFactorToZero()
    {
        decimal total = OrderPricingCalculator.ComputeFinalTotal(100m, 2, 15);
        Assert.Equal(200m, total);
    }
}
