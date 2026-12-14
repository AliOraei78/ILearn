using System.Collections.Generic;
using ShopCore.Api.Features.Orders.FrozenLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FrozenLookup;

public sealed class CSJ12Lab03InitialTests
{
    [Fact]
    public void AsReadOnlyReflectsMutationsMadeToBackingDictionary()
    {
        var backing = new Dictionary<string, decimal> { ["STD"] = 100m };
        var lookup = TariffLookupService.BuildLookup(backing);
        backing["STD"] = 999m;

        Assert.Equal(999m, lookup["STD"]);
    }
}
