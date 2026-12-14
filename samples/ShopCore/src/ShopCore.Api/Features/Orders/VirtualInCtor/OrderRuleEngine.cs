namespace ShopCore.Api.Features.Orders.VirtualInCtor;

public abstract class OrderRuleEngineBase
{
    public string InitialResult { get; }
    protected OrderRuleEngineBase()
    {
        InitialResult = BuildTag();
    }
    protected virtual string BuildTag() => "BASE";
}

public sealed class OrderRuleEngine : OrderRuleEngineBase
{
    private readonly string _tag;
    public OrderRuleEngine(string tag) { _tag = tag; }
    protected override string BuildTag() => _tag.ToUpperInvariant();
}
