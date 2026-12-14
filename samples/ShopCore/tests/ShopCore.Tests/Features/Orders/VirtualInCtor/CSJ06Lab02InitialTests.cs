using System;
using ShopCore.Api.Features.Orders.VirtualInCtor;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VirtualInCtor;

public sealed class CSJ06Lab02InitialTests
{
    [Fact]
    public void VirtualCallInsideBaseConstructorReadsUninitializedChildField()
    {
        Assert.Throws<NullReferenceException>(() => new OrderRuleEngine("vip"));
    }
}
