using System;

namespace ShopCore.Api.Features.Orders.RetryJitter;

public static class PaymentRetryPolicy
{
    public static TimeSpan ComputeDelay(int attemptIndex, Func<double> nextUnitRandom)
        => TimeSpan.FromMilliseconds(100 * Math.Pow(2, attemptIndex));
}
