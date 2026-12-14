using ShopCore.Api.Features.Orders.ImmutableSet;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ImmutableSet;

public sealed class CSJ05Lab01InitialTests
{
    [Fact]
    public void ReadonlyListFieldAllowsExternalClearAndWipesRegistry()
    {
        try
        {
            CurrencyRegistry.AllowedCurrencies.Clear();
            Assert.Empty(CurrencyRegistry.AllowedCurrencies);
            Assert.False(CurrencyRegistry.IsSupported("IRR"));
        }
        finally
        {
            CurrencyRegistry.AllowedCurrencies.AddRange(["IRR", "USD"]);
        }
    }
}
