using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab02InitialTests
{
    [Fact]
    public async Task AuthenticationOnlyHandlerGrantsAccessToForeignOrderBola()
    {
        var sc = new ServiceCollection();
        sc.AddLogging();
        sc.AddAuthorization();
        sc.AddSingleton<IAuthorizationHandler, OrderOwnerAuthHandler>();
        await using var sp = sc.BuildServiceProvider();

        var authSvc = sp.GetRequiredService<IAuthorizationService>();
        var saraOrder = new OwnedOrder(101, OwnerUserId: "user-sara", Total: 750m);
        var aliPrincipal = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "user-ali")], "Bearer"));

        Assert.True((await authSvc.AuthorizeAsync(aliPrincipal, saraOrder, new OrderOwnerRequirement())).Succeeded);
    }
}
