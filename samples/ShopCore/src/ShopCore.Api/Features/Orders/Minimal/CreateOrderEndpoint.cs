using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderCreatedDto(long Id, string Sku, decimal TotalAmount);

public static class CreateOrderEndpoint
{
    public static IResult Handle(long id, string sku, decimal total)
    {
        var dto = new OrderCreatedDto(id, sku.Trim(), total);
        return Results.Ok(dto);
    }
}
