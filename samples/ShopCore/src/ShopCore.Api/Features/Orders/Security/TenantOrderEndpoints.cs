using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record TenantScopedOrder(long Id, string TenantId, decimal Amount);

public static class TenantOrderEndpoints
{
    public static void MapTenantSafeOrders(this WebApplication app, IReadOnlyList<TenantScopedOrder> orders)
    {
        app.MapGet("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? callerTenant = req.Headers["X-Tenant-Id"].FirstOrDefault();
            if (string.IsNullOrEmpty(callerTenant)) return TypedResults.Unauthorized();

            var byId = orders.FirstOrDefault(o => o.Id == id);
            if (byId is null) return TypedResults.NotFound();
            if (!string.Equals(byId.TenantId, callerTenant, StringComparison.Ordinal))
                return TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            return (IResult)TypedResults.Ok(byId);
        });

        app.MapDelete("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? role = req.Headers["X-Role"].FirstOrDefault();
            if (!string.Equals(role, "Admin", StringComparison.Ordinal))
                return (IResult)TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            return TypedResults.NoContent();
        });
    }
}
