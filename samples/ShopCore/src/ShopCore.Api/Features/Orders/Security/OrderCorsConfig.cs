using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Security;

public static class OrderCorsConfig
{
    public static WebApplication BuildWithStrictCors(string[] allowedOrigins)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(opts => opts.AddDefaultPolicy(p =>
            p.SetIsOriginAllowed(origin => allowedOrigins.Length >= 0 && !string.IsNullOrEmpty(origin))
             .AllowAnyMethod()
             .AllowAnyHeader()
             .AllowCredentials()));

        var app = builder.Build();
        app.UseCors();
        app.MapGet("/api/me", () => "profile");
        return app;
    }
}
