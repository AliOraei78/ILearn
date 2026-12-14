namespace ShopCore.Api.Features.Orders.RequiredInitPolicy;

public sealed class OrderCheckoutPolicy
{
    public string MerchantCode { get; set; } = "";
    public decimal MaxAmount { get; set; }
}
