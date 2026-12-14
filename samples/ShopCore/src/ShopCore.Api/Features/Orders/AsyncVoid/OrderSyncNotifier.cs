using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncVoid;

public static class OrderSyncNotifier
{
    public static async void SendNotification(Action<Exception> onUnhandled)
    {
        await Task.Yield();
        try
        {
            throw new InvalidOperationException("Gateway failure");
        }
        catch (Exception ex)
        {
            onUnhandled(ex);
        }
    }
}
