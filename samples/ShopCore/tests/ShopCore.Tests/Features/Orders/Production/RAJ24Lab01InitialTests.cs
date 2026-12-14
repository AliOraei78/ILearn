using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab01InitialTests
{
    [Fact]
    public void BlindCompressionReturnsBrotliEvenWithSecretsAndImages()
    {
        Assert.Equal("br", HttpCompressionPolicy.SelectEncoding("application/json", containsSecretOrCsrfToken: true, "br, gzip"));
        Assert.Equal("br", HttpCompressionPolicy.SelectEncoding("image/png", containsSecretOrCsrfToken: false, "br, gzip"));
    }
}
