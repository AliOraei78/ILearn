using System;

namespace ShopCore.Api.Features.Orders.StringAlloc;

public static class ReceiptReportBuilder
{
    public static (string Report, long AllocatedBytes) BuildReport(int count)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string result = "";
        for (int i = 0; i < count; i++)
            result += $"ORD-{i}|";
        return (result, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
