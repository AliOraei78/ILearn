using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public static class ClientAbortStatusEndpoint
{
    public static IResult ExecuteSearch(CancellationToken requestAborted)
    {
        try
        {
            requestAborted.ThrowIfCancellationRequested();
            return TypedResults.Ok("done");
        }
        catch (Exception)
        {
            return TypedResults.StatusCode(StatusCodes.Status500InternalServerError);
        }
    }
}
