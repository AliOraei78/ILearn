using Moq;
using ShopCore.Api.Features.Orders.GatewayMocking;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GatewayMocking;

public sealed class NoopReceiptStore : IOrderReceiptStore
{
    public void Save(long orderId, decimal amount) { }
}

public sealed class CSJ25Lab03InitialTests
{
    [Fact]
    public void ValidationAfterGatewayCallHitsExternalGatewayWithZeroAmount()
    {
        var moqClient = new Mock<IExternalChargeClient>();
        var sut = new OrderCheckoutCoordinator(moqClient.Object, new NoopReceiptStore());

        bool ok = sut.TryCompleteCheckout(101, 0m);

        Assert.False(ok);
        moqClient.Verify(g => g.Charge(101, 0m), Times.Once);
    }
}
