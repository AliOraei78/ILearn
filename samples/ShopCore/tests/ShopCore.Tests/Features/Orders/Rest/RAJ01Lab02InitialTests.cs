using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab02InitialTests
{
    [Fact]
    public async Task RpcEndpointsMissStandardResourceRouteWith404()
    {
        var store = new ConcurrentDictionary<long, RestOrderItem>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapRestLevel2Orders(store);
        await app.StartAsync();

        var client = app.GetTestClient();
        var res = await client.PostAsJsonAsync("/api/rest/orders", new RestOrderItem(55, "Keyboard"));
        Assert.Equal(HttpStatusCode.NotFound, res.StatusCode);
    }
}
