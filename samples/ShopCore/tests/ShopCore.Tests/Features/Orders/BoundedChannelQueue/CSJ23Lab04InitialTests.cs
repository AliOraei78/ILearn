using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedChannelQueue;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedChannelQueue;

public sealed class CSJ23Lab04InitialTests
{
    [Fact]
    public async Task UnboundedChannelQueuesAllItemsWithoutApplyingBackpressure()
    {
        var (count, maxDepth) = await OrderChannelPipeline.ProcessOrdersAsync([1, 2, 3, 4, 5, 6, 7, 8], capacity: 2);
        Assert.Equal(8, count);
        Assert.Equal(8, maxDepth);
    }
}
