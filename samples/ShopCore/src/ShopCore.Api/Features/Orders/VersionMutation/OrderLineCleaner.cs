using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.VersionMutation;

public sealed record OrderLine(string Sku, bool Cancelled);

public static class OrderLineCleaner
{
    public static void RemoveCancelled(List<OrderLine> lines)
    {
        foreach (var line in lines)
        {
            if (line.Cancelled)
                lines.Remove(line);
        }
    }
}
