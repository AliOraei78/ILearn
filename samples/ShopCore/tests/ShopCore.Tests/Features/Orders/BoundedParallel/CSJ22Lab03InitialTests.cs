using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedParallel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedParallel;

public sealed class CSJ22Lab03InitialTests
{
    [Fact]
    public async Task FireAndForgetInsideUsingScopeThrowsObjectDisposedInBackground()
    {
        var db = new ScopedContextStub();
        await Assert.ThrowsAsync<ObjectDisposedException>(() => OrderBatchWebhookDispatcher.LaunchDetached(db));
    }
}
