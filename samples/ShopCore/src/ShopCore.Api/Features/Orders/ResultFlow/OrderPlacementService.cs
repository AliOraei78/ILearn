using System;

namespace ShopCore.Api.Features.Orders.ResultFlow;

public sealed class StockException(string msg) : Exception(msg);

public static class OrderPlacementService
{
    public static string TryReserve(int requested, int available)
    {
        if (requested > available)
            throw new StockException("INSUFFICIENT_STOCK");
        return "RESERVED";
    }
}
