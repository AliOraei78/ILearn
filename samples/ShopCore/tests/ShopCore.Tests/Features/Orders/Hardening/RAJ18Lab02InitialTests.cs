using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab02InitialTests
{
    [Fact]
    public async Task MissingValidateOnStartLetsAppBootWithEmptySigningKey()
    {
        await using var brokenApp = AuthOptionsStartup.BuildWithFailFastAndHeaders("");
        await brokenApp.StartAsync();
        Assert.NotNull(brokenApp);
    }
}
