using ShopCore.Api.Features.Orders.GeneratedRegex;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GeneratedRegex;

public sealed class CSJ24Lab03InitialTests
{
    [Fact]
    public void InlineNewRegexAllocatesRepeatedEngineState()
    {
        _ = OrderTokenRegex.Validate("ORD:1054:PAID", 1);
        var (ok, alloc) = OrderTokenRegex.Validate("ORD:1054:PAID", 50);

        Assert.True(ok);
        Assert.True(alloc >= 50_000, $"Expected >=50KB repeated Regex construction allocation, got {alloc}");
    }
}
