using System;
using System.Collections.Generic;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonDoc;

public static class WebhookPayloadInspector
{
    public static (string? EventType, long AllocatedBytes) ExtractEventType(string json)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        var dict = JsonSerializer.Deserialize<Dictionary<string, object>>(json);
        string? value = dict is not null && dict.TryGetValue("eventType", out object? raw) ? raw.ToString() : null;
        return (value, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
