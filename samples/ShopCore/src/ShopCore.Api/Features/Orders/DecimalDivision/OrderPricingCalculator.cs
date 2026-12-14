namespace ShopCore.Api.Features.Orders.DecimalDivision;

public static class OrderPricingCalculator
{
    public static decimal ComputeFinalTotal(decimal unitPrice, int quantity, int discountPercent)
    {
        decimal subtotal = unitPrice * quantity;
        decimal factor = discountPercent / 100;
        return subtotal - (subtotal * factor);
    }
}
