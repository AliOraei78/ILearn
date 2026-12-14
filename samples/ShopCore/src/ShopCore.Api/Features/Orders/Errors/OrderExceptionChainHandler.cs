using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class OrderConflictException(string code) : Exception(code);

public sealed class GlobalFallbackHandler : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext ctx, Exception exception, CancellationToken ct)
    {
        ctx.Response.StatusCode = 500;
        await ctx.Response.WriteAsync(exception.ToString(), ct);
        return true;
    }
}

public static class OrderExceptionChainHandler
{
    public static void ConfigureExceptions(this IServiceCollection services)
    {
        services.AddProblemDetails();
        services.AddExceptionHandler<GlobalFallbackHandler>();
    }
}
