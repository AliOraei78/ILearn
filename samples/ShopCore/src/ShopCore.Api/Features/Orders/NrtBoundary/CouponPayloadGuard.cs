namespace ShopCore.Api.Features.Orders.NrtBoundary;

public sealed record CouponPayload(string? CouponCode);

public static class CouponPayloadGuard
{
    public static string NormalizeCode(CouponPayload payload)
    {
        return payload.CouponCode!.Trim().ToUpperInvariant();
    }
}
