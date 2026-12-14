using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

namespace ShopCore.Api.Features.Orders.Pipeline;

public sealed class RequestAuditState { public Guid Id { get; } = Guid.NewGuid(); }

public sealed class ScopedAuditMiddleware(RequestDelegate next, RequestAuditState state)
{
    public async Task InvokeAsync(HttpContext context)
    {
        context.Response.Headers["X-Audit-Scope"] = state.Id.ToString("N");
        await next(context);
    }
}

public static class AuditPipelineFactory
{
    public static WebApplication BuildWithAuditMiddleware()
    {
        var builder = WebApplication.CreateBuilder();
        builder.Host.UseDefaultServiceProvider(o => o.ValidateScopes = true);
        builder.WebHost.UseTestServer();
        builder.Services.AddScoped<RequestAuditState>();
        var app = builder.Build();
        app.UseMiddleware<ScopedAuditMiddleware>();
        app.MapGet("/ping", () => "ok");
        return app;
    }
}
