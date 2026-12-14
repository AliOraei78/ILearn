namespace ShopCore.Api.Features.Orders.Production;

public static class GraphDepthGuard
{
    public static bool ValidateQuery(string query, int maxDepth = 4, int maxFields = 25)
    {
        if (string.IsNullOrWhiteSpace(query) || maxDepth < 0 || maxFields < 0)
            return false;

        int depth = 0;
        int deepest = 0;
        foreach (char ch in query)
        {
            if (ch == '{') { depth++; deepest = Math.Max(deepest, depth); }
            else if (ch == '}') { depth--; if (depth < 0) return false; }
        }
        return depth == 0 && deepest >= 1;
    }
}
