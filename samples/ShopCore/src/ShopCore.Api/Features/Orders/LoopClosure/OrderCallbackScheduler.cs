using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.LoopClosure;

public static class OrderCallbackScheduler
{
    public static int[] BuildCallbacks()
    {
        var funcs = new List<Func<int>>();
        for (int i = 0; i < 3; i++)
            funcs.Add(() => i);
        return funcs.Select(f => f()).ToArray();
    }
}
