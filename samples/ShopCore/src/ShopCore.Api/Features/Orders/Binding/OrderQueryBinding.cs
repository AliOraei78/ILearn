using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;

namespace ShopCore.Api.Features.Orders.Binding;

public sealed record OrderSearchQueryParams(
    [FromQuery] string? Status,
    string StoreCode = "MAIN");

public static class OrderQueryBinding
{
    public static void MapCompositeOrderBinding(this WebApplication app)
    {
        app.MapGet("/api/bind/orders", ([AsParameters] OrderSearchQueryParams q) =>
            TypedResults.Ok(new { status = q.Status ?? "All", store = q.StoreCode }));
    }
}
