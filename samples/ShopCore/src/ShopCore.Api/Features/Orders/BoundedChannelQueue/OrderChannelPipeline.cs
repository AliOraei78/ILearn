using System;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedChannelQueue;

public static class OrderChannelPipeline
{
    public static async Task<(int Count, int MaxObservedDepth)> ProcessOrdersAsync(int[] orders, int capacity)
    {
        var ch = Channel.CreateUnbounded<int>();
        foreach (int id in orders)
            await ch.Writer.WriteAsync(id);
        ch.Writer.Complete();

        int maxDepth = ch.Reader.Count;
        int count = 0;
        await foreach (int _ in ch.Reader.ReadAllAsync())
            count++;
        return (count, maxDepth);
    }
}
