using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class StreamExceptionHandler : IExceptionHandler
{
    public int WrittenErrorResponses { get; private set; }

    public async ValueTask<bool> TryHandleAsync(HttpContext httpContext, Exception exception, CancellationToken ct)
    {
        WrittenErrorResponses++;
        httpContext.Response.StatusCode = StatusCodes.Status500InternalServerError;
        await httpContext.Response.WriteAsJsonAsync(new { title = "Error", status = 500 }, ct);
        return true;
    }
}
