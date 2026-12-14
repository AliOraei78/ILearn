using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.CollectionContract;

public static class OrderStreamEvaluator
{
    public static (bool Any, int Count) Inspect(IEnumerable<int> source)
        => (source.Any(), source.Count());
}
