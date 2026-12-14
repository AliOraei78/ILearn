namespace ShopCore.Api.Features.Orders.MoneyPrecision;

public static class OrderInvoiceCalculator
{
    public static bool DoesLineTotalEqualTarget() => (0.1d + 0.2d) == 0.3d;
}
