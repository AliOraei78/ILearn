using System;

namespace ShopCore.Api.Features.Orders.DisposeIdempotency;

public sealed class ReceiptWriter : IDisposable
{
    public int CleanupCount { get; private set; }
    public void WriteLine(string line) { }

    public void Dispose()
    {
        CleanupCount++;
        if (CleanupCount > 1)
            throw new InvalidOperationException("Double dispose failure");
    }
}
