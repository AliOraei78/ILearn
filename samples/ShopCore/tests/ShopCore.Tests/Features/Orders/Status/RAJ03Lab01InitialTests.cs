using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab01InitialTests
{
    [Fact]
    public async Task EnvelopeAntiPatternMasksDeniedAccessBehind200Ok()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        await AuthStatusMapper.EvaluateAccess(false, false).ExecuteAsync(ctx);
        Assert.Equal(200, ctx.Response.StatusCode);
    }
}
