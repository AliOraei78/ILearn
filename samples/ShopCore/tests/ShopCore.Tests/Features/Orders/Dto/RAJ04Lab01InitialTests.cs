using System.Net;
using System.Net.Http.Json;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab01InitialTests
{
    private sealed record ForgedReceipt(long OrderId, int ProductId, int Quantity, decimal ServerTotal, string Status);

    [Fact]
    public async Task DirectEntityBindingLetsClientForgeTotalAmountAndStatus()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderCreation();
        await app.StartAsync();

        var client = app.GetTestClient();
        const string attackJson = "{\"productId\":1,\"quantity\":2,\"totalAmount\":0.01,\"status\":\"Paid\"}";
        var resp = await client.PostAsync("/api/bopla/orders", new StringContent(attackJson, Encoding.UTF8, "application/json"));
        Assert.Equal(HttpStatusCode.Created, resp.StatusCode);
        var receipt = await resp.Content.ReadFromJsonAsync<ForgedReceipt>();
        Assert.Equal(0.01m, receipt!.ServerTotal);
        Assert.Equal("Paid", receipt.Status);
    }
}
