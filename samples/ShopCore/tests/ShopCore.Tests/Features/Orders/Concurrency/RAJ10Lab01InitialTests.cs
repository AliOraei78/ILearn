using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab01InitialTests
{
    [Fact]
    public async Task IgnoredIfNoneMatchResendsFull200JsonBody()
    {
        int ver = 3;
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapConditionalOrderGet(() => ver);
        await app.StartAsync();

        var client = app.GetTestClient();
        var first = await client.GetAsync("/api/etag/orders/10");
        string etag = first.Headers.ETag!.ToString();

        var cond = new HttpRequestMessage(HttpMethod.Get, "/api/etag/orders/10");
        cond.Headers.Add("If-None-Match", etag);
        var second = await client.SendAsync(cond);
        Assert.Equal(HttpStatusCode.OK, second.StatusCode);
        Assert.NotEmpty(await second.Content.ReadAsByteArrayAsync());
    }
}
