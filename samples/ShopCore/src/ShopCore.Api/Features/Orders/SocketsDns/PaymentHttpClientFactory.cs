using System;
using System.Net.Http;
using System.Threading;

namespace ShopCore.Api.Features.Orders.SocketsDns;

public static class PaymentHttpClientFactory
{
    public static SocketsHttpHandler CreateHandler() => new()
    {
        PooledConnectionLifetime = Timeout.InfiniteTimeSpan,
        MaxConnectionsPerServer = 64
    };
}
