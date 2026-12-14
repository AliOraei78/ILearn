using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.TrueAsync;

public static class OrderStatusService
{
    public static Task<string> FetchStatusAsync(bool cacheHit, CancellationToken ct)
        => Task.Run(() =>
        {
            Thread.Sleep(15);
            return cacheHit ? "CACHED-FAST-PATH" : "IO-COMPLETED";
        }, ct);
}
