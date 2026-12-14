using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public sealed class OrderNumberStore
{
    private readonly List<string> _codes = [];

    public IResult InsertWithUniqueGuard(string code)
    {
        if (_codes.Contains(code))
            return TypedResults.Conflict(new { title = "Duplicate code", code });

        Thread.Sleep(15);
        _codes.Add(code);
        return TypedResults.Created($"/api/codes/{code}", new { code });
    }
}
