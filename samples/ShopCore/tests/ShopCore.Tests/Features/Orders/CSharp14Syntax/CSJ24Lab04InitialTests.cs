using ShopCore.Api.Features.Orders.CSharp14Syntax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CSharp14Syntax;

public sealed class CSJ24Lab04InitialTests
{
    [Fact]
    public void AutoPropertyWithoutFieldSetterRetainsUntrimmedLowercaseValue()
    {
        var syntax = new OrderChannelSyntax { NormalizedChannel = "  web-checkout  " };
        Assert.Equal("  web-checkout  ", syntax.NormalizedChannel);
        Assert.True(OrderSpanPrefixExtensions.HasOrdPrefix("ORD:901"));
    }
}
