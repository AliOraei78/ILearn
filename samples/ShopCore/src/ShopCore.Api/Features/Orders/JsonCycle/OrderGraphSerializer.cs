using System.Collections.Generic;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonCycle;

public sealed class CircularOrder { public int Id { get; set; } public List<CircularItem> Items { get; set; } = []; }
public sealed class CircularItem { public int Id { get; set; } public CircularOrder? Order { get; set; } }

public static class OrderGraphSerializer
{
    public static string SerializeOrder(CircularOrder order)
        => JsonSerializer.Serialize(order);
}
