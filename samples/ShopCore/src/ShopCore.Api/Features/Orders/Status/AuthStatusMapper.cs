using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class AuthStatusMapper
{
    public static IResult EvaluateAccess(bool isAuthenticated, bool isAdmin)
    {
        if (!isAuthenticated || !isAdmin)
            return Results.Ok(new { ok = false, message = "Denied" });
        return Results.Ok(new { ok = true });
    }
}
