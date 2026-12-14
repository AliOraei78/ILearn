using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab01InitialTests
{
    [Fact]
    public async Task AuthBeforeCorsBlocksPreflightOptionsWith401()
    {
        await using var app = await CorsOrderPipeline.BuildCorsOrderAsync();
        var req = new HttpRequestMessage(HttpMethod.Options, "/api/ping");
        req.Headers.Add("Origin", "https://shop.local");
        req.Headers.Add("Access-Control-Request-Method", "POST");

        var resp = await app.GetTestClient().SendAsync(req);
        Assert.Equal(HttpStatusCode.Unauthorized, resp.StatusCode);
    }
}
