using ShopCore.Api.Features.Orders.DefensiveCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DefensiveCopy;

public sealed class CSJ08Lab01InitialTests
{
    [Fact]
    public void CallingNonReadonlyMethodThroughInMutatesHiddenDefensiveCopy()
    {
        var box = new OrderThresholdBox { Limit = 150m };
        decimal cap = OrderThresholdEvaluator.DoubleLimit(in box);

        Assert.Equal(300m, cap);
        Assert.Equal(0, box.Calls);
    }
}
