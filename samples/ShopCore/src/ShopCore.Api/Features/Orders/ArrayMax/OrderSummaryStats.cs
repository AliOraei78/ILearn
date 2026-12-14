namespace ShopCore.Api.Features.Orders.ArrayMax;

public static class OrderSummaryStats
{
    public static int? FindMaxOrNull(int[]? amounts)
    {
        if (amounts == null)
            return 0;

        int max = 0;
        foreach (int amount in amounts)
        {
            if (amount > max)
                max = amount;
        }
        return max;
    }
}
