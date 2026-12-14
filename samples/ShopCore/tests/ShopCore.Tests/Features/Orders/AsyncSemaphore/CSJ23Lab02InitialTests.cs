using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncSemaphore;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncSemaphore;

public sealed class CSJ23Lab02InitialTests
{
    [Fact]
    public async Task UnsynchronizedCheckThenAwaitOversellsStockBelowZero()
    {
        using var gate = new AsyncStockGate(initialStock: 5);
        await Task.WhenAll(Enumerable.Range(0, 20).Select(_ => gate.TryReserveAsync(1, CancellationToken.None)));
        Assert.True(gate.AvailableStock < 0, $"Expected oversell (<0), got {gate.AvailableStock}");
    }
}
