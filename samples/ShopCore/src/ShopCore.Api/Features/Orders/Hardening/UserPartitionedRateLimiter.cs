using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public static class UserPartitionedRateLimiter
{
    public static WebApplication BuildRateLimitedApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddRateLimiter(opts =>
        {
            opts.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            opts.AddPolicy("per-user", _ => RateLimitPartition.GetTokenBucketLimiter("global", _ => new TokenBucketRateLimiterOptions
            {
                TokenLimit = 2,
                TokensPerPeriod = 2,
                ReplenishmentPeriod = TimeSpan.FromMinutes(1),
                AutoReplenishment = false
            }));
        });

        var app = builder.Build();
        app.UseRateLimiter();
        app.MapGet("/api/rl/checkout", () => "ok").RequireRateLimiting("per-user");
        return app;
    }
}
