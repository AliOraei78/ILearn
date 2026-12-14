using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public sealed class AuthSecretOptions
{
    [Required, MinLength(32)]
    public string SigningKey { get; set; } = "";
}

public static class AuthOptionsStartup
{
    public static WebApplication BuildWithFailFastAndHeaders(string signingKey)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.Configure<AuthSecretOptions>(o => o.SigningKey = signingKey);

        var app = builder.Build();
        app.MapGet("/api/sec/ping", () => "ok");
        return app;
    }
}
