using System.Threading;

namespace ShopCore.Api.Features.Orders.AtomicCounter;

public sealed class StockAuditCounter
{
    public int Count;

    public void Increment()
    {
        int snapshot = Count;
        Thread.SpinWait(5);
        Thread.Yield();
        Count = snapshot + 1;
    }

    public int RunParallelBatch(int total = 500)
    {
        const int workers = 4;
        int perWorker = total / workers;
        using var gate = new ManualResetEventSlim(false);
        var threads = new Thread[workers];
        for (int w = 0; w < workers; w++)
        {
            threads[w] = new Thread(() =>
            {
                gate.Wait();
                for (int i = 0; i < perWorker; i++) Increment();
            });
            threads[w].Start();
        }
        gate.Set();
        foreach (var th in threads) th.Join();
        return Count;
    }
}
