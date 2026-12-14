namespace ShopCore.Api.Features.Orders.MethodHiding;

public class BaseDiscountRule
{
    public virtual decimal Calculate(decimal amount) => 0m;
}

public class VipDiscountRule : BaseDiscountRule
{
    public new decimal Calculate(decimal amount) => amount * 0.20m;
}
