using ShopCore.Api.Features.Orders.LohPooling;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LohPooling;

public sealed class CSJ13Lab01InitialTests
{
    [Fact]
    public void DirectLargeByteArrayAllocationsHitLohEveryIteration()
    {
        var (sum, allocated) = ExportBufferLoader.SumAllocations(20);
        Assert.Equal(20, sum);
        Assert.True(allocated >= 2_000_000, $"Expected >=2MB LOH allocation, got {allocated}");
    }
}
