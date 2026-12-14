using System.Globalization;

namespace ShopCore.Api.Features.Orders.InvariantParsing;

public static class OrderPriceParser
{
    public static decimal ParseApiPrice(string raw)
        => decimal.Parse(raw, CultureInfo.CurrentCulture);
}
