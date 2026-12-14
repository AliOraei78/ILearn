using ShopCore.Api.Features.Orders.SpanParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SpanParsing;

public sealed class CSJ24Lab02InitialTests
{
    [Fact]
    public void StringSplitAllocatesArrayAndSubstringsOnEveryCall()
    {
        _ = OrderHeaderSpanParser.Parse("ORD:1054:PAID");
        var (ok, num, paid, alloc) = OrderHeaderSpanParser.Parse("ORD:1054:PAID");

        Assert.True(ok);
        Assert.Equal(1054, num);
        Assert.True(paid);
        Assert.True(alloc > 100, $"Expected >100 bytes Heap allocation from Split, got {alloc}");
    }
}
