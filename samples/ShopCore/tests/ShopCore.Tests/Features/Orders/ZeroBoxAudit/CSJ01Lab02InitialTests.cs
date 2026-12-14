using ShopCore.Api.Features.Orders.ZeroBoxAudit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ZeroBoxAudit;

public sealed class CSJ01Lab02InitialTests
{
    [Fact]
    public void CastingStructToInterfaceInsideLoopCausesHeavyHeapBoxing()
    {
        var (_, allocated) = ZeroBoxAuditDispatcher.MeasureSum(10_000);
        Assert.True(allocated >= 200_000, $"Expected >200KB boxed allocation, got {allocated}");
    }
}
