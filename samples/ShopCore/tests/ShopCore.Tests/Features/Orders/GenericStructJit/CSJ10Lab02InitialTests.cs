using ShopCore.Api.Features.Orders.GenericStructJit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GenericStructJit;

public sealed class CSJ10Lab02InitialTests
{
    [Fact]
    public void ObjectCollectionAndLinqBoxStructElementsAndAllocate()
    {
        object[] boxed = [new OrderLineMetric(120m), new OrderLineMetric(80m)];
        _ = OrderMetricAggregator.SumObjects(boxed);
        var (sum, alloc) = OrderMetricAggregator.SumObjects(boxed);
        Assert.Equal(200m, sum);
        Assert.True(alloc > 0, $"Expected >0 allocation from enumerator/LINQ, got {alloc}");
    }
}
