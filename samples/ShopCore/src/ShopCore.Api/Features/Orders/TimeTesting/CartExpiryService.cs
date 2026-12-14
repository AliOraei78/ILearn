using System;

namespace ShopCore.Api.Features.Orders.TimeTesting;

public sealed class CartExpiryService
{
    public bool IsExpired(DateTimeOffset expiresAtUtc)
        => DateTimeOffset.UtcNow >= expiresAtUtc;
}
