using Microsoft.AspNetCore.Http.HttpResults;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab03InitialTests
{
    [Fact]
    public void UnfilteredCatchMisclassifiesClientDisconnectAs500ServerError()
    {
        using var cts = new CancellationTokenSource();
        cts.Cancel();

        var err = Assert.IsType<StatusCodeHttpResult>(ClientAbortStatusEndpoint.ExecuteSearch(cts.Token));
        Assert.Equal(500, err.StatusCode);
    }
}
