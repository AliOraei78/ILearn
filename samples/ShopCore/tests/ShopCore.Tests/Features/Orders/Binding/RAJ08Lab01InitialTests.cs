using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Binding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Binding;

public sealed class RAJ08Lab01InitialTests
{
    private sealed record BindResp(string Status, string Store);

    [Fact]
    public async Task MissingFromHeaderFallsBackToDefaultMainAndIgnoresHeader()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCompositeOrderBinding();
        await app.StartAsync();

        var req = new HttpRequestMessage(HttpMethod.Get, "/api/bind/orders?status=Paid");
        req.Headers.Add("X-Store-Code", "TEH-02");
        var resp = await (await app.GetTestClient().SendAsync(req)).Content.ReadFromJsonAsync<BindResp>();
        Assert.Equal("MAIN", resp!.Store);
    }
}
