using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Pipeline;

public static class CorsOrderPipeline
{
    public static async Task<WebApplication> BuildCorsOrderAsync()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.WithOrigins("https://shop.local").AllowAnyHeader().AllowAnyMethod()));
        var app = builder.Build();
        app.Use(async (ctx, next) =>
        {
            if (!ctx.Request.Headers.ContainsKey("Authorization"))
            {
                ctx.Response.StatusCode = StatusCodes.Status401Unauthorized;
                return;
            }
            await next();
        });
        app.UseCors();
        app.MapGet("/api/ping", () => "ok");
        await app.StartAsync();
        return app;
    }
}
