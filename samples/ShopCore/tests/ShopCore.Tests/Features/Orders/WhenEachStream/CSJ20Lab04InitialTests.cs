using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenEachStream;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenEachStream;

public sealed class CSJ20Lab04InitialTests
{
    [Fact]
    public async Task TaskWhenAllWaitsAndPreservesInputOrderInsteadOfCompletionOrder()
    {
        var slow = Task.Run(async () => { await Task.Delay(35); return 2; });
        var fast = Task.FromResult(1);

        var order = await CompletionOrderProcessor.CollectAsync(slow, fast);
        Assert.Equal([2, 1], order);
    }
}
