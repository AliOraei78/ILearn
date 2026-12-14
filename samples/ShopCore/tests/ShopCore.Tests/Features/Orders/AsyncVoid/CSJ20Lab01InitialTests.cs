using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncVoid;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncVoid;

public sealed class CSJ20Lab01InitialTests
{
    [Fact]
    public async Task AsyncVoidReturnsImmediatelyBeforeExceptionCannotBeAwaitedByCaller()
    {
        var tcs = new TaskCompletionSource<Exception>();
        bool caughtSync = false;
        try
        {
            OrderSyncNotifier.SendNotification(ex => tcs.TrySetResult(ex));
        }
        catch
        {
            caughtSync = true;
        }

        Assert.False(caughtSync);
        Exception escaped = await tcs.Task;
        Assert.IsType<InvalidOperationException>(escaped);
    }
}
