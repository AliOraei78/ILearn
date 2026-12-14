using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.FrozenLookup;

public static class TariffLookupService
{
    public static IReadOnlyDictionary<string, decimal> BuildLookup(Dictionary<string, decimal> backing)
        => backing.AsReadOnly();
}
