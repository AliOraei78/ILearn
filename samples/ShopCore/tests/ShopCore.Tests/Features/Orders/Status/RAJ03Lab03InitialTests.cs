using System.Net;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab03InitialTests
{
    [Fact]
    public async Task MissingNegotiationGuardsAllowPlainTextBodyAs201()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapNegotiatedOrder();
        await app.StartAsync();

        var client = app.GetTestClient();
        var req = new HttpRequestMessage(HttpMethod.Post, "/api/negotiated/orders")
        {
            Content = new StringContent("raw text", Encoding.UTF8, "text/plain")
        };
        Assert.Equal(HttpStatusCode.Created, (await client.SendAsync(req)).StatusCode);
    }
}
