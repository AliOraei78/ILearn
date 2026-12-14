using System.Linq;
using System.Threading;
using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab02InitialTests
{
    [Fact]
    public void CheckThenInsertRaceProducesMultipleCreatedResponsesUnderConcurrency()
    {
        var store = new OrderNumberStore();
        var results = new IResult[10];
        using var ready = new CountdownEvent(10);
        using var go = new ManualResetEventSlim(false);
        var threads = Enumerable.Range(0, 10).Select(i => new Thread(() =>
        {
            ready.Signal();
            go.Wait();
            results[i] = store.InsertWithUniqueGuard("INV-90");
        })).ToArray();

        foreach (var th in threads) th.Start();
        ready.Wait();
        go.Set();
        foreach (var th in threads) th.Join();

        int createdCount = results.Count(r => r.GetType().Name.StartsWith("Created"));
        Assert.True(createdCount > 1, $"Expected concurrent race duplicates (>1), got {createdCount}");
    }
}
