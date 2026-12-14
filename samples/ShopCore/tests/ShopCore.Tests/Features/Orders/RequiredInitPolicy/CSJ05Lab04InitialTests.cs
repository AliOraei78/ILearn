using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.RequiredInitPolicy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RequiredInitPolicy;

public sealed class CSJ05Lab04InitialTests
{
    [Fact]
    public void ParameterlessCreationWithoutRequiredAllowsEmptyPolicyObject()
    {
        Assert.False(typeof(OrderCheckoutPolicy).IsDefined(typeof(RequiredMemberAttribute), inherit: false));
        var incomplete = new OrderCheckoutPolicy();
        Assert.Equal("", incomplete.MerchantCode);
        Assert.Equal(0m, incomplete.MaxAmount);
    }
}
