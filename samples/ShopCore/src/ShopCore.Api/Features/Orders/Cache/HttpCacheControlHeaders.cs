using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Cache;

public static class HttpCacheControlHeaders
{
    public static void MapCacheControlEndpoints(this WebApplication app)
    {
        app.MapGet("/api/cache/my-orders", (HttpResponse res) =>
        {
            res.Headers.CacheControl = "public, max-age=60";
            return TypedResults.Ok(new { secretTotal = 1200 });
        });
    }
}
