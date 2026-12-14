using System;

namespace ShopCore.Api.Features.Orders.CSharp14Syntax;

public sealed class OrderChannelSyntax
{
    public string NormalizedChannel { get; set; } = "API";
}

public static class OrderSpanPrefixExtensions
{
    public static bool HasOrdPrefix(string value)
        => value.StartsWith("ORD:", StringComparison.Ordinal);
}
