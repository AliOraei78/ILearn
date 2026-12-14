using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab01InitialTests
{
    [Fact]
    public async Task GlobalPartitionKeyAllowsU1ToExhaustQuotaForInnocentU2()
    {
        await using var app = UserPartitionedRateLimiter.BuildRateLimitedApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        static HttpRequestMessage Req(string user)
        {
            var r = new HttpRequestMessage(HttpMethod.Get, "/api/rl/checkout");
            r.Headers.Add("X-User-Id", user);
            return r;
        }

        await client.SendAsync(Req("u1"));
        await client.SendAsync(Req("u1"));
        var u2Blocked = await client.SendAsync(Req("u2"));
        Assert.Equal(HttpStatusCode.TooManyRequests, u2Blocked.StatusCode);
    }
}
