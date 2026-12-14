using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Routing;

public sealed record OrderCommand(string Code);

public sealed class OrderValidationFilter : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        var cmd = context.GetArgument<OrderCommand>(0);
        return string.IsNullOrWhiteSpace(cmd.Code) ? Results.BadRequest() : await next(context);
    }
}
