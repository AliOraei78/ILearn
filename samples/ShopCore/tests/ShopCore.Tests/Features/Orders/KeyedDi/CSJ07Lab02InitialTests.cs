using System;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.KeyedDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.KeyedDi;

public sealed class CSJ07Lab02InitialTests
{
    [Fact]
    public void UnkeyedRegistrationFailsConcreteServiceLocatorResolution()
    {
        using var sp = PaymentDiRouter.BuildSampleProvider();
        using var scope = sp.CreateScope();
        Assert.Throws<InvalidOperationException>(() =>
            PaymentDiRouter.DispatchViaServiceLocator(scope.ServiceProvider, "card", 500m));
    }
}
