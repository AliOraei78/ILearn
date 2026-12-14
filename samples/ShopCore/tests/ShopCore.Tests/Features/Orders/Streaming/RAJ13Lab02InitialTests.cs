using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab02InitialTests
{
    [Fact]
    public void MissingTimestampWindowAndEventCachePermitsReplayAndStaleWebhooks()
    {
        const string secret = "whsec_shopcore_prod_secret";
        const string body = "{\"orderId\":99,\"event\":\"paid\"}";
        var now = new DateTimeOffset(2026, 12, 1, 12, 0, 0, TimeSpan.Zero);
        long tsStale = now.AddMinutes(-10).ToUnixTimeSeconds();
        string sigStale = WebhookSignatureVerifier.Sign(tsStale, body, secret);

        var verifier = new WebhookSignatureVerifier();
        Assert.True(verifier.Verify("evt-1", tsStale, body, sigStale, secret, now));
        Assert.True(verifier.Verify("evt-1", tsStale, body, sigStale, secret, now));
    }
}
