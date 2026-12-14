using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncSemaphore;

public sealed class AsyncStockGate : IDisposable
{
    private int _availableStock;

    public AsyncStockGate(int initialStock) => _availableStock = initialStock;
    public int AvailableStock => Volatile.Read(ref _availableStock);

    public async Task<bool> TryReserveAsync(int qty, CancellationToken ct)
    {
        if (_availableStock < qty) return false;
        await Task.Delay(25, ct);
        Interlocked.Add(ref _availableStock, -qty);
        return true;
    }

    public void Dispose() { }
}
