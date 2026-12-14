using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DailyReport;

public sealed record DailyReportRow(long Id, string Status, decimal TotalAmount, int ItemCount);
public sealed record DailyReportResult(int Queries, double ElapsedMs, long AllocatedBytes, int Count);

public static class DailyReportEndpoints
{
    public static async Task<DailyReportResult> GetDailyReportAsync(
        StoreDbContext db,
        SqlCounterInterceptor sqlCounter,
        int limit = 400,
        CancellationToken ct = default)
    {
        sqlCounter.Reset();
        var startTs = Stopwatch.GetTimestamp();
        var allocBefore = GC.GetTotalAllocatedBytes(precise: true);

        var orders = await db.Orders
            .OrderByDescending(o => o.Id)
            .Take(limit)
            .ToListAsync(ct);

        var rows = new List<DailyReportRow>(orders.Count);
        foreach (var order in orders)
        {
            var itemCount = await db.OrderItems.CountAsync(i => i.OrderId == order.Id, ct);
            rows.Add(new DailyReportRow(order.Id, order.Status, order.TotalAmount, itemCount));
        }

        var elapsedMs = Stopwatch.GetElapsedTime(startTs).TotalMilliseconds;
        var allocatedBytes = GC.GetTotalAllocatedBytes(precise: true) - allocBefore;
        var queries = Volatile.Read(ref sqlCounter.QueryCount);
        return new DailyReportResult(queries, elapsedMs, allocatedBytes, rows.Count);
    }

    public static IEndpointRouteBuilder MapDailyReportEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/report", async (StoreDbContext db, SqlCounterInterceptor sqlCounter, CancellationToken ct) =>
            Results.Ok(await GetDailyReportAsync(db, sqlCounter, 400, ct)));
        return app;
    }
}
