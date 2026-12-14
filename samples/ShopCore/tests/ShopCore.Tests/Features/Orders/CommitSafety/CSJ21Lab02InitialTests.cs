using System;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.CommitSafety;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CommitSafety;

public sealed class CSJ21Lab02InitialTests
{
    [Fact]
    public async Task PassingRequestAbortedToFinalSaveCancelsPostPaymentCommit()
    {
        using var callerCts = new CancellationTokenSource();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            PaymentCommitService.ChargeThenCommitAsync(async ct =>
            {
                await callerCts.CancelAsync();
                await Task.Delay(5, ct);
            }, callerCts.Token));
    }
}
