#pragma warning disable CA2200
using System;

namespace ShopCore.Api.Features.Orders.RethrowStack;

public static class OrderRethrowService
{
    public static void Run()
    {
        try { InnerInventoryCheck(); }
        catch (Exception ex) { throw ex; }
    }

    private static void InnerInventoryCheck()
        => throw new InvalidOperationException("OutOfStock");
}
#pragma warning restore CA2200
