using ShopCore.Api.Features.Orders.AtomicCounter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AtomicCounter;

public sealed class CSJ23Lab01InitialTests
{
    [Fact]
    public void NonAtomicReadModifyWriteLosesUpdatesUnderConcurrency()
    {
        var counter = new StockAuditCounter();
        int finalCount = counter.RunParallelBatch(500);
        Assert.True(finalCount < 500, $"Expected lost updates (<500), got {finalCount}");
    }
}
