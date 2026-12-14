using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab01InitialTests
{
    [Fact]
    public async Task RawExceptionToStringLeaksInternalSecretInResponseBody()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.ConfigureExceptions();
        await using var app = builder.Build();
        app.UseExceptionHandler();
        app.MapGet("/api/err/boom", () => { throw new InvalidOperationException("SECRET-SQL-CONN"); });
        await app.StartAsync();

        var boom = await app.GetTestClient().GetAsync("/api/err/boom");
        Assert.Equal(HttpStatusCode.InternalServerError, boom.StatusCode);
        Assert.Contains("SECRET-SQL-CONN", await boom.Content.ReadAsStringAsync());
    }
}
