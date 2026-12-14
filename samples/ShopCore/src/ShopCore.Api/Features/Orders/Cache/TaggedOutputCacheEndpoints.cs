using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public static class TaggedOutputCacheEndpoints
{
    public static WebApplication BuildOutputCacheCatalogApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOutputCache(opts =>
            opts.AddPolicy("catalog", p => p.Tag("products").Expire(TimeSpan.FromMinutes(10))));

        var app = builder.Build();
        app.UseOutputCache();

        int dbCalls = 0;
        app.MapGet("/api/oc/products", () =>
        {
            int c = Interlocked.Increment(ref dbCalls);
            return TypedResults.Ok(new { computeCount = c });
        }).CacheOutput("catalog");

        app.MapPost("/api/oc/products/invalidate", () => TypedResults.NoContent());
        return app;
    }
}
