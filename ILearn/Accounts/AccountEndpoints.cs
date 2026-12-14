using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.DataProtection;

namespace ILearn.Accounts;

public static class AccountEndpoints
{
    public static string ReturnDestination(string? value) =>
        value is not null &&
        value.Split('?', '#')[0] is "/study" or "/profile" &&
        !value.Contains('\\') &&
        !value.Any(char.IsControl)
            ? value
            : "/study";

    public static string LoginEmail(HttpContext context, IDataProtectionProvider protection) =>
        AccountCookies.ReadLoginEmail(context, protection);

    public static string? Pending(HttpContext context, IDataProtectionProvider protection) =>
        AccountCookies.ReadPending(context, protection);

    public static void MapAccounts(this WebApplication app)
    {
        app.MapPost("/auth/{action}", HandleAuth).RequireRateLimiting("login");
    }

    static async Task<IResult> HandleAuth(
        string action,
        HttpContext context,
        IAccounts database,
        IEmailVerification verification,
        IDataProtectionProvider protection)
    {
        if (!context.Request.HasFormContentType) return Results.BadRequest();
        IFormCollection form;
        try
        {
            await context.RequestServices.GetRequiredService<IAntiforgery>().ValidateRequestAsync(context);
            form = await context.Request.ReadFormAsync();
        }
        catch (AntiforgeryValidationException) { return Results.BadRequest(); }
        catch (BadHttpRequestException ex) { return Results.StatusCode(ex.StatusCode); }
        catch (InvalidDataException) { return Results.BadRequest(); }

        if (context.User.Identity?.IsAuthenticated != true && action is "profile" or "logout")
            return Results.LocalRedirect(action == "profile" ? "/login?returnUrl=/profile" : "/login");
        if (context.User.Identity?.IsAuthenticated == true && action is "login" or "register")
            return Results.LocalRedirect("/study");
        if (action == "logout")
        {
            await database.RevokeSession(context.User.Session());
            await context.SignOutAsync();
            return Results.LocalRedirect("/login");
        }

        var destination = action switch
        {
            "register" => "/register",
            "verify" or "resend" => "/verify",
            "forgot" => "/forgot-password",
            "password" => "/set-password",
            "profile" => "/profile",
            _ => "/login"
        };

        IResult Failure(string query) => Results.LocalRedirect(
            destination + "?" + query +
            (action == "login" ? "&returnUrl=" + Uri.EscapeDataString(ReturnDestination(form["returnUrl"])) : ""));

        try
        {
            return action switch
            {
                "register" or "forgot" or "resend" => await AccountAuthHandlers.StartVerificationAsync(action, form, context, verification, protection),
                "verify" => await AccountAuthHandlers.VerifyOtpAsync(form, context, verification, protection),
                "password" => await AccountAuthHandlers.SetPasswordAsync(form, context, database, verification),
                "profile" => await AccountAuthHandlers.UpdateProfileAsync(form, context, database),
                "login" => await AccountAuthHandlers.LoginAsync(form, context, database, protection, Failure),
                _ => Results.NotFound()
            };
        }
        catch (VerificationLimit limit)
        {
            context.Response.Headers.RetryAfter = limit.Seconds.ToString();
            return action == "login" ? Failure("wait=" + limit.Seconds) : Results.LocalRedirect("/verify?wait=" + limit.Seconds);
        }
        catch (ArgumentException ex) { return Failure("message=" + Uri.EscapeDataString(ex.Message)); }
        catch (DuplicateAccountException)
        {
            return Results.LocalRedirect(destination + "?message=" + Uri.EscapeDataString("این مشخصات قبلاً ثبت شده؛ اطلاعات رو بررسی کن."));
        }
        catch (AccountStorageException ex)
        {
            context.RequestServices.GetRequiredService<ILoggerFactory>()
                .CreateLogger("Accounts")
                .LogError(ex, "Account operation {Action} failed", action);
            return Failure("error=database");
        }
    }
}
