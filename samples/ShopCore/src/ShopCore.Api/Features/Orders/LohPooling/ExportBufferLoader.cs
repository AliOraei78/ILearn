using System;

namespace ShopCore.Api.Features.Orders.LohPooling;

public static class ExportBufferLoader
{
    public static (int Sum, long AllocatedBytes) SumAllocations(int rounds, int payloadSize = 100_000)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        int sum = 0;
        for (int i = 0; i < rounds; i++)
        {
            byte[] buf = new byte[payloadSize];
            buf[0] = 1;
            sum += buf[0];
        }
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
