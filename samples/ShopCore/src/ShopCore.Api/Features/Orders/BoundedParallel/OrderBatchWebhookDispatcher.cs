using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedParallel;

public sealed class ScopedContextStub : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task SaveAuditAsync()
    {
        await Task.Delay(25);
        ObjectDisposedException.ThrowIf(Disposed, this);
    }

    public void Dispose() => Disposed = true;
}

public static class OrderBatchWebhookDispatcher
{
    public static Task LaunchDetached(ScopedContextStub db)
    {
        using (db)
        {
            return Task.Run(db.SaveAuditAsync);
        }
    }
}
