using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab02InitialTests
{
    private sealed class StartedResponseFeature : IHttpResponseFeature
    {
        public int StatusCode { get; set; } = 200;
        public string? ReasonPhrase { get; set; }
        public IHeaderDictionary Headers { get; set; } = new HeaderDictionary();
        public Stream Body { get; set; } = new MemoryStream();
        public bool HasStarted => true;
        public void OnStarting(Func<object, Task> callback, object state) { }
        public void OnCompleted(Func<object, Task> callback, object state) { }
    }

    [Fact]
    public async Task UncheckedHandlerTriesToOverwriteStartedResponseTo500()
    {
        var features = new FeatureCollection();
        features.Set<IHttpResponseFeature>(new StartedResponseFeature());
        features.Set<IHttpResponseBodyFeature>(new StreamResponseBodyFeature(new MemoryStream()));
        var ctx = new DefaultHttpContext(features);

        var handler = new StreamExceptionHandler();
        bool handled = await handler.TryHandleAsync(ctx, new Exception("late fail"), CancellationToken.None);

        Assert.True(handled);
        Assert.Equal(1, handler.WrittenErrorResponses);
        Assert.Equal(500, ctx.Response.StatusCode);
    }
}
