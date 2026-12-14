using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab01InitialTests
{
    [Fact]
    public async Task Returning403OnCrossTenantReadLeaksOrderExistenceToAttacker()
    {
        var orders = new[] { new TenantScopedOrder(10, "org-A", 200m), new TenantScopedOrder(20, "org-B", 900m) };
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapTenantSafeOrders(orders);
        await app.StartAsync();

        var client = app.GetTestClient();
        var crossGet = new HttpRequestMessage(HttpMethod.Get, "/api/sec/orders/20");
        crossGet.Headers.Add("X-Tenant-Id", "org-A");
        Assert.Equal(HttpStatusCode.Forbidden, (await client.SendAsync(crossGet)).StatusCode);
    }
}
