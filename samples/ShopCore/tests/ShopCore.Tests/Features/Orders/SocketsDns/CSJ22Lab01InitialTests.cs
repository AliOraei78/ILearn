using System.Net.Http;
using System.Threading;
using ShopCore.Api.Features.Orders.SocketsDns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SocketsDns;

public sealed class CSJ22Lab01InitialTests
{
    [Fact]
    public void InfiniteConnectionLifetimePreventsDnsRotation()
    {
        using SocketsHttpHandler handler = PaymentHttpClientFactory.CreateHandler();
        Assert.Equal(Timeout.InfiniteTimeSpan, handler.PooledConnectionLifetime);
    }
}
