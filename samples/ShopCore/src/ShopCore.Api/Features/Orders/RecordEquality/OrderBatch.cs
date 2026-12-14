using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.RecordEquality;

public sealed record OrderBatch(string BatchCode, List<long> OrderIds);
