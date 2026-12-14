using System;

namespace ShopCore.Api.Features.Orders.DiscountTdd;

public static class OrderTierDiscountCalculator
{
    public static decimal CalculateDiscount(decimal subtotal, bool isVip)
    {
        decimal discount = 0m;
        if (subtotal > 1000m)
            discount += subtotal * 0.10m;
        if (isVip)
            discount += 50m;
        return discount;
    }
}
