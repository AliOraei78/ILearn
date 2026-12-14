using System;
using System.IO;

namespace ShopCore.Api.Features.Orders.DisposePattern;

public class ManagedBufferHolder : IDisposable
{
    private MemoryStream? _managedBuffer = new();
    public bool ManagedDisposed { get; private set; }
    public bool UnmanagedFreed { get; private set; }

    ~ManagedBufferHolder() => Dispose(disposing: false);

    public void Dispose() => Dispose(disposing: true);

    protected virtual void Dispose(bool disposing)
    {
        _managedBuffer?.Dispose();
        _managedBuffer = null;
        ManagedDisposed = true;
        UnmanagedFreed = true;
    }

    public void SimulateGcFinalizerOnly() => Dispose(disposing: false);
}
