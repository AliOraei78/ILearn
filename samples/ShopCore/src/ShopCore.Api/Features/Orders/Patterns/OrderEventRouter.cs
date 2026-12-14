namespace ShopCore.Api.Features.Orders.Patterns;

public static class OrderEventRouter
{
    public static string Route(dynamic payload) => (string)payload.UnknownField;
}
