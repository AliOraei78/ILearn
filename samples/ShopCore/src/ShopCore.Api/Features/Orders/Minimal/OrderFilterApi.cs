using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderLookupQuery(string? Status, int Take = 10);

public static class OrderFilterApi
{
    public static void MapOrderMinimalRoutes(this WebApplication app)
    {
        app.MapGet("/api/v0/orders/{id:int}", Ok<object> (int id) =>
            TypedResults.Ok<object>(new { orderId = id, valid = id > 0 }));

        app.MapGet("/api/v0/orders", Ok<OrderLookupQuery> ([AsParameters] OrderLookupQuery q) =>
            TypedResults.Ok(q));
    }
}
