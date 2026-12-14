using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public static class ConditionalGetOrdersEndpoint
{
    public static void MapConditionalOrderGet(this WebApplication app, Func<int> versionReader)
    {
        app.MapGet("/api/etag/orders/{id:long}", (long id, HttpRequest req, HttpResponse res) =>
        {
            res.Headers.Append("X-Client-ETags", req.Headers.IfNoneMatch.Count.ToString());
            res.Headers.ETag = $"\"v{versionReader()}\"";
            return TypedResults.Ok(new { id, status = "Paid" });
        });
    }
}
