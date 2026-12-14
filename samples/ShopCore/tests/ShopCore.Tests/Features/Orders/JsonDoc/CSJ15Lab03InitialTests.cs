using System.Linq;
using ShopCore.Api.Features.Orders.JsonDoc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonDoc;

public sealed class CSJ15Lab03InitialTests
{
    [Fact]
    public void DeserializingWholeDictionaryAllocatesHeavyObjectGraphForSingleField()
    {
        string fields = string.Join(",", Enumerable.Range(0, 50).Select(i => $"\"f{i}\":{i}"));
        string json = "{\"eventType\":\"OrderPaid\"," + fields + "}";
        _ = WebhookPayloadInspector.ExtractEventType(json);

        var (evt, alloc) = WebhookPayloadInspector.ExtractEventType(json);
        Assert.Equal("OrderPaid", evt);
        Assert.True(alloc > 10_000, $"Expected >10KB Dictionary boxing allocation, got {alloc}");
    }
}
