namespace ShopCore.Api.Features.Orders.PriorityDispatch;

public static class UrgentOrderDispatcher
{
    public static List<string> DrainTopUrgent(IEnumerable<(string Code, int Priority)> items, int take)
    {
        var queue = new Queue<string>();
        foreach (var (code, _) in items)
            queue.Enqueue(code);

        var result = new List<string>(take);
        while (result.Count < take && queue.TryDequeue(out string? next))
            result.Add(next);
        return result;
    }
}
