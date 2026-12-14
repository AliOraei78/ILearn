using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.SingleFlight;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SingleFlight;

public sealed class CSJ23Lab03InitialTests
{
    [Fact]
    public async Task UncoalescedConcurrentMissesTriggerMultipleFactoryCalls()
    {
        var cache = new TariffSingleFlightCache();
        int executions = 0;

        await Task.WhenAll(Enumerable.Range(0, 10).Select(_ =>
            cache.GetOrLoadAsync("tariff:v1", async () =>
            {
                Interlocked.Increment(ref executions);
                await Task.Delay(25);
                return "RATE-9%";
            })));

        Assert.True(executions > 1, $"Expected Cache Stampede (>1 execution), got {executions}");
    }
}
