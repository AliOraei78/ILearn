using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.TrueAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TrueAsync;

public sealed class CSJ19Lab02InitialTests
{
    [Fact]
    public async Task PseudoAsyncTaskRunFailsSyncFastPathAndBlocksWorkerThread()
    {
        Task<string> fastTask = OrderStatusService.FetchStatusAsync(cacheHit: true, CancellationToken.None);
        Assert.False(fastTask.IsCompletedSuccessfully);
        Assert.Equal("CACHED-FAST-PATH", await fastTask);
    }
}
