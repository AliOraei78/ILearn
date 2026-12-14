using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab01InitialTests
{
    [Fact]
    public async Task PublicCacheControlHeaderAllowsSharedProxyCachingOfPrivateOrders()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCacheControlEndpoints();
        await app.StartAsync();

        var resp = await app.GetTestClient().GetAsync("/api/cache/my-orders");
        Assert.True(resp.Headers.CacheControl!.Public);
        Assert.False(resp.Headers.CacheControl!.NoStore);
    }
}
