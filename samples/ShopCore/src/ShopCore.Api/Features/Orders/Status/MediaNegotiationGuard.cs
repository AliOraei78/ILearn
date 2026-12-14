using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class MediaNegotiationGuard
{
    public static void MapNegotiatedOrder(this WebApplication app)
    {
        app.MapPost("/api/negotiated/orders", (HttpRequest req) =>
            TypedResults.Created("/api/negotiated/orders/1", new { id = 1, contentType = req.ContentType }));
    }
}
