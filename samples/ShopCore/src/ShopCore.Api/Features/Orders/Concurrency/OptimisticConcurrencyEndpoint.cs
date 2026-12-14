using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public sealed class ConcurrentOrderRow
{
    public string Note { get; private set; } = "initial";
    public int Version { get; private set; } = 1;
    public string LastIfMatchSeen { get; private set; } = "";

    public (bool MissingHeader, bool Conflict, int NewVersion) TryUpdate(string? ifMatchHeader, string newNote)
    {
        LastIfMatchSeen = ifMatchHeader ?? "";
        Note = newNote;
        Version++;
        return (false, false, Version);
    }
}

public static class OptimisticConcurrencyEndpoint
{
    public static void MapOptimisticUpdate(this WebApplication app, ConcurrentOrderRow row)
    {
        app.MapPut("/api/conc/orders/10", (HttpRequest req, HttpResponse res, string note) =>
        {
            var outcome = row.TryUpdate(req.Headers.IfMatch.FirstOrDefault(), note);
            if (outcome.MissingHeader) return TypedResults.StatusCode(StatusCodes.Status428PreconditionRequired);
            if (outcome.Conflict) return TypedResults.StatusCode(StatusCodes.Status412PreconditionFailed);

            res.Headers.ETag = $"\"v{outcome.NewVersion}\"";
            return (IResult)TypedResults.Ok(new { note = row.Note, version = outcome.NewVersion });
        });
    }
}
