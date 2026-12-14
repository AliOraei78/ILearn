namespace ShopCore.Api.Features.Orders.TwoSumLookup;

public static class OrderPairFinder
{
    public static bool TryFindTwoSum(int[] amounts, int target, out int first, out int second)
    {
        var seen = new Dictionary<int, int>();
        for (int i = 0; i < amounts.Length; i++)
            seen[amounts[i]] = i;

        for (int i = 0; i < amounts.Length; i++)
        {
            int need = target - amounts[i];
            if (seen.TryGetValue(need, out int matchIndex))
            {
                first = i;
                second = matchIndex;
                return true;
            }
        }

        first = -1;
        second = -1;
        return false;
    }
}
