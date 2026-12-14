using ShopCore.Api.Features.Orders.RetryJitter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RetryJitter;

public sealed class CSJ22Lab02InitialTests
{
    [Fact]
    public void DeterministicRetryProducesIdenticalTimestampAcrossAllClients()
    {
        var dLow = PaymentRetryPolicy.ComputeDelay(1, () => 0.0);
        var dHigh = PaymentRetryPolicy.ComputeDelay(1, () => 1.0);

        Assert.Equal(dLow, dHigh);
        Assert.Equal(200, dLow.TotalMilliseconds);
    }
}
