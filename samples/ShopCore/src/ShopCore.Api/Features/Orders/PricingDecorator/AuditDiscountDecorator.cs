namespace ShopCore.Api.Features.Orders.PricingDecorator;

public interface IDiscountCalculator
{
    decimal Compute(decimal amount);
}

public sealed class VipDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.80m;
}

public sealed class StandardDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.95m;
}

public static class DiscountCalculatorBuilder
{
    public static IDiscountCalculator BuildVipWithAudit(List<string> auditLog)
        => new VipDiscountCalculator();
}
