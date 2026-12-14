using System.Globalization;

namespace ShopCore.Api.Features.Orders.TurkishCulture;

public static class CouponCodeMatcher
{
    public static bool IsFileCoupon(string code)
    {
        return code.Trim().ToLower(CultureInfo.CurrentCulture) == "file";
    }
}
