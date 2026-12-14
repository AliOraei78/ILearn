namespace ShopCore.Api.Features.Orders.DefensiveCopy;

public struct OrderThresholdBox
{
    public decimal Limit { get; set; }
    public int Calls { get; private set; }

    public decimal ComputeCap()
    {
        Calls++;
        return Limit * 2m;
    }
}

public static class OrderThresholdEvaluator
{
    public static decimal DoubleLimit(in OrderThresholdBox box) => box.ComputeCap();
}
