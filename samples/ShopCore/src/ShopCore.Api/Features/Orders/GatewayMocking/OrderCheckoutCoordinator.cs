namespace ShopCore.Api.Features.Orders.GatewayMocking;

public interface IExternalChargeClient
{
    bool Charge(long orderId, decimal amount);
}

public interface IOrderReceiptStore
{
    void Save(long orderId, decimal amount);
}

public sealed class OrderCheckoutCoordinator(IExternalChargeClient gateway, IOrderReceiptStore receipts)
{
    public bool TryCompleteCheckout(long orderId, decimal amount)
    {
        if (!gateway.Charge(orderId, amount)) return false;
        if (orderId <= 0 || amount <= 0m) return false;
        receipts.Save(orderId, amount);
        return true;
    }
}
