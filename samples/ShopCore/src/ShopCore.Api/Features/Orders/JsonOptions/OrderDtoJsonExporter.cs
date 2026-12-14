using System;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonOptions;

public sealed record OrderExportDto(int Id, decimal Total);

public static class OrderDtoJsonExporter
{
    public static (string LastJson, long AllocatedBytes) ExportBatch(OrderExportDto dto, int rounds)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string last = "";
        for (int i = 0; i < rounds; i++)
        {
            var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web);
            last = JsonSerializer.Serialize(dto, opts);
        }
        return (last, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
