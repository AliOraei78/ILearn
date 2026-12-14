using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Rest;

public sealed record RestOrderItem(long Id, string Title);

public static class ResourceOrientedOrderRoutes
{
    public static void MapRestLevel2Orders(this WebApplication app, ConcurrentDictionary<long, RestOrderItem> store)
    {
        app.MapPost("/api/rest/orders/create", (RestOrderItem item) =>
        {
            store[item.Id] = item;
            return TypedResults.Ok(new { created = true });
        });
        app.MapPost("/api/rest/orders/delete", (long id) =>
            TypedResults.Ok(new { deleted = store.TryRemove(id, out _) }));
    }
}
