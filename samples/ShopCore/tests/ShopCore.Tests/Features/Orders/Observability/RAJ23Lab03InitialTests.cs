using System.Net;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab03InitialTests
{
    [Fact]
    public void TrustingLeftmostSplitAcceptsSpoofedXForwardedForFromAttacker()
    {
        var trusted = new HashSet<IPAddress> { IPAddress.Parse("10.0.0.5") };
        string directSpoof = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("198.51.100.7"), "1.2.3.4", trusted);
        Assert.Equal("1.2.3.4", directSpoof);

        string leftmostSpoof = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("10.0.0.5"), "1.2.3.4, 203.0.113.9", trusted);
        Assert.Equal("1.2.3.4", leftmostSpoof);
    }
}
