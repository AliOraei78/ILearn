using System;
using System.Threading.Tasks;
using System.Threading.Tasks.Sources;

namespace ShopCore.Api.Features.Orders.ValueTaskContract;

public sealed class ReusableRateValueTaskSource : IValueTaskSource<decimal>
{
    private ManualResetValueTaskSourceCore<decimal> _core;
    private bool _consumed;

    public ValueTask<decimal> CreateRateTask(decimal value)
    {
        _core.Reset();
        _consumed = false;
        _core.SetResult(value);
        return new ValueTask<decimal>(this, _core.Version);
    }

    public decimal GetResult(short token)
    {
        if (_consumed)
            throw new InvalidOperationException("Pool token version mismatch");
        _consumed = true;
        return _core.GetResult(token);
    }

    public ValueTaskSourceStatus GetStatus(short token) => _core.GetStatus(token);
    public void OnCompleted(Action<object?> continuation, object? state, short token, ValueTaskSourceOnCompletedFlags flags)
        => _core.OnCompleted(continuation, state, token, flags);
}

public static class ExchangeRateConsumer
{
    public static async Task<decimal> DoubleRateAsync(ValueTask<decimal> rateTask)
    {
        decimal first = await rateTask;
        decimal second = await rateTask;
        return first + second;
    }
}
