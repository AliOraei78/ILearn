using System;
using System.Globalization;
using ShopCore.Api.Features.Orders.InvariantParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.InvariantParsing;

public sealed class CSJ04Lab02InitialTests
{
    [Fact]
    public void CurrentCultureThrowsFormatExceptionOnJsonDecimalUnderFrenchLocale()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("fr-FR");
            Assert.Throws<FormatException>(() => OrderPriceParser.ParseApiPrice("19.95"));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}
