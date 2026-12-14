using System;

namespace ShopCore.Api.Features.Orders.PaymentIsp;

public interface IPaymentGateway
{
    string Authorize(decimal amount);
    string RefundOnline(string refId);
}

public sealed class CashOnDeliveryGateway : IPaymentGateway
{
    public string Authorize(decimal amount) => $"COD:{amount}";
    public string RefundOnline(string refId) => throw new NotSupportedException();
}
