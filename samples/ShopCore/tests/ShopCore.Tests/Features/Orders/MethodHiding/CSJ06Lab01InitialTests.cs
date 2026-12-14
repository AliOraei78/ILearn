using ShopCore.Api.Features.Orders.MethodHiding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MethodHiding;

public sealed class CSJ06Lab01InitialTests
{
    [Fact]
    public void NewKeywordHidesMethodAndDispatchesToBaseOnBaseReference()
    {
        BaseDiscountRule rule = new VipDiscountRule();
        Assert.Equal(0m, rule.Calculate(1000m));
        Assert.Equal(200m, ((VipDiscountRule)rule).Calculate(1000m));
    }
}
