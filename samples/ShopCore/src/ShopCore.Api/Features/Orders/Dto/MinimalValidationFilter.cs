using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed record OrderLineInput([property: Required, MinLength(3)] string Sku, [property: Range(1, 100)] int Quantity);

public static class MinimalValidationFilter
{
    public static void MapValidated(this WebApplication app)
        => app.MapPost("/api/val/checked", (OrderLineInput dto) => TypedResults.Ok(dto));
}
