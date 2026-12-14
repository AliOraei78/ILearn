using System;

namespace ShopCore.Api.Features.Orders.StaticCtorPoison;

public static class CheckoutPolicyLoader
{
    private static readonly bool _ready = LoadDefault();

    public static bool IsReady() => _ready;

    private static bool LoadDefault()
        => throw new InvalidOperationException("ENV missing");
}
