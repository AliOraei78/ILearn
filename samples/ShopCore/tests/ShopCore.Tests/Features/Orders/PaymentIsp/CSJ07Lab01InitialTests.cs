using System;
using ShopCore.Api.Features.Orders.PaymentIsp;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PaymentIsp;

public sealed class CSJ07Lab01InitialTests
{
    [Fact]
    public void FatInterfaceForcesCodGatewayToThrowNotSupported()
    {
        IPaymentGateway cod = new CashOnDeliveryGateway();
        Assert.Throws<NotSupportedException>(() => cod.RefundOnline("TX-1"));
    }
}
