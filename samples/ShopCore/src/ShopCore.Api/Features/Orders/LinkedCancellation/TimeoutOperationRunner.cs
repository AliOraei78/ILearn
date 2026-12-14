using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.LinkedCancellation;

public enum CancelOrigin { Completed, AbortedOrTimedOut, CallerAborted, ServerTimeout }

public static class TimeoutOperationRunner
{
    public static async Task<CancelOrigin> RunAsync(
        Func<CancellationToken, Task> work,
        TimeSpan timeout,
        CancellationToken callerCt)
    {
        var timeoutCts = new CancellationTokenSource(timeout);
        var linkedCts = CancellationTokenSource.CreateLinkedTokenSource(callerCt, timeoutCts.Token);
        try
        {
            await work(linkedCts.Token);
            return CancelOrigin.Completed;
        }
        catch (OperationCanceledException)
        {
            return CancelOrigin.AbortedOrTimedOut;
        }
    }
}
