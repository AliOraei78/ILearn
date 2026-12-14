using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Routing;

public static class GuidOrderRouteEndpoint
{
    public static void MapExplicitGuidOrderRoute(this WebApplication app, Guid knownOrderId)
    {
        app.MapGet("/api/r7/orders/{id:guid}", (Guid id) =>
            id == knownOrderId ? (IResult)TypedResults.Ok(id) : TypedResults.NotFound());
    }
}
