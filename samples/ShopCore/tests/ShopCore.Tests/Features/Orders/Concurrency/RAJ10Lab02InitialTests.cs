using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab02InitialTests
{
    [Fact]
    public async Task LastWriterWinsSilentlyOverwritesFirstUpdateWithStaleHeader()
    {
        var row = new ConcurrentOrderRow();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOptimisticUpdate(row);
        await app.StartAsync();

        var client = app.GetTestClient();
        var op1 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=first");
        op1.Headers.Add("If-Match", "\"v1\"");
        await client.SendAsync(op1);

        var op2 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=second");
        op2.Headers.Add("If-Match", "\"v1\"");
        var res2 = await client.SendAsync(op2);

        Assert.Equal(HttpStatusCode.OK, res2.StatusCode);
        Assert.Equal("second", row.Note);
    }
}
