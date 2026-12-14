using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenAllErrors;

public static class ParallelBatchCollector
{
    public static async Task<IReadOnlyList<string>> RunAndCollectErrorsAsync(params Func<Task>[] operations)
    {
        try
        {
            await Task.WhenAll(operations.Select(op => op()));
            return [];
        }
        catch (Exception ex)
        {
            return [ex.Message];
        }
    }
}
