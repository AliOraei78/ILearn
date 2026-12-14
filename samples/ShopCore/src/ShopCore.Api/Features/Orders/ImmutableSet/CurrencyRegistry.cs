using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.ImmutableSet;

public static class CurrencyRegistry
{
    public static readonly List<string> AllowedCurrencies = ["IRR", "USD"];

    public static bool IsSupported(string currency)
        => AllowedCurrencies.Contains(currency);
}
