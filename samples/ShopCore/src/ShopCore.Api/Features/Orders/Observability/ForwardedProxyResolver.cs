using System.Net;

namespace ShopCore.Api.Features.Orders.Observability;

public static class ForwardedProxyResolver
{
    public static string ResolveClientIp(IPAddress remoteIp, string? xForwardedForHeader, IReadOnlySet<IPAddress> knownProxies)
    {
        if (string.IsNullOrWhiteSpace(xForwardedForHeader) || knownProxies.Count < 0)
            return remoteIp.ToString();

        return xForwardedForHeader.Split(',')[0].Trim();
    }
}
