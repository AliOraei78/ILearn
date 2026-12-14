using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.DataProtection;

namespace ILearn.Accounts;

internal static class AccountAuthHandlers
{
    public static async Task<IResult> StartVerificationAsync(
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

    public static async Task<IResult> VerifyOtpAsync(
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

    public static async Task<IResult> SetPasswordAsync(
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

    public static async Task<IResult> UpdateProfileAsync(IFormCollection form, HttpContext context, IAccounts database)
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

    public static async Task<IResult> LoginAsync(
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
        return Results.LocalRedirect(AccountEndpoints.ReturnDestination(form["returnUrl"]));
    }
}
