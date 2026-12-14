namespace ShopCore.Api.Features.Orders.Variance;

public abstract record CatalogProduct(string Title);
public sealed record DigitalProduct(string Title) : CatalogProduct(Title);
public sealed record PhysicalProduct(string Title) : CatalogProduct(Title);

public static class ProductVarianceService
{
    public static void AssignThroughBaseArray()
    {
        CatalogProduct[] arr = new DigitalProduct[1];
        arr[0] = new PhysicalProduct("کیبورد");
    }
}
