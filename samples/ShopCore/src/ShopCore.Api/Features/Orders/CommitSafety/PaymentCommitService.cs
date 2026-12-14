using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.CommitSafety;

public static class PaymentCommitService
{
    public static async Task<bool> ChargeThenCommitAsync(
        Func<CancellationToken, Task> persistFinalState,
        CancellationToken requestAborted)
    {
        requestAborted.ThrowIfCancellationRequested();
        await persistFinalState(requestAborted);
        return true;
    }
}
