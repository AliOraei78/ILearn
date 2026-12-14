using System.Linq;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab02InitialTests
{
    [Fact]
    public async Task UncheckedRetriesCreate10DuplicateOrdersUnderConcurrency()
    {
        var svc = new IdempotentOrderService();
        await Task.WhenAll(Enumerable.Range(0, 10)
            .Select(_ => Task.Run(() => svc.SubmitOrder("key-77", "{\"amount\":250}"))));

        Assert.Equal(10, svc.CreatedCount);
    }
}
