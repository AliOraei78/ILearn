using ShopCore.Api.Features.Orders.JsonOptions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonOptions;

public sealed class CSJ15Lab02InitialTests
{
    [Fact]
    public void AllocatingFreshJsonSerializerOptionsPerCallExplodesAllocation()
    {
        var dto = new OrderExportDto(7, 250.5m);
        _ = OrderDtoJsonExporter.ExportBatch(dto, 2);
        var (_, alloc) = OrderDtoJsonExporter.ExportBatch(dto, 200);
        Assert.True(alloc >= 45_000, $"Expected >=45KB reflection metadata churn, got {alloc}");
    }
}
