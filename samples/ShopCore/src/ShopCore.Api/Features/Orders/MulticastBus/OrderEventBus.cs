using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.MulticastBus;

public sealed class OrderEventBus
{
    public event Action<long>? OrderPlaced;

    public IReadOnlyList<Exception> Publish(long orderId)
    {
        OrderPlaced?.Invoke(orderId);
        return [];
    }
}
