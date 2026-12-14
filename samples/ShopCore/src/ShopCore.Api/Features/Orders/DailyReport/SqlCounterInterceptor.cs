// src/ShopCore.Api/Features/Orders/DailyReport/SqlCounterInterceptor.cs
using System.Data.Common;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace ShopCore.Api.Features.Orders.DailyReport;

public sealed class SqlCounterInterceptor : DbCommandInterceptor
{
    public int QueryCount;
    public void Reset() => Interlocked.Exchange(ref QueryCount, 0);

    public override InterceptionResult<DbDataReader> ReaderExecuting(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result)
    {
        Interlocked.Increment(ref QueryCount);
        return base.ReaderExecuting(command, eventData, result);
    }

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result, CancellationToken ct = default)
    {
        Interlocked.Increment(ref QueryCount);
        return base.ReaderExecutingAsync(command, eventData, result, ct);
    }

    public override InterceptionResult<object> ScalarExecuting(
        DbCommand command, CommandEventData eventData, InterceptionResult<object> result)
    {
        Interlocked.Increment(ref QueryCount);
        return base.ScalarExecuting(command, eventData, result);
    }

    public override ValueTask<InterceptionResult<object>> ScalarExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<object> result, CancellationToken ct = default)
    {
        Interlocked.Increment(ref QueryCount);
        return base.ScalarExecutingAsync(command, eventData, result, ct);
    }
}
