using System.Collections.Generic;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenEachStream;

public static class CompletionOrderProcessor
{
    public static async Task<IReadOnlyList<int>> CollectAsync(params Task<int>[] tasks)
    {
        int[] results = await Task.WhenAll(tasks);
        return results;
    }
}
