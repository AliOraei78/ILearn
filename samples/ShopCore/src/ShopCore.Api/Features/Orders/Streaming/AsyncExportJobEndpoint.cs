using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed record ExportStatusDto(string JobId, string State, string? DownloadUrl);

public static class AsyncExportJobEndpoint
{
    public static void MapOrderExports(this WebApplication app, ConcurrentDictionary<string, string> jobs)
    {
        app.MapPost("/api/exports/orders", () =>
        {
            string jobId = Guid.NewGuid().ToString("N")[..8];
            jobs[jobId] = "Completed";
            return TypedResults.Ok(new { jobId });
        });
    }
}
