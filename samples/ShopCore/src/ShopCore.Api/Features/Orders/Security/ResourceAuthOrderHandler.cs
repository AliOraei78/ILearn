using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record OwnedOrder(long Id, string OwnerUserId, decimal Total);

public sealed class OrderOwnerRequirement : IAuthorizationRequirement;

public sealed class OrderOwnerAuthHandler : AuthorizationHandler<OrderOwnerRequirement, OwnedOrder>
{
    protected override Task HandleRequirementAsync(
        AuthorizationHandlerContext context,
        OrderOwnerRequirement requirement,
        OwnedOrder resource)
    {
        if (context.User.Identity?.IsAuthenticated == true)
        {
            context.Succeed(requirement);
        }
        return Task.CompletedTask;
    }
}
