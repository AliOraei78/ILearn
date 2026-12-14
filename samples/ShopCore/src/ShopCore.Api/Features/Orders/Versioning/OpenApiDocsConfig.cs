using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Scalar.AspNetCore;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class OpenApiDocsConfig
{
    public static WebApplication BuildAppForEnvironment(string environmentName)
    {
        var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = environmentName });
        builder.WebHost.UseTestServer();
        builder.Services.AddOpenApi();

        var app = builder.Build();
        app.MapGet("/api/orders/ping", () => TypedResults.Ok(new { ok = true }));
        app.MapOpenApi();
        app.MapScalarApiReference();
        return app;
    }
}
