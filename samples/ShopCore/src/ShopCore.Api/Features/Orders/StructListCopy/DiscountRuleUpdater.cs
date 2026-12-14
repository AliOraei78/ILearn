using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.StructListCopy;

public struct DiscountRule
{
    public decimal Percent;
    public void Increase(decimal delta) => Percent += delta;
}

public static class DiscountRuleUpdater
{
    public static decimal TryIncreaseFirst()
    {
        var list = new List<DiscountRule> { new() { Percent = 10m } };
        var item = list[0];
        item.Increase(5m);
        return list[0].Percent;
    }
}
