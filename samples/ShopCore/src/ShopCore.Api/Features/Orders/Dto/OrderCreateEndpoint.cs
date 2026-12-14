using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed class OrderEntityPayload
{
    public int ProductId { get; set; }
    public int Quantity { get; set; }
    public decimal TotalAmount { get; set; }
    public string Status { get; set; } = "Pending";
}

public static class OrderCreateEndpoint
{
    public static void MapOrderCreation(this WebApplication app)
    {
        app.MapPost("/api/bopla/orders", (OrderEntityPayload entity) =>
            TypedResults.Created("/api/bopla/orders/1001", new
            {
                OrderId = 1001L,
                entity.ProductId,
                entity.Quantity,
                ServerTotal = entity.TotalAmount,
                entity.Status
            }));
    }
}
