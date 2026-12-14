using MediatR;

namespace ShopCore.Api.Features.Orders.Patterns;

public sealed record CalculateOrderTotalCommand(string Tier, decimal Amount) : IRequest<decimal>;

public sealed class CalculateOrderTotalHandler : IRequestHandler<CalculateOrderTotalCommand, decimal>
{
    public Task<decimal> Handle(CalculateOrderTotalCommand request, CancellationToken cancellationToken)
    {
        decimal total = request.Tier == "VIP" ? request.Amount * 0.80m : request.Amount * 0.95m;
        return Task.FromResult(total);
    }
}
