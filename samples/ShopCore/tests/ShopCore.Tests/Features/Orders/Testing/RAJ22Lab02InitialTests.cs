using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab02InitialTests
{
    [Fact]
    public async Task OmittingAuthorizationAllowsAnonymousCallerWith200()
    {
        await using var app = IntegrationTestAuthHost.BuildProtectedAppWithTestAuth();
        await app.StartAsync();

        var anon = await app.GetTestClient().GetAsync("/api/int/whoami");
        Assert.Equal(HttpStatusCode.OK, anon.StatusCode);
    }
}
