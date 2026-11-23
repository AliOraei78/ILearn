using System.Security.Claims;
using System.Security.Cryptography;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.DataProtection;

namespace ILearn.Accounts;

internal static class AccountCookies
{
    internal const string LoginEmailCookie = "ILearn.LoginEmail";
    internal const string PendingCookie = "ILearn.Pending";
    internal const string VerificationFlowCookie = "ILearn.VerificationFlow";
    internal const string PasswordGrantCookie = "ILearn.PasswordGrant";

    internal static string ReadLoginEmail(HttpContext context, IDataProtectionProvider protection)
    {
        try
        {
            return context.Request.Cookies[LoginEmailCookie] is string value
                ? protection.CreateProtector("ILearn.LoginEmail").Unprotect(value)
                : "";
        }
        catch (CryptographicException) { return ""; }
    }

    internal static void WriteLoginEmail(HttpContext context, IDataProtectionProvider protection, string email)
    {
        if (email.Length <= 254)
            context.Response.Cookies.Append(
                LoginEmailCookie,
                protection.CreateProtector("ILearn.LoginEmail").Protect(email),
                CookieOptions(context, TimeSpan.FromMinutes(15)));
    }

    internal static string? ReadPending(HttpContext context, IDataProtectionProvider protection)
    {
        try
        {
            return context.Request.Cookies[PendingCookie] is string value
                ? protection.CreateProtector("ILearn.PendingEmail").Unprotect(value)
                : null;
        }
        catch (CryptographicException) { return null; }
    }

    internal static void WritePending(HttpContext context, IDataProtectionProvider protection, string email) =>
        context.Response.Cookies.Append(
            PendingCookie,
            protection.CreateProtector("ILearn.PendingEmail").Protect(email),
            CookieOptions(context, TimeSpan.FromMinutes(15)));

    internal static void WriteVerificationFlow(HttpContext context, string action) =>
        context.Response.Cookies.Append(
            VerificationFlowCookie,
            action == "forgot" ? "recovery" : "register",
            CookieOptions(context, TimeSpan.FromMinutes(15)));

    internal static void WritePasswordGrant(HttpContext context, string token) =>
        context.Response.Cookies.Append(PasswordGrantCookie, token, CookieOptions(context, TimeSpan.FromMinutes(10)));

    internal static async Task SignIn(HttpContext context, IAccounts database, Player player, bool remember = false)
    {
        var session = await database.CreateSession(player.Id);
        var principal = new ClaimsPrincipal(new ClaimsIdentity(
        [
            new Claim(ClaimTypes.NameIdentifier, player.Id.ToString()),
            new Claim(ClaimTypes.Name, player.Name),
            new Claim("stamp", player.Stamp),
            new Claim("session", session.ToString())
        ], "Cookies"));
        await context.SignInAsync(principal, new AuthenticationProperties
        {
            IsPersistent = remember,
            ExpiresUtc = DateTimeOffset.UtcNow.AddDays(7)
        });
    }

    static CookieOptions CookieOptions(HttpContext context, TimeSpan maxAge) => new()
    {
        HttpOnly = true,
        Secure = context.Request.IsHttps,
        SameSite = SameSiteMode.Strict,
        Path = "/",
        MaxAge = maxAge
    };
}
