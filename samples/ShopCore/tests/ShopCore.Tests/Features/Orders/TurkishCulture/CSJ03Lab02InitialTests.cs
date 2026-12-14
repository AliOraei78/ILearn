using System.Globalization;
using ShopCore.Api.Features.Orders.TurkishCulture;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TurkishCulture;

public sealed class CSJ03Lab02InitialTests
{
    [Fact]
    public void ToLowerCurrentCultureBreaksTurkishIComparison()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("tr-TR");
            Assert.False(CouponCodeMatcher.IsFileCoupon("FILE"));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}
