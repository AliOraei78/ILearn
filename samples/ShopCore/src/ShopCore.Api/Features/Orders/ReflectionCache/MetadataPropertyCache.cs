using System;
using System.Linq;
using System.Reflection;

namespace ShopCore.Api.Features.Orders.ReflectionCache;

public static class MetadataPropertyCache
{
    public static string[] GetPublicPropertyNames(Type type)
        => type.GetProperties(BindingFlags.Public | BindingFlags.Instance)
               .Select(p => p.Name)
               .ToArray();
}
