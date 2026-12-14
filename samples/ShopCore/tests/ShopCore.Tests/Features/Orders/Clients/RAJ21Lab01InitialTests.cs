using System.Net;
using System.Threading;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab01InitialTests
{
    private sealed class EchoHandler : HttpMessageHandler
    {
        public string? SeenHeader { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            SeenHeader = request.Headers.TryGetValues("X-Correlation-Id", out var vals) ? vals.FirstOrDefault() : null;
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK));
        }
    }

    [Fact]
    public async Task InfiniteLifetimeAndMissingCorrelationHeaderLeaveClientVulnerableToStaleDns()
    {
        using var pool = PaymentHttpHandlerFactory.CreatePrimaryPoolHandler();
        Assert.Equal(Timeout.InfiniteTimeSpan, pool.PooledConnectionLifetime);

        var terminal = new EchoHandler();
        using var delegating = new CorrelationDelegatingHandler(() => "corr-99") { InnerHandler = terminal };
        using var client = new HttpClient(delegating);

        await client.GetAsync("http://localhost/ping");
        Assert.Null(terminal.SeenHeader);
    }
}
