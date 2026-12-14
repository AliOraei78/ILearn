using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncStreamCancel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncStreamCancel;

public sealed class CSJ21Lab03InitialTests
{
    [Fact]
    public async Task MissingEnumeratorCancellationSilentlyIgnoresWithCancellation()
    {
        using var cts = new CancellationTokenSource();
        var seen = new List<long>();

        await foreach (long id in PaidOrderStreamService.StreamPaidOrderIdsAsync([10, 20, 30]).WithCancellation(cts.Token))
        {
            seen.Add(id);
            cts.Cancel();
        }

        Assert.Equal(3, seen.Count);
    }
}
