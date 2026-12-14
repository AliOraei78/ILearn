using System.Net.Http;
using System.Threading;

namespace ShopCore.Api.Features.Orders.Clients;

public sealed class CorrelationDelegatingHandler(Func<string> getCorrelationId) : DelegatingHandler
{
    public string PeekId() => getCorrelationId();

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        => base.SendAsync(request, cancellationToken);
}

public static class PaymentHttpHandlerFactory
{
    public static SocketsHttpHandler CreatePrimaryPoolHandler() => new()
    {
        PooledConnectionLifetime = Timeout.InfiniteTimeSpan,
        ConnectTimeout = TimeSpan.FromSeconds(5)
    };
}
