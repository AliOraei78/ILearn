using ShopCore.Api.Features.Orders.StringAlloc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StringAlloc;

public sealed class CSJ03Lab01InitialTests
{
    [Fact]
    public void StringConcatenationInLoopProducesHugeQuadraticAllocation()
    {
        _ = ReceiptReportBuilder.BuildReport(5);
        var (_, allocated) = ReceiptReportBuilder.BuildReport(600);
        Assert.True(allocated > 500_000, $"Expected quadratic heap allocation >500KB, got {allocated}");
    }
}
