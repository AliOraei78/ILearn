namespace ShopCore.Api.Features.Orders.Methods;

public sealed record OrderRecord(long Id, string Status, string? ShippingNote);
public sealed record PatchOrderDto(string? Status = null, string? ShippingNote = null);

public static class OrderPutVsPatch
{
    public static OrderRecord ApplyMergePatch(OrderRecord existing, PatchOrderDto patch)
        => existing with
        {
            Status = patch.Status ?? existing.Status,
            ShippingNote = patch.ShippingNote
        };
}
