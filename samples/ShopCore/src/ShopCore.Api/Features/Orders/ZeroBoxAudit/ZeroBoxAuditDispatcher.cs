using System;

namespace ShopCore.Api.Features.Orders.ZeroBoxAudit;

public interface IAuditMetric { int OrderCode { get; } }

public readonly struct OrderAuditEntry(int orderCode) : IAuditMetric
{
    public int OrderCode { get; } = orderCode;
}

public static class ZeroBoxAuditDispatcher
{
    public static (long Sum, long AllocatedBytes) MeasureSum(int iterations)
    {
        _ = new OrderAuditEntry(0);
        long before = GC.GetAllocatedBytesForCurrentThread();
        long sum = 0;
        for (int i = 0; i < iterations; i++)
        {
            IAuditMetric boxed = new OrderAuditEntry(i);
            sum += boxed.OrderCode;
        }
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
