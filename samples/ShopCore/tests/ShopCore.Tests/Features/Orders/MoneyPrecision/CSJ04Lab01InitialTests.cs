using ShopCore.Api.Features.Orders.MoneyPrecision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MoneyPrecision;

public sealed class CSJ04Lab01InitialTests
{
    [Fact]
    public void DoubleBinaryAdditionDriftsFromBase10Target()
    {
        Assert.False(OrderInvoiceCalculator.DoesLineTotalEqualTarget());
    }
}
