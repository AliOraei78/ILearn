using System;
using ShopCore.Api.Features.Orders.StaticCtorPoison;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticCtorPoison;

public sealed class CSJ05Lab03InitialTests
{
    [Fact]
    public void StaticConstructorFailurePermanentlyPoisonsTypeAcrossAllFutureCalls()
    {
        Assert.Throws<TypeInitializationException>(() => CheckoutPolicyLoader.IsReady());
        Assert.Throws<TypeInitializationException>(() => CheckoutPolicyLoader.IsReady());
    }
}
