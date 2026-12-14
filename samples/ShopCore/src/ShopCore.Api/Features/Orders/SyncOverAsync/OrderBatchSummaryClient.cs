using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SyncOverAsync;

public static class OrderBatchSummaryClient
{
    public static string FetchSummary(CancellationToken ct = default)
        => FetchRemoteAsync(ct).GetAwaiter().GetResult();

    private static async Task<string> FetchRemoteAsync(CancellationToken ct)
    {
        await Task.Delay(15, ct);
        return "SUMMARY-READY";
    }
}
