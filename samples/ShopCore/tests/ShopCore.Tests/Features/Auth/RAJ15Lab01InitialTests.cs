using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab01InitialTests
{
    [Fact]
    public void PermissiveCookieOptionsExposeTokenToJsAndCrossSitePost()
    {
        var opts = PkceAndSecureCookie.BuildStrictRefreshCookieOptions(TimeSpan.FromDays(7));
        Assert.False(opts.HttpOnly);
        Assert.False(opts.Secure);
        Assert.Equal(SameSiteMode.Lax, opts.SameSite);
    }
}
