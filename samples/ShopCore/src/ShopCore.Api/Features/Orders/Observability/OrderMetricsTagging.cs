using System.Diagnostics.Metrics;

namespace ShopCore.Api.Features.Orders.Observability;

public static partial class OrderMetricsTagging
{
    private static readonly Meter OrderMeter = new("ShopCore.Api.Orders");
    private static readonly Counter<long> RequestCounter = OrderMeter.CreateCounter<long>("shopcore_requests_total");

    public static string NormalizeRouteTemplate(string rawPath) => rawPath;

    public static void RecordLowCardinalityMetric(string rawPath)
        => RequestCounter.Add(1, new KeyValuePair<string, object?>("route", NormalizeRouteTemplate(rawPath)));
}
