using ShopCore.Api.Features.Orders.PricingDecorator;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PricingDecorator;

public sealed class CSJ26Lab04InitialTests
{
    [Fact]
    public void UnwrappedCalculatorProducesZeroAuditTrail()
    {
        var audit = new List<string>();
        IDiscountCalculator calc = DiscountCalculatorBuilder.BuildVipWithAudit(audit);

        decimal total = calc.Compute(200m);

        Assert.Equal(160m, total);
        Assert.Empty(audit);
    }
}
