using System;
using System.Text.RegularExpressions;

namespace ShopCore.Api.Features.Orders.GeneratedRegex;

public static partial class OrderTokenRegex
{
    public static (bool IsMatch, long AllocatedBytes) Validate(string input, int rounds = 1)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        bool match = false;
        for (int i = 0; i < rounds; i++)
            match = new Regex("^ORD:[0-9]+:(?:PAID|PENDING)$").IsMatch(input);
        return (match, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}
