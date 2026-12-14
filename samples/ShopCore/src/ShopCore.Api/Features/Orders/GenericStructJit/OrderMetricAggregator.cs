using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.GenericStructJit;

public interface IOrderAmountMetric { decimal Amount { get; } }
public readonly record struct OrderLineMetric(decimal Amount) : IOrderAmountMetric;

public static class OrderMetricAggregator
{
    public static (decimal Sum, long AllocatedBytes) SumObjects(IEnumerable<object> metrics)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        decimal sum = metrics.Cast<IOrderAmountMetric>().Sum(m => m.Amount);
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
