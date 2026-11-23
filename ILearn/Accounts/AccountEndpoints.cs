using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.DataProtection;

namespace ILearn.Accounts;

public static class AccountEndpoints
{
    public static string ReturnDestination(string? value) =>
        value is not null &&
        value.Split('?', '#')[0] is "/study" or "/lobby" or "/profile" or "/code-room" or "/interview" &&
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
                "register" or "forgot" or "resend" => await StartVerification(action, form, context, verification, protection),
                "verify" => await VerifyOtp(form, context, verification, protection),
                "password" => await SetPassword(form, context, database, verification),
                "profile" => await UpdateProfile(form, context, database),
                "login" => await Login(form, context, database, protection, Failure),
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

    static async Task<IResult> StartVerification(
        string action,
        IFormCollection form,
        HttpContext context,
        IEmailVerification verification,
        IDataProtectionProvider protection)
    {
        var email = action == "resend"
            ? AccountCookies.ReadPending(context, protection) ?? throw new ArgumentException("اول ایمیلت رو وارد کن.")
            : EmailAddress.Normalize(form["email"].ToString());
        AccountCookies.WritePending(context, protection, email);
        if (action != "resend") AccountCookies.WriteVerificationFlow(context, action);
        var name = action == "register" ? form["name"].ToString() : null;
        var avatar = action == "register"
            ? (form["avatar"].ToString() is { Length: > 0 } selected ? selected : "avatar-01")
            : null;
        var result = await verification.Start(email, name, avatar, context.Connection.RemoteIpAddress?.ToString() ?? "local");
        return Results.LocalRedirect(result.Delivered ? "/verify" : "/verify?error=delivery");
    }

    static async Task<IResult> VerifyOtp(
        IFormCollection form,
        HttpContext context,
        IEmailVerification verification,
        IDataProtectionProvider protection)
    {
        var email = AccountCookies.ReadPending(context, protection);
        if (email is null) return Results.LocalRedirect("/register");
        var token = await verification.Verify(email, form["code"].ToString());
        if (token is null) return Results.LocalRedirect("/verify?error=code");
        context.Response.Cookies.Delete(AccountCookies.PendingCookie);
        AccountCookies.WritePasswordGrant(context, token);
        return Results.LocalRedirect("/set-password");
    }

    static async Task<IResult> SetPassword(
        IFormCollection form,
        HttpContext context,
        IAccounts database,
        IEmailVerification verification)
    {
        if (form["password"] != form["confirmation"]) throw new ArgumentException("تکرار رمز یکسان نیست.");
        var token = context.Request.Cookies[AccountCookies.PasswordGrantCookie] ?? "";
        var result = await verification.SetPassword(token, form["password"].ToString());
        if (result is null) return Results.LocalRedirect("/set-password?error=expired");
        context.Response.Cookies.Delete(AccountCookies.PasswordGrantCookie);
        await context.SignOutAsync();
        if (result.Value.Initial)
        {
            await AccountCookies.SignIn(context, database, result.Value.Player);
            return Results.LocalRedirect("/study");
        }
        return Results.LocalRedirect("/login?reset=true");
    }

    static async Task<IResult> UpdateProfile(IFormCollection form, HttpContext context, IAccounts database)
    {
        if (context.User.Identity?.IsAuthenticated != true) return Results.Unauthorized();
        if (form["newPassword"] != form["confirmation"]) throw new ArgumentException("تکرار رمز تازه یکسان نیست.");
        var remember = (await context.AuthenticateAsync()).Properties?.IsPersistent == true;
        var player = await database.UpdateProfile(
            context.User.Session(),
            form["name"].ToString(),
            form["currentPassword"].ToString(),
            form["newPassword"].ToString());
        await database.RevokeSession(context.User.Session());
        await AccountCookies.SignIn(context, database, player, remember);
        return Results.LocalRedirect("/profile?saved=true");
    }

    static async Task<IResult> Login(
        IFormCollection form,
        HttpContext context,
        IAccounts database,
        IDataProtectionProvider protection,
        Func<string, IResult> failure)
    {
        var email = form["email"].ToString();
        AccountCookies.WriteLoginEmail(context, protection, email);
        var password = form["password"].ToString();
        var player = await database.Login(email, password, context.Connection.RemoteIpAddress?.ToString() ?? "local");
        if (player is null) return failure("error=credentials");
        try { PasswordPolicy.Validate(password); }
        catch (ArgumentException) { return Results.LocalRedirect("/forgot-password?weak=true"); }
        await AccountCookies.SignIn(context, database, player, form["remember"] == "true");
        context.Response.Cookies.Delete(AccountCookies.LoginEmailCookie);
        return Results.LocalRedirect(ReturnDestination(form["returnUrl"]));
    }
}
