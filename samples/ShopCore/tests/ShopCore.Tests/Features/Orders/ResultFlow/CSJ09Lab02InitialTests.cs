using ShopCore.Api.Features.Orders.ResultFlow;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ResultFlow;

public sealed class CSJ09Lab02InitialTests
{
    [Fact]
    public void PredictableStockShortageThrowsExceptionAndUnwindsStack()
    {
        Assert.Throws<StockException>(() => OrderPlacementService.TryReserve(requested: 5, available: 2));
    }
}
