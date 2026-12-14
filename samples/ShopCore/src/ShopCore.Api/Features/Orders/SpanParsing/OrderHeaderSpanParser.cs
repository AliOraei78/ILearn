using System;

namespace ShopCore.Api.Features.Orders.SpanParsing;

public static class OrderHeaderSpanParser
{
    public static (bool Ok, int OrderNumber, bool IsPaid, long AllocatedBytes) Parse(string header)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string[] parts = header.Split(':');
        bool ok = parts.Length == 3 && parts[0] == "ORD" && int.TryParse(parts[1], out int orderNumber);
        orderNumber = parts.Length > 1 && int.TryParse(parts[1], out int parsed) ? parsed : 0;
        bool isPaid = ok && parts[2] == "PAID";
        return (ok, orderNumber, isPaid, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
