using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncElision;

public sealed class TrackableStreamResource : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task<string> ReadAsync()
    {
        await Task.Delay(15);
        ObjectDisposedException.ThrowIf(Disposed, this);
        return "ORDER-PAYLOAD";
    }

    public void Dispose() => Disposed = true;
}

public static class OrderPayloadLoader
{
    public static Task<string> LoadPayloadAsync(TrackableStreamResource res)
    {
        using (res)
        {
            return res.ReadAsync();
        }
    }
}
