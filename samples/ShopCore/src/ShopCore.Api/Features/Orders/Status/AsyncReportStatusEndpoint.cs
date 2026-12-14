using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public sealed record QueuedExportJob(string JobId, string Status);

public static class AsyncReportStatusEndpoint
{
    public static IResult StartMonthlyExport(string jobId)
        => TypedResults.Ok(new QueuedExportJob(jobId, "Queued"));
}
