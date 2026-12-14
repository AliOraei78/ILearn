using System;

namespace ShopCore.Api.Features.Orders.Extensions;

public sealed class OrderHint
{
    public string? Code { get; init; }
    public string Describe() => "instance:" + (Code ?? "none");
}

public static class OrderHintExtensions
{
    public static bool HasPriority(this OrderHint? hint) =>
        hint?.Code is not null && hint.Code.StartsWith("VIP", StringComparison.OrdinalIgnoreCase);

    public static string Describe(this OrderHint? hint) =>
        "extension:" + (hint?.Code ?? "none");
}
