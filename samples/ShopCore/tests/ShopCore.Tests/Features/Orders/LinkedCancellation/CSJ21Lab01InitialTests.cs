using System;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.LinkedCancellation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LinkedCancellation;

public sealed class CSJ21Lab01InitialTests
{
    [Fact]
    public async Task GenericCatchLumpsCallerAbortAndServerTimeoutTogether()
    {
        using var caller = new CancellationTokenSource();
        var serverTimeout = await TimeoutOperationRunner.RunAsync(
            ct => Task.Delay(TimeSpan.FromSeconds(5), ct),
            TimeSpan.FromMilliseconds(20),
            caller.Token);
        Assert.Equal(CancelOrigin.AbortedOrTimedOut, serverTimeout);
    }
}
