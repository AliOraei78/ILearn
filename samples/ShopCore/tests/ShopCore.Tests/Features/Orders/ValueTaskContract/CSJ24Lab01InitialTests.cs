using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.ValueTaskContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ValueTaskContract;

public sealed class CSJ24Lab01InitialTests
{
    [Fact]
    public async Task AwaitingValueTaskTwiceViolatesContractAndThrows()
    {
        var source = new ReusableRateValueTaskSource();
        ValueTask<decimal> vt = source.CreateRateTask(1.5m);

        await Assert.ThrowsAsync<InvalidOperationException>(() => ExchangeRateConsumer.DoubleRateAsync(vt));
    }
}
