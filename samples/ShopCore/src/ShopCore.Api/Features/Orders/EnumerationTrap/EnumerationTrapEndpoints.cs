using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.EnumerationTrap;

public sealed record ActiveOrderBatchResult(int Total, int BatchCount, int EvalCount, string Sql);

public static class EnumerationTrapEndpoints
{
    public static async Task<ActiveOrderBatchResult> GetActiveOrderBatchAsync(
        StoreDbContext db,
        int batchSize = 10,
        CancellationToken ct = default)
    {
        int evalCount = 0;
        var activeFromDb = await db.Orders
            .Where(o => o.Status != "Cancelled")
            .OrderByDescending(o => o.Id)
            .ToListAsync(ct);

        IEnumerable<long> StreamActiveOrderIds()
        {
            foreach (var o in activeFromDb)
            {
                evalCount++;
                yield return o.Id;
            }
        }

        var stream = StreamActiveOrderIds();
        int total = stream.Count();
        var firstBatch = stream.Take(batchSize).ToList();
        return new ActiveOrderBatchResult(total, firstBatch.Count, evalCount, "MATERIALIZED_ALL_ROWS");
    }

    public static IEndpointRouteBuilder MapEnumerationTrapLab(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/enumeration", async (StoreDbContext db, CancellationToken ct) =>
            Results.Ok(await GetActiveOrderBatchAsync(db, 2500, ct)));
        return app;
    }
}
