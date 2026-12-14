using System;

namespace ShopCore.Api.Features.Orders.StaticEventLeak;

public static class OrderNotificationBus
{
    public static event Action<string>? OrderAlert;
    public static void Emit(string msg) => OrderAlert?.Invoke(msg);
    public static void Detach(Action<string> handler) => OrderAlert -= handler;
}

public sealed class OrderObserver
{
    public OrderObserver() => OrderNotificationBus.OrderAlert += OnAlert;
    private void OnAlert(string msg) { }
}
