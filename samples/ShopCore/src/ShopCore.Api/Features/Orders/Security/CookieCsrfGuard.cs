using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public static class CookieCsrfGuard
{
    public static void MapCsrfProtectedEndpoint(this WebApplication app, string allowedOrigin)
    {
        app.MapPost("/api/csrf/transfer", IResult (HttpRequest req) =>
        {
            if (req.Headers.Authorization.ToString().StartsWith("Bearer ", StringComparison.Ordinal))
                return TypedResults.Ok(new { auth = "bearer" });

            return TypedResults.Ok(new { auth = "cookie-unchecked", expected = allowedOrigin });
        });
    }
}
