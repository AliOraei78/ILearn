using System.Net;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab02InitialTests
{
    private sealed class FlakyGatewayHandler : HttpMessageHandler
    {
        public int Calls { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Calls++;
            var status = Calls == 1 ? HttpStatusCode.ServiceUnavailable : HttpStatusCode.OK;
            return Task.FromResult(new HttpResponseMessage(status));
        }
    }

    [Fact]
    public async Task UnboundedRetryBlindlyRetriesUnsafePostRequestTwice()
    {
        var postMock = new FlakyGatewayHandler();
        await using var spPost = PaymentResilienceClient.BuildResilientBankClient(postMock);
        var postClient = spPost.GetRequiredService<IHttpClientFactory>().CreateClient("BankGateway");
        var postResp = await postClient.PostAsync("/charge", null);

        Assert.Equal(HttpStatusCode.OK, postResp.StatusCode);
        Assert.Equal(2, postMock.Calls);
    }
}
