using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab02InitialTests
{
    [Fact]
    public async Task Blocking200MisrepresentsQueuedBackgroundJob()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        await AsyncReportStatusEndpoint.StartMonthlyExport("job-9").ExecuteAsync(ctx);
        Assert.Equal(200, ctx.Response.StatusCode);
    }
}
