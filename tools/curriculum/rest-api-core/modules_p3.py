from core_builder import (
    bug_line_act,
    choice_act,
    explain_act,
    fill_blank_act,
    interview_challenge,
    job_ready_meta,
    match_act,
    order_act,
    ra_unit,
    repair_act,
    rubric_item,
    session,
    workshop_act,
)


RAJ14 = ra_unit(
    14,
    3,
    "احراز هویت (401)، سطح دسترسی (403) و کالبدشکافی عمیق JWT",
    "تفاوت AuthN (401) و AuthZ (403)؛ کالبد JWT (Header.Payload.Signature و اینکه Payload رمزنگاری نیست)؛ HS256 vs RS256/JWKS؛ TokenValidationParameters و ClockSkew؛ حملهٔ alg:none و Key Confusion؛ مشکل ابطال JWT پیش از انقضا",
    "طراحی و اعتبارسنجی امن توکن‌های JWT بدون ریسک افشای داده حساس در Payload، جعل الگوریتم، یا خطای ساعت بین کانتینرها",
    "تقریباً در تمام مصاحبه‌های بک‌اند دربارهٔ JWT می‌پرسند: «آیا JWT رمزنگاری‌شده است؟» و «اگر کارمند را اخراج کردیم چطور JWT هنوز منقضی‌نشده‌اش را فوری باطل کنیم؟» این فصل در سه بخش کامل پاسخ می‌دهد.",
    prerequisites=["RAJ03", "RAJ06"],
    example="""
using System.Buffers.Text;
using System.Security.Cryptography;
using System.Text;

var headerJson = "{\\\"alg\\\":\\\"HS256\\\",\\\"typ\\\":\\\"JWT\\\"}";
var payloadJson = "{\\\"sub\\\":\\\"user-42\\\",\\\"role\\\":\\\"Agent\\\"}";

string h64 = Base64Url.EncodeToString(Encoding.UTF8.GetBytes(headerJson));
string p64 = Base64Url.EncodeToString(Encoding.UTF8.GetBytes(payloadJson));
string unsignedToken = $"{h64}.{p64}";

var key = Encoding.UTF8.GetBytes("super-secret-signing-key-32-chars!");
string sig64 = Base64Url.EncodeToString(HMACSHA256.HashData(key, Encoding.UTF8.GetBytes(unsignedToken)));

// هرکسی حتی بدون داشتن کلید امضا می‌تواند بخش وسط (Payload) را دکد کند!
var decodedPayload = Encoding.UTF8.GetString(Base64Url.DecodeFromChars(p64));
Console.WriteLine($"Decoded Payload (NOT encrypted!): {decodedPayload}");
Console.WriteLine($"Signed JWT segments=3, SigLen={sig64.Length}");
""",
    example_output="""
Decoded Payload (NOT encrypted!): {"sub":"user-42","role":"Agent"}
Signed JWT segments=3, SigLen=43
""",
    sessions=[
        session(
            "احراز هویت (`401`) در برابر دسترسی (`403`) و کالبد واقعی JWT",
            "تشخیص فرق امضای دیجیتال با رمزنگاری، خواندن ۳ بخش JWT و ممنوعیت گذاشتن اسرار درون Claimها",
            """> **به زبان ساده:** احراز هویت یعنی «کارت شناسایی‌ات را نشان بده» (`401`)، اما مجوز یعنی «با اینکه می‌شناسمت، کلید این اتاق را نداری» (`403`). توکن JWT فقط یک کارت امضاشده با مهر دیجیتال است و محتوای روی آن پنهان نیست!

### تفاوت AuthN و AuthZ به زبان دقیق HTTP

- **احراز هویت (Authentication — کد `401 Unauthorized`):** «تو کی هستی؟» کلاینت هیچ توکنی نفرستاده یا توکن جعلی/منقضی است (در ASP.NET Core این کار در `UseAuthentication()` انجام و نتیجه در `HttpContext.User` نوشته می‌شود).
- **مجوز دسترسی (Authorization — کد `403 Forbidden`):** «می‌شناسمت که علی هستی، اما نقشِ تو اجازهٔ حذف تیکت ندارد!»

### کالبد JWT (`Header.Payload.Signature`) — تفاوت `JWS` با `JWE` و Claims استاندارد

یک توکن متعارف **JWT** از نوع امضاشده (**JWS**) سه رشتهٔ جداشده با نقطه است (توکن‌های رمزنگاری‌شدهٔ JSON Web Encryption یا **JWE** پنج بخش دارند و برای محرمانگی بین سرویس‌ها استفاده می‌شوند):

1. **Header:** الگوریتم امضا (`HS256` یا `RS256`) و شناسهٔ کلید (`kid` برای شناسایی کلید هنگام چرخش کلیدها).
2. **Payload (Claims):** مشخصات استاندارد کاربر: **`sub`** (شناسهٔ یکتای کاربر)، **`iss`** (صادرکننده/Issuer)، **`aud`** (سرویس مقصد/Audience)، **`exp`** (زمان انقضا)، **`nbf`** (معتبر از)، **`iat`** (زمان صدور) و **`jti`** (شناسهٔ یکتای همین توکن برای ابطال!).
3. **Signature:** امضای رمزنگاری‌شده روی دو بخش اول تا کسی نتواند `Payload` را دستکاری کند.

**دام بزرگ تازه‌کارها:** در `JWS` معمولی، Payload صرفاً با **Base64Url** کدگذاری متنی شده است و **اصلاً رمزنگاری (Encrypt) نشده!** هر کسی که توکن را ببیند با یک کلیک آن را می‌خواند! بنابراین هرگز رمز عبور، شمارهٔ کارت، کدملی یا اطلاعات حساس محرمانه را درون JWT Payload نگذار!

### کلید متقارن (`HS256`) در برابر نامتقارن (`RS256 / ES256` + چرخش JWKS)

| الگوریتم | کلید ساخت و اعتبارسنجی | کاربرد درست در معماری |
| --- | --- | --- |
| **`HS256` (Symmetric)** | یک **کلید مخفی مشترک** هم برای ساخت و هم برای بررسی | ساده برای یک سرویس واحد؛ خطرناک بین چند میکروسرویس چون هر سرویسی که کلید را دارد می‌تواند خودش توکن جعل کند! |
| **`RS256/ES256` (Asymmetric)** | ساخت توکن با **Private Key** (فقط در Auth Server) و بررسی با **Public Key / `/.well-known/jwks.json`** در سرویس‌های دیگر | استاندارد میکروسرویس‌ها و OIDC (OpenID Connect؛ احراز هویت روی OAuth 2.0 که در فصل ۱۵ می‌بینی)؛ هنگام **Key Rotation** کلید عمومی جدید با `kid` تازه در **JWKS (`JSON Web Key Set`: سند عمومی کلیدهای تایید امضا)** منتشر می‌شود تا بدون قطعی نشست جایگزین شود |

- **نگهداری امن رمز عبور کاربران پیش از صدور JWT:** پیش از صدور توکن هنگام ثبت‌نام و ورود، هرگز رمز عبور کاربر را نه خام نگه دار و نه با هش سریع `SHA-256`؛ همیشه از **`PasswordHasher<TUser>`** در ASP.NET Core Identity یا توابع کُندِ دارای نمک مانند **`Argon2id`** / **`BCrypt`** استفاده کن تا حملهٔ کشف رمز آفلاین با GPU خنثی شود.

### انتخاب سریع بین Cookie Auth و JWT Bearer

| سازوکار احراز هویت | بهترین جایگاه استفاده | خطر اصلی و محافظت لازم |
| --- | --- | --- |
| **Cookie (`HttpOnly; SameSite`)** | مرورگر وب هم‌دامنه یا الگوی BFF (سایت اصلی) | در برابر XSS امن‌تر است (`HttpOnly`)؛ نیاز به حفاظت **CSRF** (`SameSite` / Antiforgery) دارد |
| **JWT Bearer (`Authorization: Bearer`)** | اپلیکیشن موبایل، شریک تجاری و میکروسرویس‌های Stateless | مستعد **XSS** در `localStorage` و دشواری ابطال پیش از انقضا (کوتاه‌عمر + `jti`)؛ نیاز به CSRF ندارد |""",
            """
// هشدار مصاحبه: تفاوت رمزنگاری (Encryption) با امضای دیجیتال (Signing):
var claimsInToken = new Dictionary<string, string>
{
    ["sub"] = "user-9",
    ["role"] = "SupportAgent",
    ["tenantId"] = "org-4"
    // ممنوع: ["nationalId"] یا ["password"] یا ["apiSecret"]
};

Console.WriteLine($"Safe claims count={claimsInToken.Count}, ContainsSecret=False");
""",
            """
Safe claims count=3, ContainsSecret=False
""",
            "قرار دادن رمز عبور یا اطلاعات شخصی محرمانه درون Claims توکن JWT به گمان اینکه Base64 آن را مخفی می‌کند، یا اشتراک کلید `HS256` بین ۲۰ سرویس بیرونی.",
            "با زبان خودت توضیح بده اگر یک کلاینت بخش Payload توکن JWT را در `jwt.io` ویرایش کند و نقش `User` را به `Admin` تغییر دهد چرا سرور توکن را رد می‌کند، و در عوض چه خطری با خوانده شدن همان Payload وجود دارد.",
            "تضمین دستکاری‌ناپذیری توسط بخش سوم (Signature) در برابر خوانا بودنِ آزاد متن Payload با Base64Url.",
            ["raj14-payload-choice"],
            resume_index=0,
            after_text="""حالا اگر امضا وجود داشته باشد اما تنظیمات سمت سرور درست قفل نشوند، هکرها با حملات کلاسیک `alg: none` یا `Key Confusion` از تایید آن رد می‌شوند!""",
        ),
        session(
            "`TokenValidationParameters`، دام `ClockSkew`، و حملات `alg: none` و Key Confusion",
            "پیکربندی سخت‌گیرانهٔ JwtBearerOptions در .NET و پیشگیری از پذیرش توکن منقضی یا جعلی",
            """### پیش‌فرض خطرناک در `JwtBearer`: داستان ۵ دقیقهٔ `ClockSkew`!

در پیکربندی **`JwtBearerOptions`** در ASP.NET Core، پارامتر `TokenValidationParameters.ClockSkew` به صورت پیش‌فرض برابر **`TimeSpan.FromMinutes(5)`** است (برای جبران اختلاف ساعت سرورها).

**باگ واقعی مصاحبه:** برنامه‌نویسی Access Token با عمر کوتاهِ **۲ دقیقه** می‌سازد و فکر می‌کند بعد از ۲ دقیقه کاربر بیرون می‌افتد، اما تا **۷ دقیقه (`2 + 5`)** توکن همچنان معتبر می‌ماند! همیشه `ClockSkew = TimeSpan.FromSeconds(15)` (یا **`TimeSpan.Zero`** اگر سرورها با **NTP (`Network Time Protocol`: پروتکل همگام‌سازی ساعت سرورها)** هم‌ساعتند تا دقیق‌ترین برش انقضا حاصل شود) بگذار.

**نکتهٔ کتابخانه‌ای `.NET 8/9/10`:** پیاده‌سازی مدرن و سریع پیش‌فرض مایکروسافت **`JsonWebTokenHandler` / `JsonWebToken`** (`Microsoft.IdentityModel.JsonWebTokens`) است که جایگزین `JwtSecurityTokenHandler` / `JwtSecurityToken` قدیمی و پرمصرف در حافظه شده است!

### پنج قفل اجباری `TokenValidationParameters` و تلهٔ `MapInboundClaims = false`

در ASP.NET Core کلاس پیش‌فرض JWT به نام تاریخیِ وراثتی، Claim سادهٔ `"sub"` را به رشتهٔ طولانی XML یعنی `ClaimTypes.NameIdentifier` و `"role"` را به XML URI تبدیل می‌کند؛ مگر اینکه صریح بنویسی **`MapInboundClaims = false`** تا Claimها با همان نام اصلی (`sub`, `role`, `jti`) خوانده شوند!

نکتهٔ تکمیلی: با `MapInboundClaims = false` باید **`RoleClaimType = "role"`** و **`NameClaimType = "sub"`** را هم تنظیم کنی تا `[Authorize(Roles = "Admin")]` و `User.IsInRole` همچنان کار کنند. همچنین برای کنترل لیست سیاه **`jti`** در Redis، از رویداد **`JwtBearerEvents.OnTokenValidated`** استفاده می‌کنیم:

```csharp
builder.Services.AddAuthentication().AddJwtBearer(options =>
{
    options.MapInboundClaims = false; // حفظ نام‌های استاندارد sub, role, jti بدون تبدیل XML!
    options.Audience = "ticketing-api"; // یا تعیین ValidAudience؛ و Authority = "https://auth.ticketing.ir"
    options.TokenValidationParameters = new TokenValidationParameters
    {
        ValidateIssuer = true,
        ValidateAudience = true, // جلوگیری از پذیرش توکن صادرشده برای یک سرویس دیگر
        ValidateLifetime = true,
        ValidateIssuerSigningKey = true,
        RoleClaimType = "role",
        NameClaimType = "sub",
        ValidAlgorithms = [SecurityAlgorithms.RsaSha256], // بستن حملهٔ Key Confusion و alg:none!
        ClockSkew = TimeSpan.FromSeconds(30)
    };
    options.Events = new JwtBearerEvents
    {
        OnTokenValidated = async ctx => { /* if (await denyList.ExistsAsync(jti)) ctx.Fail("Revoked"); */ }
    };
});
```

```output
// خروجی ساختار: تمام ۵ قفل اعتبارسنجی به همراه حفظ نام اصلی Claimها فعال است
```

### شرح دو حملهٔ مشهور JWT در مصاحبه

1. **حملهٔ `alg: none`:** مهاجم Header توکن را به `{"alg":"none"}` تغییر داده و بخش امضا را خالی می‌گذارد؛ کتابخانه‌های بدپیکربندی‌شده امضا را اصلاً چک نمی‌کردند و توکن ادمین جعلی را می‌پذیرفتند!
2. **حملهٔ Key Confusion (تبدیل `RS256` به `HS256`):** مهاجم کلید عمومیِ `Public Key` سرور را برمی‌دارد (که همه‌جا هست!) و هدر را عوض کرده با همان Public Key به‌عنوان کلیدِ مخفی `HS256` توکن امضا می‌کند؛ اگر سرور `ValidAlgorithms` را محدود نکرده باشد گول می‌خورد!""",
            """
// محاسبهٔ زمان واقعی پایان اعتبار JWT با توجه به پیش‌فرض ClockSkew در .NET:
var issuedAt = new DateTimeOffset(2026, 6, 1, 10, 0, 0, TimeSpan.Zero);
var expires = issuedAt.AddMinutes(3);
var defaultSkew = TimeSpan.FromMinutes(5);
var actualCutoffWithDefault = expires + defaultSkew;

Console.WriteLine($"Configured exp={expires:HH:mm}, Accepted until default skew={actualCutoffWithDefault:HH:mm}");
""",
            """
Configured exp=10:03, Accepted until default skew=10:08
""",
            "روشن نگذاشتن `ValidateAudience = true` (که اجازه می‌دهد توکنِ سرویس دیگر وارد API تو شود)، رها کردن `ClockSkew` روی پیش‌فرض ۵ دقیقه‌ای، یا ننوشتن `ValidAlgorithms`.",
            "بگو چرا اگر در یک پروژه چند سرویس مجزا از یک Auth Server مشترک توکن بگیرند و `ValidateAudience = false` باشد خطرناک است.",
            "امکان بازپخش توکنِ صادرشده برای اپلیکیشن/سرویس A داخل API حساس B (Token Substitution / Cross-Service Token Reuse).",
            ["raj14-validation-bug"],
            resume_index=1,
            after_text="""سؤال نهایی و پرتکرار مصاحبهٔ JWT: اگر یک JWT دست هکر بیفتد یا کاربری لاگ‌اوت کند و ۵۵ دقیقه تا انقضای `exp` مانده باشد، چطور فوری باطلش کنیم؟""",
        ),
        session(
            "معضل ابطال پیش از انقضای JWT (Stateless vs Revocation)",
            "طراحی عمر کوتاه Access Token، لیست سیاه (`jti`) در Redis یا `SecurityStamp` و مدیریت تغییر دسترسی",
            """### تناقض بنیادی JWT: Stateless بودن یعنی سرور یادش نمی‌ماند!

تا زمانی که JWT کاملاً بدون وضعیت (Stateless) و صرفاً با امضا چک شود، حتی اگر کاربر دکمهٔ «خروج از همهٔ دستگاه‌ها» را بزند یا حسابش قفل شود، آن JWT تا زمان `exp` خودش همچنان در همهٔ سرورها کار می‌کند!

### سه راه حل صنعتی برای مشکل باطل کردن (Revocation) JWT

1. **عمر بسیار کوتاه Access Token (۵ تا ۱۵ دقیقه) + Refresh Token ذخیره‌شده در سرور:** این پایهٔ اصلی تمام سیستم‌هاست؛ بنابراین پنجرهٔ خطرِ توکنِ سرقت‌شده بسیار کوچک است.
2. **Blacklist / DenyList در Redis با کلید `jti` (شناسهٔ یکتای توکن):** هنگام صدور توکن با ثابت **`new Claim(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString())`** شناسهٔ یکتا می‌گذاریم، و هنگام Logout یا مسدودسازی کارمند، آن `jti` را با `TTL = زمان باقی‌مانده تا exp` در Redis ثبت می‌کنیم تا در `OnTokenValidated` بلافاصله `401` بگیرد.
3. **استفاده از `TokenVersion` / `SecurityStamp` (در تغییر رمز یا Role):** هر کاربر یک شمارهٔ نسخه دارد که هم درون JWT است و هم در کش Redis؛ با افزایش این عدد هنگام تغییر رمز، کل توکن‌های قبلی آن کاربر فوراً بی‌اعتبار می‌شوند.

- **نکتهٔ مهم مصاحبه:** اگر لازم است برای *تک‌تک* درخواست‌ها به جدول `Users` دیتابیس کوئری بزنی تا بفهمی توکن معتبر است یا نه، عملاً مزیت Stateless بودن JWT را از دست داده‌ای؛ فقط چک کش سبک Redis برای Revocation و عمر کوتاه Access Token بهترین توازن است.""",
            """
// پیاده‌سازی سبک DenyList در Redis / حافظه با استفاده از شناسه jti و عمر باقی‌مانده:
var revokedJti = new HashSet<string>(StringComparer.Ordinal) { "jti-compromised-99" };

Console.WriteLine("Token jti-normal-12 active=" + IsActive("jti-normal-12", revokedJti));
Console.WriteLine("Token jti-compromised-99 active=" + IsActive("jti-compromised-99", revokedJti));

static bool IsActive(string jti, HashSet<string> denyList) => !denyList.Contains(jti);
""",
            """
Token jti-normal-12 active=True
Token jti-compromised-99 active=False
""",
            "صدور Access Token با عمر ۳۰ روزه، یا پاک کردن توکن فقط در `localStorage` مرورگر هنگام Logout بدون هیچ راهی برای باطل کردن آن در سرور هنگام خطر.",
            "بگو چطور `TTL` کلیدِ لیست سیاه `jti` در Redis باعث می‌شود اندازهٔ حافظهٔ Redis هرگز تا ابد رشد نکند.",
            "منقضی شدن خودکار رکورد سیاه‌لیست دقیقاً همان لحظه‌ای که زمان `exp` خودِ JWT به پایان می‌رسد و دیگر به سرور پذیرفته نمی‌شود.",
            ["raj14-revocation-choice"],
            resume_index=2,
            after_text="""دقیقاً همین عمر کوتاه Access Token ما را به فصل ۱۵ هدایت می‌کند: **معماری امن OAuth 2.0 / PKCE و چرخش (Rotation) امن Refresh Token**.""",
        ),
    ],
    activities=[
        choice_act(
            "raj14-payload-choice",
            "کالبدشکافی امنیتی توکن در مصاحبه",
            "کدام جمله دربارهٔ امنیت توکن‌های JWT معمولی (JWS امضاشده با `HS256` یا `RS256`) کاملاً درست است؟",
            [
                "هر سه بخش توکن JWT به‌طور پیش‌فرض با AES رمزنگاری شده‌اند پس قرار دادن رمز عبور در آن کاملاً ایمن است",
                "وقتی کاربری لاگین است ولی مجوز نقش ادمین را برای حذف تیکت ندارد، استاندارد HTTP کد `401 Unauthorized` می‌خواهد",
                "بین ۵ میکروسرویس مجزا استفاده از کلید مشترک `HS256` همیشه امن‌تر از کلید نامتقارن `RS256` و JWKS است",
                "بخش Payload با `Base64Url` خوانده می‌شود ولی بدون کلید امضای سرور قابل دستکاری نیست",
            ],
            [3],
            [
                "JWS استاندارد رمزنگاری نشده است؛ فقط Base64Url است و هر کس توکن را داشته باشد تمام Claims را می‌خواند!",
                "کاربر احراز هویت شده ولی فاقد مجوز باید `403 Forbidden` بگیرد، نه `401`.",
                "در معماری چندسرویسی با `HS256` کلید امضا همه‌جا پخش می‌شود و ریسک جعل افزایش می‌یابد؛ استاندارد `RS256/ES256` است.",
                "",
            ],
            "بین امضا شدن برای جلوگیری از دستکاری (Integrity) و رمزنگاری شدن برای پنهان‌سازی (Confidentiality) فرق بگذار.",
            "در JWT معمولی (JWS) داده‌های Payload با Base64Url کدگذاری شده‌اند (نه رمزنگاری!) بنابراین خوانا هستند اما بخش Signature مانع دستکاری آن‌ها توسط غیر می‌شود.",
        ),
        bug_line_act(
            "raj14-validation-bug",
            "تشخیص باگ تلورانس ساعت و تمدید ناخواستهٔ عمر توکن",
            "توسعه‌دهنده‌ای می‌خواست Access Token دقیقاً پس از ۲ دقیقه منقضی شود؛ کدام خط از این تنظیمات باعث می‌شود توکن تا ۵ دقیقه بعد از انقضا همچنان کار کند؟",
            """
options.TokenValidationParameters = new TokenValidationParameters
{
    ValidateIssuer = true,
    ValidateAudience = true,
    ValidateLifetime = true,
    ValidateIssuerSigningKey = true,
    ClockSkew = TimeSpan.FromMinutes(5)
};
""",
            7,
            "این فیلد تلورانس اختلاف ساعت بین سرورهاست و مستقیماً به زمان انقضای `exp` اضافه می‌شود.",
            "مقدار ۵ دقیقه‌ای `ClockSkew` (که متاسفانه پیش‌فرض کتابخانه هم هست) ۵ دقیقه به زمان `exp` اضافه می‌کند؛ باید روی `TimeSpan.Zero` تا `TimeSpan.FromSeconds(30)` تنظیم و حتماً `ValidAlgorithms` نیز مشخص شود.",
            "ClockSkew = TimeSpan.FromSeconds(15), ValidAlgorithms = [SecurityAlgorithms.RsaSha256]",
        ),
        choice_act(
            "raj14-revocation-choice",
            "ابطال فوری توکن پس از خروج یا مسدودسازی کاربر",
            "حساب کارمندی به دلیل نقض امنیتی قفل شده اما Access Token او هنوز ۴۰ دقیقه تا انقضا وقت دارد. بهترین معماری عملی برای بستن فوری دسترسی بدون تخریب مزایای JWT چیست؟",
            [
                "تغییر کل کلید خصوصی `Private Key` سرور که همهٔ ده‌هزار کاربر دیگر هم فوری بیرون بیفتند",
                "خواندن کل جدول `Users` و مجوزها در دیتابیس رابطه‌ای به ازای هر تک‌فایل عکس و درخواست GET",
                "چک `jti` یا `TokenVersion` در Redis همراه Access Token کوتاه‌عمر",
                "درخواست مودبانه از اپلیکیشن مرورگر کاربر در فرانت‌اند که خودش توکن را از `localStorage` پاک کند",
            ],
            [2],
            [
                "تغییر کلید امضا تمام کاربران بی‌گناه کل سیستم را یک‌جا قطع می‌کند!",
                "پرس‌وجوی کامل از دیتابیس روی هر درخواستِ یکپارچه عملاً سیستم تو را کاملاً Stateful و کند می‌کند.",
                "",
                "اگر مهاجم توکن را سرقت کرده باشد هرگز به Logout مرورگر واقعی توجه نمی‌کند و مستقیم با API حرف می‌زند!",
            ],
            "راه‌حل باید فقط کاربر مسدودشده را با هزینهٔ کم در کش حافظهٔ توزیع‌شده هدف بگیرد و خودبه‌خود پاک شود.",
            "نگهداری `jti`های باطل‌شده یا `SecurityStamp` در Redis (با TTL محدود تا انقضای توکن) همراه عمر کوتاه ۵–۱۵ دقیقه‌ای Access Token استاندارد صنعتی است.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="پیکربندی ایمن احراز هویت JWT در برابر حملات `alg:none`، Key Confusion، باگ ۵ دقیقه‌ای `ClockSkew`، نشت اسرار در Payload و ناتوانی در ابطال توکن کاربر مسدودشده.",
        when_not_to_use="در اپلیکیشن تک‌دامنه‌ای وب‌محور که تمام فرانت‌اند و بک‌اند روی یک دامنهٔ واحد هستند، کوکیِ Session امضاشده (`Cookie Authentication`) ساده، کوچک و بسیار راحت‌تر برای ابطال آنی است تا پیاده‌سازی JWT.",
        prerequisites_note="مبتنی بر تفکیک `401` و `403` (`RAJ03`) و ترتیب `UseAuthentication` در پایپ‌لاین (`RAJ06`).",
        review_deep_summary="`401` یعنی ناشناس (Authentication) و `403` یعنی فاقد مجوز (Authorization). در JWS، بخش Payload فقط Base64Url شده و رمزنگاری نیست؛ پس هرگز Secret نگذار. در چند میکروسرویس همیشه `RS256/ES256` (کلید عمومی/JWKS) به‌جای `HS256` بگذار. همهٔ فلگ‌های `TokenValidationParameters` از جمله `ValidateAudience` و `ValidAlgorithms` را فعال و `ClockSkew` را کوچک کن. برای Revocation، عمر Access Token را کوتاه (۵–۱۵ دقیقه) و `jti` را در Redis DenyList بگذار.",
        red_flags=[
            "ادعای اینکه داده‌های وسط JWT (`Payload`) رمزنگاری شده‌اند پس کسی نمی‌تواند بخواندشان",
            "رها کردن `ValidateAudience = false` یا `ClockSkew` ۵ دقیقه‌ای روی توکن‌های کوتاه‌عمر",
            "پیشنهاد فقط پاک کردن توکن در مرورگر کلاینت به عنوان راه‌حل بستن دسترسی کارمند اخراج‌شده",
        ],
        project_checklist=[
            "پیکربندی `JwtBearer` در **Ticketing API** را با ۵ قفل `ValidateIssuer`، `ValidateAudience`، `ValidateLifetime`، `ValidateIssuerSigningKey`، `ValidAlgorithms` و `ClockSkew <= 30s` چک کن.",
            "یک `jti` DenyList سبک روی کش یا متد کمکی ابطال بنویس و مطمئن شو هیچ اطلاعات حساسی داخل Claims کاربر قرار نمی‌گیرد.",
        ],
        interview=interview_challenge(
            "ممیزی کامل امنیت JWT: ابطال توکن، کلید متقارن vs نامتقارن و تله‌های پیکربندی",
            "شرکتی برای Auth از JWT با کلید مشترک `HS256` با عمر ۲۴ ساعت استفاده می‌کند، `ValidateAudience` را برای راحتی غیرفعال کرده، رمز کارمندان را با نام سرویس در Claim گذاشته و می‌گوید: «چون JWT رمزنگاری‌شده است، مشکلی ندارد و هنگام اخراج فقط در فرانت‌اند Logout می‌زنیم!» چند ایراد بحرانی می‌بینی و چگونه این معماری را اصلاح می‌کنی؟",
            """
// Audited weak JWT config:
ValidateAudience = false,
IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes("shared-across-10-services")),
// AccessToken expiry: 24 hours, contains sensitive user fields
""",
            [
                "اگر سرور هنگام ساخت توکن عمر Access Token را ۵ دقیقه بگذارد، چرا هنوز در حالت پیش‌فرض ASP.NET Core کاربر می‌تواند در دقیقهٔ هشتم هم وارد API شود؟",
            ],
            "۵ ایراد جدی وجود دارد: ۱) **JWT رمزنگاری نیست!** Payload صرفاً Base64Url کدگذاری شده و هر کسی با توکن می‌تواند داده‌های حساس را بخواند (باید فقط `sub` و حداقل Claimهای لازم را گذاشت)؛ ۲) **عمر ۲۴ ساعته و Logout فقط در کلاینت:** اگر توکن سرقت شود یا کارمندی اخراج گردد تا ۲۴ ساعت دسترسی دارد؛ باید عمر Access Token را ۵–۱۵ دقیقه کرد، از Refresh Token امن استفاده نمود و برای ابطال فوری از `jti` / `SecurityStamp` DenyList در Redis با TTL تا پایان `exp` بهره برد؛ ۳) **`HS256` مشترک بین چند سرویس:** هر سرویسی می‌تواند توکن جعلی صادر کند؛ باید **`RS256`/`ES256`** با Private Key در Auth Server و Public Key (JWKS) در APIها استفاده کرد؛ ۴) **`ValidateAudience = false`:** توکن سایر اپ‌ها پذیرفته می‌شود؛ ۵) **`ValidAlgorithms`** برای بستن Key Confusion تنظیم نشده و دربارهٔ سؤال پیگیری، پیش‌فرض `ClockSkew` در ASP.NET Core **۵ دقیقه** است (۵ + ۵ = ۱۰ دقیقه اعتبار واقعی)، پس باید به مثلاً ۱۵ ثانیه یا `TimeSpan.Zero` کاهش یابد.",
            [
                rubric_item("رد باور غلط «رمزنگاری بودن Payload» و حذف داده‌های حساس + مقایسه RS256/JWKS در برابر HS256", 35, "تایید اینکه Base64Url از خوانده شدن Payload جلوگیری می‌کند"),
                rubric_item("حل مشکل ابطال فوری (Access Token کوتاه‌عمر + Redis `jti`/Stamp DenyList با TTL)", 35, "توجیه اینکه تغییر رمز یا پاک کردن توکن در مرورگر خودش JWTهای فعال را می‌سوزاند"),
                rubric_item("آگاهی از پیش‌فرض ۵ دقیقه‌ای `ClockSkew`، الزام `ValidateAudience` و `ValidAlgorithms`", 30, ""),
            ],
        ),
    ),
)


RAJ15 = ra_unit(
    15,
    3,
    "جریان‌های OAuth 2.0 / OIDC و معماری امن Refresh Token Rotation",
    "تفاوت OIDC (احراز هویت) و OAuth 2.0 (اجازهٔ دسترسی)؛ Authorization Code + PKCE در برابر جریان منسوخ Implicit؛ Client Credentials بین سرویس‌ها؛ محل نگهداری توکن (HttpOnly; Secure; SameSite=Strict Cookie vs localStorage XSS)؛ Refresh Token Rotation و Reuse Detection",
    "حذف خطرات سرقت توکن با XSS و طراحی چرخهٔ تمدید خودکار نشست همراه کشف نفوذ در زمان واقعی (Reuse Detection)",
    "وقتی عمر Access Token را کوتاه می‌کنیم (۱۰ دقیقه)، باید با **Refresh Token** آن را تمدید کنیم. مصاحبه‌گر دقیقاً می‌پرسد: «این Refresh Token را کجا نگه می‌داری و اگر دزدیده و استفاده شد چطور کل نشست مهاجم و قربانی را فوری باطل می‌کنی؟»",
    prerequisites=["RAJ14"],
    example="""
// شبیه‌سازی کامل چرخش Refresh Token و کشف استفادهٔ تکراری (Reuse Detection):
var family = new RefreshTokenFamily();
string rt1 = family.IssueInitial();
var useOk = family.Rotate(rt1);           // کاربر واقعی rt1 را به rt2 تبدیل می‌کند
var attackerReuse = family.Rotate(rt1);   // مهاجم که rt1 قدیمی را دزدیده بود دوباره تلاش می‌کند!
var victimAfterBreach = family.Rotate(useOk.NewToken!); // کل خانواده سوخته است!

Console.WriteLine($"Legitimate rotate ok={useOk.Success} (Issued rt2)");
Console.WriteLine($"Attacker reuse rt1 ok={attackerReuse.Success} -> RevokedFamily={family.IsRevoked}");
Console.WriteLine($"Victim next rotate with rt2 ok={victimAfterBreach.Success} (Forced re-login)");

sealed class RefreshTokenFamily
{
    public bool IsRevoked { get; private set; }
    readonly HashSet<string> _used = [];
    string? _active;
    int _seq = 1;

    public string IssueInitial() => _active = $"rt-{_seq++}";

    public (bool Success, string? NewToken) Rotate(string presented)
    {
        if (IsRevoked) return (false, null);
        if (_used.Contains(presented)) { IsRevoked = true; _active = null; return (false, null); } // Reuse Detected!
        if (presented != _active) return (false, null);
        _used.Add(presented);
        _active = $"rt-{_seq++}";
        return (true, _active);
    }
}
""",
    example_output="""
Legitimate rotate ok=True (Issued rt2)
Attacker reuse rt1 ok=False -> RevokedFamily=True
Victim next rotate with rt2 ok=False (Forced re-login)
""",
    sessions=[
        session(
            "OIDC در برابر OAuth 2.0 و چرایی مرگ جریان Implicit به نفع PKCE",
            "تشخیص کاربرد Authorization Code + PKCE برای وب و موبایل و Client Credentials برای سرویس-به-سرویس",
            """### فرق OAuth 2.0 و OpenID Connect (OIDC) در یک جمله

- **OAuth 2.0** پروتکل **اجازهٔ دسترسی (Delegated Authorization)** است (`Access Token`): مثل دادن کلید اتاق هتل به سرویس نظافت بدون دادن کارت شناسایی صاحب اتاق!
- **OpenID Connect (OIDC)** یک لایه روی OAuth 2.0 است که **`ID Token`** می‌سازد تا **هویت کاربر (Authentication)** را دقیق احراز کند.

### چهار نقش و جریان دقیق **Authorization Code + PKCE**

1. **Client App (مرورگر/موبایل):** یک رشتهٔ تصادفی محرمانه به نام `code_verifier` می‌سازد و هشِ Base64Url آن (`code_challenge`) را می‌فرستد.
2. **Resource Owner (کاربر) <-> Authorization Server (سرور هویت):** کاربر در صفحهٔ امن Auth Server لاگین می‌کند و Auth Server تنها یک **`authorization_code`** کوتاه‌عمر به کلاینت برمی‌گرداند.
3. **Client <-> Auth Server (`/token`):** کلاینت `code` را همراه با `code_verifier` اصلی می‌فرستد تا **`Access Token`** (و در صورت مجوز `ID Token` / `Refresh Token`) بگیرد.
4. **Client <-> Resource Server (API تیکتینگ):** فراخوانی APIها با سربرگ `Authorization: Bearer <access_token>`.

### جریان‌های استاندارد در مصاحبه

1. **Authorization Code + PKCE (`Proof Key for Code Exchange`: اثبات مالکیت کد میانی در گردش اوآث — استاندارد امروزی برای SPA و موبایل):** جریان منسوخ **Implicit Flow** توکن را در آدرس مرورگر لو می‌داد؛ با **PKCE** حتی با سرقت `code` بدون `code_verifier` توکن صادر نمی‌شود و سرور هویت باید نشانی بازگشت (**`redirect_uri`**) را دقیق و بدون کاراکتر آزاد تایید کند تا کد به سایت مهاجم هدایت نگردد.
2. **Client Credentials Flow (ارتباط ماشین-به-ماشین M2M):** وقتی سرویس A (بدون کاربر انسانی) از سرویس B داده می‌خواهد، مستقیم با درخواست فرم زیر توکن سرویسی می‌گیرد:

```http
POST /connect/token HTTP/1.1
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&client_id=billing-worker&client_secret=...&scope=tickets.read
```

3. **BFF (Backend-for-Frontend) و Sender-Constrained Tokens (`DPoP`/`mTLS`):** در وب‌اپ‌های حساس توکن‌ها اصلاً وارد جاوااسکریپت مرورگر نمی‌شوند و پشت BFF یا با کوکی قفل می‌مانند؛ در APIهای بسیار حساس (مثل Open Banking) برای جلوگیری از مصرف توکن دزدیده‌شده روی سیستم دیگر از **DPoP** (اثبات مالکیت کلید خصوصی کلاینت روی هر درخواست) یا **mTLS** (احراز هویت دوطرفه با گواهی TLS) استفاده می‌شود.""",
            """
using System.Buffers.Text;
using System.Security.Cryptography;
using System.Text;

// ساخت Verifier (با RandomNumberGenerator.GetBytes(32)) و Challenge؛ پسوند "..."u8 لیترال بایتی UTF-8 در C# 11+ است (بدون رشتهٔ اضافه):
string codeVerifier = Base64Url.EncodeToString("random-32-byte-secret-verifier!!"u8);
byte[] hash = SHA256.HashData(Encoding.ASCII.GetBytes(codeVerifier));
string codeChallenge = Base64Url.EncodeToString(hash);

Console.WriteLine($"PKCE S256 challenge length={codeChallenge.Length} (Verifier stays client-side until token exchange)");
""",
            """
PKCE S256 challenge length=43 (Verifier stays client-side until token exchange)
""",
            "توصیه به استفاده از جریان قدیمی Implicit Flow (`response_type=token`) در اپلیکیشن‌های React/Angular یا استفاده از `Password Grant (ROPC — ارسال مستقیم نام کاربری و رمز عبور کاربر به کلاینت)` برای اپ‌های جدید.",
            "توضیح بده چرا الگوی `PKCE` مانع می‌شود مهاجمی که `Authorization Code` را وسط راه دزدیده بتواند آن را به توکن تبدیل کند.",
            "نداشتن مقدار اصلی `code_verifier` توسط مهاجم در لحظهٔ تبادل کد، که هش SHA-256 آن باید با `code_challenge` ارسالیِ آغازین منطبق باشد.",
            ["raj15-pkce-choice"],
            resume_index=0,
            after_text="""حالا مهم‌ترین بخش ذخیره و تمدید توکن را می‌بینیم: **`localStorage` در برابر کوکی `HttpOnly` و کشف نفوذ در Refresh Token Rotation!**""",
        ),
        session(
            "ذخیره‌سازی در کوکی `HttpOnly; Secure; SameSite=Strict` و Refresh Token Rotation",
            "دفاع در برابر XSS، نگهداری امن هش Refresh Token در دیتابیس و مسدودسازی خودکار با Reuse Detection",
            """### کجا Refresh Token را نگه داریم: `localStorage` یا کوکی `HttpOnly`؟

اگر Refresh Token را در **`localStorage` یا `sessionStorage`** مرورگر بگذاری، هر اسکریپت مخربی از طریق **حملهٔ XSS** (`<script>`) به‌راحتی با یک خط `localStorage.getItem(...)` آن توکن چندماهه را می‌دزدد!

**راه‌حل امن در وب (Access Token در حافظه/BFF و Refresh Token در کوکی قفل‌شده):**

- برای کاهش دسترسی جاوااسکریپت در مرورگر، **Access Token** کوتاه‌عمر را در حافظهٔ رم اپلیکیشن (یا به‌کل پشت سرور واسط **BFF**) نگه دار و **Refresh Token** را در کوکی **`HttpOnly = true`، `Secure = true` و `SameSite = SameSiteMode.Strict`** روی `/api/auth/refresh` ذخیره کن (دقت کن دو زیردامنه مثل `app.ticketing.ir` و `api.ticketing.ir` با هم **Same-Site** هستند پس کوکی بینشان ارسال می‌شود، گرچه در CORS **Cross-Origin** محسوب می‌شوند!).
- کنار چرخش توکن، برای بازگشت ورود از سرور Auth بیرونی از **`state`** (ضد CSRF)، **`nonce`** (ضد بازپخش ID Token) و **انقضای مطلق نشست (`AbsoluteExpiration` مثلاً ۳۰ روز)** استفاده کن (برای نشست ورود BFF که از Redirect بیرونی برمی‌گردد `SameSite = Lax` لازم است).

- در دیتابیس سرور نیز متن خام Refresh Token را ذخیره نکن؛ چون Refresh Token یک کلید تصادفیِ با آنتروپی بالا (۲۵۶ بیت) است با **هشِ سریع `SHA-256`** ذخیره می‌شود (هشدار حیاتی: رمز عبور کاربران چون کوتاه و انسانی است حتماً باید با **Argon2id / bcrypt / PBKDF2** با نمک هش شود، هرگز با `SHA-256`!).

### Refresh Token Rotation، Reuse Detection و Grace Period

هر بار کلاینت با `rt-1` درخواست Refresh می‌دهد، سرور `rt-1` را باطل و Access Token تازه + **`rt-2` جدید** را در همان خانوادهٔ نشست (`FamilyId`) برمی‌گرداند. اگر مهاجم با `rt-1` مصرف‌شده برگردد، **Reuse Detection کل خانواده (`FamilyId`) را می‌سوزاند**.

**مدیریت تب‌های هم‌زمان:** برای جلوگیری از مسابقه بین دو تب هم‌زمان، فرانت‌اند با **`BroadcastChannel`** یا قفل تک‌درخواستی تنها یک Refresh می‌فرستد و سرور می‌تواند یک **Grace Period** خیلی کوتاه مثلاً ۵ ثانیه‌ای در حافظه بگذارد.""",
            """
using Microsoft.AspNetCore.Http;

var cookieOptions = new CookieOptions
{
    HttpOnly = true,              // جاوااسکریپت در حملات XSS نمی‌تواند بخواند
    Secure = true,                // فقط روی ارتباط امن HTTPS ارسال می‌شود
    SameSite = SameSiteMode.Strict, // محافظت در برابر ارسال خودکار از سایت‌های ثالث (CSRF)
    Path = "/api/auth/refresh",
    Expires = DateTimeOffset.UtcNow.AddDays(14)
};

Console.WriteLine($"HttpOnly={cookieOptions.HttpOnly}, Secure={cookieOptions.Secure}, SameSite={cookieOptions.SameSite}, Path={cookieOptions.Path}");
""",
            """
HttpOnly=True, Secure=True, SameSite=Strict, Path=/api/auth/refresh
""",
            "ذخیرهٔ Refresh Token بلندمدت در `localStorage`، یا ذخیرهٔ متن خام Refresh Token بدون هش در جدول دیتابیس، یا برگرداندنِ همان Refresh Token قبلی بدون چرخش (Rotation).",
            "توضیح بده چرا حتی اگر دو تردِ فرانت‌اند کاربر به‌خاطر هم‌زمانی تصادفی یک Refresh Token را دوباره بفرستند، گاهی نیاز به یک Grace Period چندثانیه‌ای یا قفل صف فرانت‌اند در کنار Reuse Detection داریم.",
            "جلوگیری از باطل شدن اشتباهی نشست کاربرِ بی‌گناه هنگام دو تب هم‌زمان با هماهنگی صف در کلاینت یا پنجرهٔ هم‌زمانی کنترل‌شده.",
            ["raj15-cookie-blank", "raj15-rotation-order"],
            resume_index=1,
            after_text="""در فصل ۱۶ پس از حل احراز هویت به **الگوهای Authorization و بستن مرگبارترین باگ امنیتی یعنی BOLA/IDOR و BFLA** می‌پردازیم!""",
        ),
    ],
    activities=[
        choice_act(
            "raj15-pkce-choice",
            "انتخاب جریان OAuth و روش نگهداری توکن",
            "یک اپلیکیشن وب تک‌صفحه‌ای (SPA) می‌خواهد از طریق OAuth 2.0 + OIDC لاگین کند و امنیت بالایی در برابر دزدی کد و حملات جاوااسکریپتی داشته باشد. کدام انتخاب استاندارد امروز است؟",
            [
                "جریان `Implicit Flow` با ارسال مستقیم Access Token درون Hash آدرس (`#access_token`) و ذخیره در `localStorage`",
                "استفاده از `Client Credentials Flow` درون کد مرورگر کاربر همراه `client_secret` ثابت",
                "جریان `Authorization Code + PKCE` (درون BFF یا همراه کوکی `HttpOnly; SameSite=Strict`)",
                "نگهداری همیشهٔ رمز عبور کاربر در مرورگر برای گرفتن توکن جدید با `Password Grant`",
            ],
            [2],
            [
                "Implicit Flow به‌دلیل لو رفتن توکن در History/Logs مرورگر منسوخ شده و `localStorage` در برابر XSS بی‌دفاع است.",
                "گذاشتن `client_secret` در کد سمت کلاینت (SPA) بلافاصله توسط کاربر و مهاجم دیده می‌شود و جریان M2M مخصوص سرور-به-سرور است.",
                "",
                "`Password Grant (ROPC — ارسال مستقیم رمز عبور کاربر در بدنه)` هم منسوخ شده و نگهداری پسورد در مرورگر خطای امنیتی شدید است.",
            ],
            "Implicit و ROPC منسوخ شده‌اند؛ کلاینت‌های عمومی باید از `PKCE` و کوکی `HttpOnly` بهره ببرند.",
            "ترکیب `Authorization Code + PKCE` کد میانجی را محافظت می‌کند و قرار دادن Refresh Token در کوکی `HttpOnly; Secure; SameSite=Strict` دسترسی اسکریپت‌های XSS را مسدود می‌نماید.",
        ),
        fill_blank_act(
            "raj15-cookie-blank",
            "قفل کردن کوکی توکن تازه‌سازی در برابر جاوااسکریپت",
            "برای اینکه اسکریپت‌های مزاحم درون مرورگر (`document.cookie`) در صورت حملهٔ XSS نتوانند مقدار Refresh Token را بخوانند، کدام ویژگی باید روی `CookieOptions` برابر `true` شود؟",
            """
Response.Cookies.Append("rt", refreshToken, new CookieOptions
{
    ___ = true,
    Secure = true,
    SameSite = SameSiteMode.Strict
});
""",
            "HttpOnly",
            ["HttpOnly"],
            "نام ویژگی CookieOptions برای مسدود کردن دسترسی جاوااسکریپت را بنویس",
            "باعث می‌شود کوکی فقط در لایهٔ انتقال HTTP جابه‌جا شود و در دسترس اسکریپت صفحه نباشد.",
            "`HttpOnly = true` مانع خواندن کوکی توسط `document.cookie` می‌شود و همراه `Secure` و `SameSite=Strict` بالاترین ایمنی کوکی را می‌سازد.",
        ),
        order_act(
            "raj15-rotation-order",
            "واکنش سرور هنگام کشف بازپخش توکن نوسازی قدیمی",
            "گام‌های صحیح رخ‌دادِ Reuse Detection را به ترتیب وقوع زمانی از اول تا آخر مرتب کن.",
            [
                "برگرداندن خطای ۴۰۱ و الزام ورود مجدد به همهٔ دستگاه‌های آن نشست",
                "بررسی هشِ Refresh Token دریافتی و دیدن اینکه وضعیتش قبلاً استفاده و باطل شده است",
                "ابطال فوری تمام توکن‌های زنده درون همان خانواده نشست (`FamilyId`)",
                "دریافت درخواست Refresh روی مسیر `/api/auth/refresh` از کلاینت",
            ],
            [3, 1, 2, 0],
            "درخواست می‌آید -> سرور می‌فهمد توکن قبلاً چرخیده (سوخته) -> کل خانواده را باطل می‌کند -> کاربر و مهاجم ۴۰۱ می‌گیرند.",
            "فهم دقیق ترتیب چرخهٔ Reuse Detection نشان می‌دهد چطور حتی اگر توکن یک‌بار دزدیده شود، به محض استفادهٔ مجدد کل زنجیره قفل می‌شود.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="حذف آسیب‌پذیری جریان‌های منسوخ، محافظت از Refresh Token در برابر XSS (با کوکی `HttpOnly` و عدم استفاده از `localStorage`) و توقف سرقت نشست با Rotation + Reuse Detection.",
        when_not_to_use="برای ارتباط بین دو میکروسرویس بک‌اند بدون کاربر انسانی (Server-to-Server)، از `Client Credentials` استفاده می‌شود و نیازی به PKCE یا کوکی Refresh Token نیست.",
        prerequisites_note="ادامهٔ طبیعی مدیریت عمر کوتاه JWT از `RAJ14`.",
        review_deep_summary="OIDC برای هویت (`ID Token`) و OAuth 2.0 برای اجازه (`Access Token`) است. برای اپ‌های وب/موبایل همیشه `Authorization Code + PKCE` بزن (Implicit منسوخ است) و بین سرویس‌ها `Client Credentials`. Refresh Token طولانی‌عمر را در `localStorage` نگذار (خطر XSS!) بلکه در کوکی `HttpOnly; Secure; SameSite=Strict` روی مسیر محدود بفرست، هش آن را در DB نگه دار، و **Rotation + Reuse Detection** (ابطال کل خانوادهٔ نشست هنگام مصرف دوبارهٔ توکن قبلی) را پیاده کن.",
        red_flags=[
            "پیشنهاد گذاشتن Refresh Token درازمدت درون `localStorage` به‌جای کوکی `HttpOnly` یا BFF",
            "توصیه به جریان منسوخ `Implicit Flow` یا `Resource Owner Password Credentials`",
            "عدم ذخیرهٔ هش Refresh Token و نداشتن مکانیزم ابطال خانواده هنگام Reuse Detection",
        ],
        project_checklist=[
            "اگر در **Ticketing API** مسیر `/api/auth/refresh` داری، Refresh Token را با پرچم‌های `HttpOnly`, `Secure`, `SameSite=Strict` صادر و هشِ آن را با `FamilyId` و وضعیت `Used/Revoked` در DB ثبت کن.",
            "تست کن اگر یک Refresh Token قدیمیِ قبلاً چرخیده دوباره ارسال شود، کل خانوادهٔ نشست ابطال و کد `401` برگردد.",
        ],
        interview=interview_challenge(
            "معماری ذخیرهٔ توکن در فرانت‌اند و Reuse Detection هنگام سرقت Refresh Token",
            "معماری استارتاپی هر دو توکن Access و Refresh (با عمر ۳۰ روز) را در `localStorage` می‌گذارد و همان Refresh Token ثابت را بدون تغییر تا ۳۰ روز می‌پذیرد. اگر یک کتابخانهٔ جاوااسکریپتیِ ثالث دچار باگ XSS شود چه خطری رخ می‌دهد و چگونه ساختار Refresh را بازطراحی می‌کنی تا حتی در صورت سرقتِ توکن، مهاجم بلافاصله لو برود و مسدود شود؟",
            """
// Vulnerable SPA auth:
localStorage.setItem("refresh_token", staticLongLivedRt);
""",
            [
                "تفاوت دقیق `OAuth 2.0` و `OIDC` چیست و برای دسترسی سرویس پرداخت به سرویس تیکتینگ (بدون کاربر) کدام Flow مناسب است؟",
            ],
            "قرار دادن Refresh Token در `localStorage` یعنی با کوچک‌ترین آسیب‌پذیری **XSS**، اسکریپت مهاجم می‌تواند توکن ۳۰ روزه را بدزدد و از راه دور ماه‌ها جای کاربر لاگین بماند! دو اصلاح کلیدی لازم است: ۱) نگهداری Refresh Token درون یک کوکی با **`HttpOnly; Secure; SameSite=Strict`** (و ترجیحاً پیشوند امن **`__Host-`** بدون Domain و با `Path=/api/auth/refresh` همراه با یک هدر سفارشی یا توکن **Anti-Forgery** برای مسدودکردن `CSRF` در `POST /auth/refresh`) و نگه داشتن Access Token با عمر کوتاه (۵–۱۵ دقیقه) در حافظه (یا الگوی کامل **BFF**)؛ همچنین در دیتابیس تنها **هش Refresh Token** ذخیره شود. ۲) پیاده‌سازی **Refresh Token Rotation + Reuse Detection**: هر بار Refresh Token (`rt-1`) مصرف شد، باطل شده و توکن تازه (`rt-2`) درون یک `FamilyId` مشترک صادر می‌شود. به محض اینکه مهاجم یا قربانی با یک توکن ازپیش‌مصرف‌شده (`rt-1`) درخواست دهد، سرور **Reuse Detection** را تشخیص داده، **تمام خانواده (`FamilyId`) را Revoke می‌کند** و با `401` وادار به ورود مجدد می‌شوند. دربارهٔ OAuth/OIDC: OAuth 2.0 مجوزدهی (Authorization) و OIDC احراز هویت (Authentication + ID Token) است؛ ارتباط مستقیم سرور-به-سرور بدون کاربر از **Client Credentials Flow** استفاده می‌کند.",
            [
                rubric_item("تشخیص آسیب‌پذیری XSS در `localStorage` و انتقال به کوکی `HttpOnly; Secure; SameSite=Strict` (یا BFF) + هش کردن در DB", 35, "ادعای اینکه localStorage به‌اندازه کوکی HttpOnly در برابر XSS امن است"),
                rubric_item("تشریح دقیق Refresh Token Rotation + Reuse Detection و ابطال کامل `FamilyId`", 40, "فقط عوض کردن توکن بدون ثبت خانواده یا باطل نکردن کل خانواده در تکرار"),
                rubric_item("تمایز روشن OAuth 2.0 vs OIDC و انتخاب Client Credentials Flow برای سرویس-به-سرور", 25, ""),
            ],
        ),
    ),
)


RAJ16 = ra_unit(
    16,
    3,
    "الگوهای Authorization و دفاع از OWASP API Top 10: BOLA/IDOR و BFLA",
    "Role-Based vs Claims/Policy-Based vs Resource-Based (IAuthorizationService)؛ کالبدشکافی OWASP API1 BOLA (IDOR) و OWASP API5 BFLA؛ گرفتن Identity/TenantId فقط از Claims سرور نه بدنه درخواست؛ انتخاب امنیتی 404 vs 403 ضد Enumeration",
    "بستن شمارهٔ یک آسیب‌پذیری‌های API دنیا (BOLA/IDOR) و جداسازی محکم دستورات ادمین از کاربران عادی با AuthorizationHandler",
    "در گزارش‌های رسمی **OWASP API Security Top 10**، رتبهٔ **اول** کل آسیب‌پذیری‌های وب از آنِ **BOLA/IDOR** است: تغییر دادن عدد آخر URL از `/tickets/101` به `/tickets/102` و خواندن تیکت یک کاربر یا شرکت دیگر! این فصل در سه بخش این حفره را برای همیشه می‌بندد.",
    prerequisites=["RAJ06", "RAJ14"],
    example="""
using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddLogging();
services.AddAuthorization();
services.AddSingleton<IAuthorizationHandler, TicketOwnerHandler>();

using var sp = services.BuildServiceProvider();
var auth = sp.GetRequiredService<IAuthorizationService>();

var sara = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "user-10"), new Claim("tenant_id", "org-A")], "Jwt"));
var aliAdmin = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "admin-2"), new Claim("tenant_id", "org-B"), new Claim(ClaimTypes.Role, "Admin")], "Jwt"));
var saraTicket = new TicketRecord(Id: 1, OwnerId: "user-10", TenantId: "org-A");
var aliTicket = new TicketRecord(Id: 2, OwnerId: "user-22", TenantId: "org-B");

var canViewOwn = await auth.AuthorizeAsync(sara, saraTicket, new SameOwnerRequirement());
var canViewOther = await auth.AuthorizeAsync(sara, aliTicket, new SameOwnerRequirement());
var crossTenantAdmin = await auth.AuthorizeAsync(aliAdmin, saraTicket, new SameOwnerRequirement());

Console.WriteLine($"OwnTicketAllowed={canViewOwn.Succeeded}, OtherTicketAllowed={canViewOther.Succeeded}, CrossTenantAdminAllowed={crossTenantAdmin.Succeeded}");

public sealed record TicketRecord(int Id, string OwnerId, string TenantId);
public sealed class SameOwnerRequirement : IAuthorizationRequirement;
public sealed class TicketOwnerHandler : AuthorizationHandler<SameOwnerRequirement, TicketRecord>
{
    protected override Task HandleRequirementAsync(AuthorizationHandlerContext ctx, SameOwnerRequirement req, TicketRecord resource)
    {
        var userId = ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
        var tenantId = ctx.User.FindFirstValue("tenant_id");
        if (!string.IsNullOrEmpty(tenantId) && tenantId == resource.TenantId &&
            ((!string.IsNullOrEmpty(userId) && userId == resource.OwnerId) || ctx.User.IsInRole("Admin")))
            ctx.Succeed(req);
        return Task.CompletedTask;
    }
}
""",
    example_output="""
OwnTicketAllowed=True, OtherTicketAllowed=False, CrossTenantAdminAllowed=False
""",
    sessions=[
        session(
            "Role-Based، Policy-Based و Resource-Based Authorization (`IAuthorizationService`)",
            "تفاوت سه سطح کنترل دسترسی در ASP.NET Core و چرایی ناکافی بودن [Authorize(Roles=\"...\")] برای مالکیت رکورد",
            """### محدودیت `[Authorize(Roles = "Customer")]`: سطح Endpoint تمام داستان نیست!

صفت سادهٔ **`[Authorize(Roles = "Customer")]`** (یا سطح Endpoint یعنی Policyهای کلی مثل `"CanCreateTicket"`) فقط چک می‌کند کاربر **نقش مشتری** دارد؛ اما اصلاً نمی‌فهمد **آیا این مشتری اجازه دارد تیکت شمارهٔ `#102` را ببیند یا آن تیکت مالِ مشتری دیگری است**!

### سه لایهٔ مجوزدهی در ASP.NET Core + رفتار `AuthorizationHandler`

1. **Role-Based (`Roles = "Admin"`):** ساده برای نقش‌های درشت، ولی وقتی نقش‌ها یا شرایط ترکیبی زیاد شوند سخت می‌شود (`Admin,Manager,Auditor`).
2. **Policy-Based (پیشنهادی برای سطح Endpoint):** تعریف قاعدهٔ نام‌گذاری‌شده در `Program.cs` بر اساس Claimها (مثل `RequireClaim("department", "Billing")` یا `RequireRole`). تمام Endpointها به اسم بامعنای Policy اشاره می‌کنند نه رشتهٔ خام نقش‌ها.
3. **Resource-Based (`IAuthorizationService.AuthorizeAsync(User, ticket, policy)`):** **تنها راه درست برای کنترل مالکیت رکورد و چندمستأجری!** چون فقط پس از واکشی خودِ `ticket` از دیتابیس می‌توان فهمید `ticket.OwnerId == currentUserId` است! در `AuthorizationHandler`: وقتی شرط برقرار است `context.Succeed(req)` بزن، وقتی شرط رد می‌شود فقط `return` کن (تا Handler دیگری اگر هست ارزیابی شود)، و تنها برای رد قاطع و مطلق `context.Fail()` بزن.

- **تلهٔ نگاشت `sub` <-> `NameIdentifier`:** اگر در `JwtBearer` تنظیم `MapInboundClaims = false` گذاشته باشی (فصل ۱۴)، Claim کاربر با نام `"sub"` می‌آید نه `ClaimTypes.NameIdentifier`! همیشه بررسی کن کدام کلید در توکن است (`User.FindFirstValue("sub") ?? User.FindFirstValue(ClaimTypes.NameIdentifier)`).
- **نکتهٔ مهم کلان‌مقیاس:** برای فهرست کردن (`GET /api/tickets`) به‌جای خواندن همهٔ جدول و چک تک‌تک در حافظه، شرط **`WHERE TenantId == currentTenantId && (isAgent || OwnerId == currentUserId)`** را مستقیماً در کوئری EF Core / SQL (حتی بهتر با **EF Core Global Query Filter** برای `TenantId`) بگذار!""",
            """
// نمونه سیاست Policy-Based برای سطح Endpoint در Program.cs:
using Microsoft.AspNetCore.Authorization;

var policy = new AuthorizationPolicyBuilder()
    .RequireAuthenticatedUser()
    .RequireRole("Agent", "Admin")
    .RequireClaim("tenant_id")
    .Build();

Console.WriteLine($"Policy requirements count={policy.Requirements.Count}");
""",
            """
Policy requirements count=3
""",
            "اکتفا کردن به `[Authorize]` بدون چک کردن مالکیت منبع (تصور اینکه کاربر معتبر به همهٔ تیکت‌ها دسترسی دارد)، یا تغییر دادن فیلدهای نقش با رشته‌های تکراری در ۵۰ کنترلر.",
            "توضیح بده چه زمانی `[Authorize(Policy = \"CanEditTicket\")]` به تنهایی کافی نیست و باید سراغ `IAuthorizationService` با Resource-Based Handler رفت.",
            "وابسته بودن دسترسی به ویژگی‌های خود رکورد هدف (مثل `OwnerId` یا `DepartmentId` یا وضعیت بسته نبودن تیکت) که پیش از خواندن از DB معلوم نیست.",
            ["raj16-authz-choice"],
            resume_index=0,
            after_text="""حالا به شمارهٔ یک لیست خطرناک‌ترین آسیب‌پذیری‌های OWASP API Top 10 می‌رسیم: **BOLA/IDOR و BFLA!**""",
        ),
        session(
            "OWASP API1 (`BOLA/IDOR`) و API5 (`BFLA`): چگونه یک عدد URL دیتا را لو می‌دهد؟",
            "کالبدشکافی کامل باگ‌های دستکاری شناسه در URL و تغییر متد یا مسیر ادمین بدون بررسی سمت سرور",
            """### شمارهٔ ۱ دنیا: BOLA (Broken Object Level Authorization) / IDOR

**BOLA** یعنی سرور با `[Authorize]` مطمئن شده کاربر لاگین است، اما چک نمی‌کند آیا **همین کاربر یا همین شرکت (`TenantId`) مالک شیء درخواستی با `id = 102` است یا نه!** مهاجم با یک اسکریپت ساده از `id = 1` تا `100000` حلقه می‌زند (`GET /api/tickets/102/attachments`) و کل اطلاعات محرمانهٔ مشتریان دیگر را می‌دزدد!

**خطای هم‌خانواده — اعتماد به `UserId` یا `TenantId` در بدنه/Query:**
اگر کلاینت در `POST /api/tickets` یا `GET /api/tickets?userId=55` شناسهٔ خودش را بفرستد، مهاجم عدد را به `54` عوض می‌کند! **قانون آهنین:** `UserId` و `TenantId` را هرگز از Body یا Query string کلاینت نگیر؛ **فقط و فقط از `ClaimsPrincipal` (`User.FindFirstValue(...)`) که با امضای معتبر JWT ساخته شده است بخوان!**

### شمارهٔ ۵ دنیا: BFLA (Broken Function Level Authorization) و اشاره به **OWASP API7 (SSRF)**

در **BFLA** کاربر عادی متد یا Endpoint مدیریتی مثل `DELETE /api/admin/tickets/42` یا `POST /api/tickets/42/force-refund` را پیدا کرده و صدا می‌زند، و به‌خاطر اینکه برنامه‌نویس فقط در پنل UI دکمهٔ آن را برای کاربر عادی مخفی کرده ولی روی Endpoint سرور `[Authorize(Policy = "AdminOnly")]` نگذاشته، دستور اجرا می‌شود!

همچنین هنگام افزودن قابلیت **Webhook یا دریافت URL آواتار از کاربر**، حتماً آدرس ورودی را چک کن تا مهاجم نتواند آدرس داخلی شبکه مثل `http://169.254.169.254` (آدرس سرویس Metadata ابری در AWS/Azure برای دریافت کلیدهای محرمانهٔ سرور) یا آدرس‌های **IPv6** (`::1`، `::ffff:127.0.0.1`، `fc00::/7`، `fe80::/10`) را بدهد (**OWASP API7: SSRF** یعنی جعل درخواست از سمت سرور برای حمله به شبکهٔ داخلی).

برای مسدود کردن **DNS Rebinding** (حمله‌ای که مهاجم بین لحظهٔ بررسی دامنه و لحظهٔ اتصال واقعی، IP آن را به IP داخلی عوض می‌کند) نیز IP حل‌شده را درست هنگام برقراری اتصال درون **`SocketsHttpHandler.ConnectCallback`** اعتبارسنجی کن (نه فقط پیش از درخواست!).

**دفاع در عمق (`FallbackPolicy`) و طول عمر `AuthorizationHandler`:** در ASP.NET Core با **`FallbackPolicy`** (که برخلاف `DefaultPolicy` فقط به مسیرهای فاقد `[Authorize]` و فاقد `[AllowAnonymous]` اعمال می‌شود) تمام مسیرها به‌طور پیش‌فرض قفل می‌مانند. همچنین اگر `AuthorizationHandler` از `AppDbContext` استفاده می‌کند، حتماً آن را با **`AddScoped<IAuthorizationHandler, ...>`** ثبت کن (نه `Singleton`!).

### نقشهٔ سریع **OWASP API Security Top 10 (2023)** در این دوره

| کد ریسک | نام آسیب‌پذیری | فصل پوششی و خط دفاع اصلی |
| --- | --- | --- |
| `API1` | Broken Object Level Authorization (**BOLA / IDOR**) | همین فصل ۱۶: بررسی `OwnerId`/`TenantId` از Claims + Query Filter |
| `API2` | Broken Authentication | فصل ۱۴ و ۱۵: قفل JWT، `RS256`، `ValidAlgorithms`، PKCE + Refresh Rotation |
| `API3` | Broken Object Property Level Authorization (**BOPLA**) | فصل ۴ و ۱۶: جداسازی DTO از Entity (`Mass Assignment`) |
| `API4` | Unrestricted Resource Consumption | فصل ۹، ۱۳، ۱۸: سقف `pageSize`، `MaxRequestBodySize` (`413`)، Rate Limit (`429`) |
| `API5` | Broken Function Level Authorization (**BFLA**) | همین فصل ۱۶: `[Authorize(Policy = "AdminOnly")]` و `FallbackPolicy` |
| `API6` | Unrestricted Access to Sensitive Business Flows | فصل ۲ و ۱۸: `Idempotency-Key` + محدودیت نرخ ساخت تیکت/پرداخت |
| `API7` | Server Side Request Forgery (**SSRF**) | همین فصل ۱۶ و ۲۱: مسدودسازی IP داخلی IPv4/IPv6 در `ConnectCallback` |
| `API8` | Security Misconfiguration | فصل ۶، ۱۲، ۱۷، ۱۸: `UseCors` دقیق، مخفی‌سازی Docs/StackTrace، HSTS/nosniff |
| `API9` | Improper Inventory Management | فصل ۱۲: نسخه‌بندی صریح (`/api/v1`)، `Deprecation`/`Sunset` و OpenAPI کنترل‌شده |
| `API10` | Unsafe Consumption of APIs | فصل ۱۳ و ۲۱: `HttpClient` Timeout/SizeLimit، تایید امضای پاسخ/Webhook و Retry ایمن |""",
            """
// هرگز UserId/TenantId را از کلاینت نگیر؛ همیشه از Claims امضاشده سرور بخوان + کوئری Tenant-safe:
string tokenUserId = "user-10"; // خوانده‌شده از User.FindFirstValue(ClaimTypes.NameIdentifier)
string tokenTenantId = "org-A";

var tickets = new[]
{
    new { Id = 1, Owner = "user-10", Tenant = "org-A", Title = "تیکت من" },
    new { Id = 2, Owner = "user-22", Tenant = "org-B", Title = "تیکت شرکت دیگر (محرمانه!)" }
};

var fetched = tickets.FirstOrDefault(t => t.Id == 2 && t.Tenant == tokenTenantId && t.Owner == tokenUserId);
Console.WriteLine(fetched is null ? "404 Not Found (Blocked BOLA + prevented ID enumeration!)" : fetched.Title);
""",
            """
404 Not Found (Blocked BOLA + prevented ID enumeration!)
""",
            "گرفتن `userId` از پارامتر بدنهٔ JSON (`req.UserId`) یا Query String به‌جای خواندن از توکن معتبر در سرور، یا مخفی کردن Endpoint ادمین فقط در دکمه‌های رابط کاربری React/Blazor بدون `[Authorize(Policy)]` در بک‌اند.",
            "بگو چرا پنهان کردن مسیر `/api/admin/export-all` از منوی فرانت‌اند هیچ امنیتی در برابر BFLA ایجاد نمی‌کند و `.RequireAuthorization()` در روت گروه چه کمکی می‌کند.",
            "مهاجم مستقیم با curl/Proxy درخواست می‌زند و فقط قفل سمت سرور (`[Authorize(Policy)]` + `FallbackPolicy`) جلوی اجرای غیرمجاز توابع را می‌گیرد.",
            ["raj16-bola-bug", "raj16-workshop"],
            resume_index=1,
            after_text="""یک ظرافت مهم در واکنش به BOLA هنوز مانده که بسیار در مصاحبه‌ها پرسیده می‌شود: هنگام کشف عدم مالکیت، `403 Forbidden` برگردانیم یا `404 Not Found`؟""",
        ),
        session(
            "واکنش ضد Enumeration (`404` در برابر `403`) و EF Core Global Query Filters",
            "انتخاب دقیق کد پاسخ برای پنهان کردن وجود منابع شرکت‌های دیگر و ایمن‌سازی لایه‌ای با Tenant Filter",
            """### `403 Forbidden` در برابر `404 Not Found` هنگام BOLA: چه زمانی کدام یک؟

تصور کن مهاجم می‌خواهد بفهمد آیا شرکت رقیب تیکت یا کاربری با شناسهٔ `ticketId=1050` در سیستم دارد یا نه (**Resource Enumeration Attack**).

- اگر پاسخ دهی **`403 Forbidden`**, عملاً اعتراف کرده‌ای «این رکورد وجود دارد ولی مال تو نیست!»
- وقتی منبع متعلق به Tenant دیگری است، برگرداندن **`404 Not Found`** بدون لو دادن وجود یا نبود منبع **بهترین عمل امنیتی (Anti-Enumeration)** است؛ به‌خصوص اگر کوئری با `Where(t => t.Id == id && t.TenantId == tenantId)` نوشته شده باشد که ذاتاً `null` و `404` برمی‌گرداند!
- فقط در یک سازمان واحد (وقتی کاربر همکار خودت وجود تیکت را می‌داند ولی باید درخواست مجوز بدهد) دادن `403 Forbidden` به UX کمک می‌کند.

### ایمنی لایه‌ای با Global Query Filter، احتیاط `IgnoreQueryFilters` و **PostgreSQL RLS**

بهترین دفاع چندلایه در پروژه‌های **SaaS** (نرم‌افزار چندسازمانی تحت وب که چند شرکت مشترک روی یک سامانه کار می‌کنند) و سازمانی ترکیبی از این موارد است:

1. **`Guid` یا `UUIDv7` تصادفی** به‌جای `1, 2, 3` ترتیبی روی منابع بیرونی (اما یادت باشد **UUID هرگز جای Authorization را نمی‌گیرد** — صرفاً پیش‌بینی آسان را سخت می‌کند!).
2. **`HasQueryFilter(...)` در `OnModelCreating` + نام‌گذاری فیلتر در EF Core 10:** برای منزوی کردن خودکار داده‌های هر شرکت می‌نویسیم; **تلهٔ مرگبار Closure:** هرگز پیش از لامبدا ننویس `var tid = _tenantProvider.CurrentTenantId`! چون `OnModelCreating` فقط **یک بار** در کش مدل اجرا می‌شود و اولین Tenant برای همیشه قفل می‌گردد! همیشه مستقیماً ویژگی روی `this` (`_tenantProvider.CurrentTenantId`) را درون لامبدا بگذار.
3. **EF Core 10 Named Query Filters و آپدیت دسته‌ای (`ExecuteUpdateAsync`):** در `.NET 10 / EF Core 10` می‌توانی به هر فیلتر نام بدهی تا `.IgnoreQueryFilters(["SoftDelete"])` قفل سازمان (`TenantFilter`) را برندارد! همچنین عملیات دسته‌ای سریع مانند **`.ExecuteUpdateAsync(...)`** به‌طور خودکار `HasQueryFilter` را در SQL اعمال می‌کند؛ بنابراین هرگز بدون فیلتر Tenant و تنها با چک DTO دسترسی را رها نکن. کنار آن **PostgreSQL RLS** (`CREATE POLICY`) و ضد **SSRF** نیز لایهٔ نهایی‌اند.

```csharp
// در DbContext برای اعمال فیلتر خودکار چندمستأجری در تمام کوئری‌های EF Core (ایمن از بستار Closure!):
protected override void OnModelCreating(ModelBuilder modelBuilder) =>
    modelBuilder.Entity<Ticket>().HasQueryFilter(t => t.TenantId == _tenantProvider.CurrentTenantId);
```

```output
// خروجی ساختار: تمام کوئری‌های FirstOrDefaultAsync/ToListAsync خودکار شرط TenantId را در SQL می‌گیرند (به‌جای FindAsync که ابتدا ChangeTracker را می‌بیند)
```""",
            """
// قیاس ضد-شمارش (Anti-Enumeration) با ترکیب Tenant filter + Policy fallback:
bool hideForeignExistence = true;
int statusForOtherTenantResource = hideForeignExistence ? 404 : 403;

Console.WriteLine($"Cross-tenant resource access returns HTTP {statusForOtherTenantResource} (Anti-Enumeration)");
""",
            """
Cross-tenant resource access returns HTTP 404 (Anti-Enumeration)
""",
            "اعتماد به تصادفی بودن `Guid` بدون چک کردن مالکیت/TenantId در سرور، یا استفاده از خطای ۴۰۳ روی همهٔ دامنه‌های حساس و عمومی که وجود کاربر/رکورد را افشا می‌کند.",
            "اگر کسی بگوید «چون شناسهٔ تیکت را از `int` به `Guid` عوض کردیم، دیگر نگران BOLA نیستیم»، چرا استدلالش رد می‌شود؟",
            "نشت `Guid` در لاگ، URL یا ایمیل و نبود کنترل دسترسی واقعی؛ UUID تنها سخت‌کنندهٔ کشف تصادفی است نه مکانیزم Authorization (Security through obscurity کافی نیست).",
            ["raj16-enum-blank"],
            resume_index=2,
            after_text="""اکنون از لایهٔ هویت و دسترسی می‌گذریم و در فصل ۱۷ دو موضوع همیشه پرغلط در مرورگرها یعنی **CORS و مرز واقعی CSRF** را کالبدشکافی می‌کنیم!""",
        ),
    ],
    activities=[
        choice_act(
            "raj16-authz-choice",
            "انتخاب الگوی درست کنترل دسترسی",
            "در سیستم تیکتینگ چندسازمانی (Multi-Tenant)، فقط مدیر همان سازمان یا خودِ سازندهٔ تیکت حق دیدن جزئیات تیکت شمارهٔ ۷۷ را دارند. کدام مکانیزم در ASP.NET Core دقیقاً برای همین سناریو ساخته شده است؟",
            [
                "گذاشتن صفت سادهٔ `[Authorize(Roles = \"User,Manager\")]` در بالای کنترلر",
                "`Resource-Based Authorization` با `AuthorizationHandler` و `IAuthorizationService`",
                "فیلتر کردن دسترسی فقط داخل کد رابط کاربری React تا دکمهٔ تیکت دیگری نمایش داده نشود",
                "خواندن مقدار `?isOwner=true` از Query String ارسالی مرورگر پیش از اجرای کوئری",
            ],
            [1],
            [
                "تعیین نقش در بالای متد نمی‌داند مالک این تیکت خاص در دیتابیس چه کسی است.",
                "",
                "کنترل سمت کلاینت هیچ مانعی در برابر `curl` یا Postman ایجاد نمی‌کند.",
                "هر ورودی از کلاینت مثل `isOwner` به‌سادگی قابل جعل است.",
            ],
            "وقتی مجوز به داده‌های خودِ رکورد (مثل `OwnerId` یا `TenantId`) وابسته است، تصمیم‌گیرنده باید شیء منبع را دریافت کند.",
            "`IAuthorizationService.AuthorizeAsync(User, ticket, requirement)` (یا فیلتر صریح مالکیت/Tenant در کوئری) کنترل دسترسی وابسته به منبع را سمت سرور اعمال می‌کند.",
        ),
        bug_line_act(
            "raj16-bola-bug",
            "یافتن رخنهٔ تغییر شناسه مالک در کد کنترلر",
            "کدام خط از این اکشن باعث آسیب‌پذیری شدید OWASP API1 (BOLA/IDOR) می‌شود و به هر کاربر لاگین‌شده اجازه می‌دهد جای شخص دیگری یا روی شرکت دیگر تیکت ثبت یا مشاهده کند؟",
            """
[Authorize]
[HttpGet("tickets")]
public async Task<IActionResult> ListMyTickets([FromQuery] string userId, CancellationToken ct)
{
    var list = await _db.Tickets.Where(t => t.OwnerId == userId).ToListAsync(ct);
    return Ok(list);
}
""",
            3,
            "دقت کن هویت کاربر در حال حاضر از کجا خوانده شده است!",
            "خواندن `userId` از Query String یا بدنهٔ درخواست به‌جای `User.FindFirstValue(ClaimTypes.NameIdentifier)` اجازه می‌دهد هر مهاجمی با تغییر `?userId=...` تمام تیکت‌های کاربران دیگر را بخواند!",
            "public async Task<IActionResult> ListMyTickets(CancellationToken ct) { var userId = User.FindFirstValue(ClaimTypes.NameIdentifier); ... }",
        ),
        fill_blank_act(
            "raj16-enum-blank",
            "الزام احراز هویت سراسری به‌صورت پیش‌فرض",
            "در پیکربندی Group مربوط به کل Endpointهای تیکتینگ، کدام متد را روی گروه فراخوانی می‌کنی تا هیچ Endpoint فراموش‌شده‌ای ناخواسته بدون توکن (`BFLA`) باز نماند؟",
            """
var adminGroup = app.MapGroup("/api/admin/tickets")
    .___("AdminOnly");
""",
            "RequireAuthorization",
            ["RequireAuthorization"],
            "متد الزام سیاست دسترسی روی MapGroup را بنویس",
            "با افزودن سیاست به Group، تمامی Endpointهای زیرمجموعه پیش‌فرض قفل می‌شوند (Deny-by-default).",
            "`RequireAuthorization(\"AdminOnly\")` روی گروه باعث می‌شود تک‌تک مسیرهای ادمین بدون تکرار Attribute روی هر اکشن، به‌طور خودکار در برابر BFLA محافظت شوند.",
        ),
        workshop_act(
            "کارگاه چندفایلی: بستن حفره‌های BOLA و BFLA در Ticketing API",
            "در کنترلر مرجع دو حفره وجود دارد: ۱) حذف تیکت برای هر کاربر لاگین‌شده باز است (`BFLA`)، ۲) خواندن جزئیات تیکت با شناسه فقط وجودش را چک می‌کند بدون بررسی `TenantId` و مالک (`BOLA`) و در ضمن `userId` را از Query می‌خواند! نسخهٔ امن کنترلر را با `User.FindFirstValue`، `[Authorize(Policy = \"AdminOnly\")]` و بررسی مالکیت/Tenant و پاسخ ضد Enumeration (`404`) بنویس.",
            """
[Authorize]
[ApiController]
[Route("api/v1/tickets")]
public sealed class SecureTicketsController(AppDbContext db) : ControllerBase
{
    [HttpGet("{id:int}")]
    public async Task<IActionResult> GetById(int id, CancellationToken ct)
    {
        var userId = User.FindFirstValue(ClaimTypes.NameIdentifier) ?? User.FindFirstValue("sub");
        var tenantId = User.FindFirstValue("tenant_id");
        if (string.IsNullOrEmpty(userId) || string.IsNullOrEmpty(tenantId)) return Forbid();
        bool isAgent = User.IsInRole("Agent") || User.IsInRole("Admin");

        var ticket = await db.Tickets
            .AsNoTracking()
            .Where(t => t.Id == id && t.TenantId == tenantId && (isAgent || t.OwnerId == userId))
            .Select(t => new TicketDetailsDto(t.Id, t.Title, t.Status, t.CreatedUtc))
            .FirstOrDefaultAsync(ct);

        return ticket is null ? NotFound() : Ok(ticket); // 404 anti-enumeration
    }

    [Authorize(Policy = "AdminOnly")]
    [HttpDelete("{id:int}")]
    public async Task<IActionResult> ForceDelete(int id, CancellationToken ct)
    {
        bool isSuperAdmin = User.IsInRole("SuperAdmin");
        var tenantId = User.FindFirstValue("tenant_id");
        if (!isSuperAdmin && string.IsNullOrEmpty(tenantId)) return Forbid();

        var deleted = await db.Tickets
            .Where(t => t.Id == id && (isSuperAdmin || t.TenantId == tenantId))
            .ExecuteDeleteAsync(ct);
        return deleted == 0 ? NotFound() : NoContent();
    }
}
""",
            "خواندن `userId` و `tenant_id` صرفاً از Claims توکن، بررسی `TenantId` در هر دو متد `GetById` و `ForceDelete` (حذف BOLA بین شرکت‌ها حتی توسط Admin سازمان)، خروجی `404` ضد Enumeration و قفل `[Authorize(Policy = \"AdminOnly\")]` هر دو آسیب‌پذیری OWASP API1 و API5 را کامل می‌بندد.",
            "یادآوری: هیچ‌وقت شناسهٔ کاربر یا سازمان را از `[FromQuery]` یا بدنه نگیر، روی اکشن مدیریتی `Policy` صریح بگذار و برای تیکت سازمان غیر از خود کاربر `NotFound()` برگردان.",
            "بازنویسی `GetById` با بررسی Tenant/مالکیت و خروجی ۴۰۴ ضد Enumeration، و قفل کردن `ForceDelete` با سیاست `AdminOnly`.",
            [
                "حذف `userId` از پارامترهای اکشن و خواندن `NameIdentifier` / `tenant_id` از `User` Claims",
                "بررسی مالکیت (`OwnerId == userId`) و ایزوله‌سازی سازمان (`TenantId`) در سرور و بازگرداندن `404` در نبود دسترس",
                "قفل کردن اکشن ادمین `ForceDelete` با `[Authorize(Policy = \"AdminOnly\")]` برای رفع BFLA",
            ],
            placeholder="کد کنترلر ایمن‌شده SecureTicketsController را بنویس",
            code="// Fix BOLA/IDOR + BFLA + Tenant isolation",
            files={
                "Controllers/VulnerableTicketsController.cs": """
[Authorize]
[ApiController]
[Route("api/v1/tickets")]
public sealed class VulnerableTicketsController(AppDbContext db) : ControllerBase
{
    [HttpGet("{id:int}")]
    public async Task<IActionResult> GetById(int id, [FromQuery] string userId, CancellationToken ct)
    {
        // BOLA: ignores tenant and accepts spoofable userId query string!
        var ticket = await db.Tickets.FindAsync([id], ct);
        return ticket is null ? NotFound() : Ok(ticket);
    }

    [HttpDelete("{id:int}")]
    public async Task<IActionResult> ForceDelete(int id, CancellationToken ct)
    {
        // BFLA: any logged-in customer can delete ANY ticket!
        var rows = await db.Tickets.Where(t => t.Id == id).ExecuteDeleteAsync(ct);
        return rows == 0 ? NotFound() : NoContent();
    }
}
""",
            },
            act_id="raj16-workshop",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="انسداد قطعی مهم‌ترین آسیب‌پذیری‌های OWASP API Top 10 یعنی دسترسی غیرمجاز به رکوردهای دیگران (`BOLA/IDOR`) و اجرای توابع مدیریتی توسط کاربر عادی (`BFLA`).",
        when_not_to_use="برای منابع کاملاً عمومی و بدون مالک (مانند فهرست راهنمای عمومی سایت با `[AllowAnonymous]`) چک کردن `OwnerId` بی‌مورد است.",
        prerequisites_note="مبتنی بر `HttpContext.User` و احراز هویت JWT از `RAJ14`.",
        review_deep_summary="Authorization پس از Authentication می‌آید و سه سطح دارد: Role، Policy و Resource-Based (`IAuthorizationService`). هرگز `UserId`/`TenantId` را از کلاینت نگیر؛ فقط از Claims امضاشده بخوان. برای جلوگیری از `BOLA (API1)` مالکیت/Tenant را در کوئری یا `AuthorizationHandler` چک کن (و برای منابع بیگانه معمولاً `404` ضد Enumeration بده). برای بستن `BFLA (API5)` روی کل گروه‌ها `RequireAuthorization` و سیاست‌های `AdminOnly` بگذار. `Guid` هرگز جای Authorization را نمی‌گیرد.",
        red_flags=[
            "اعتماد به `userId` یا `tenantId` ارسالی در Query String / Body JSON در کنار داشتن توکن JWT",
            "ادعای اینکه تغییر شناسه‌های عددی به `Guid` مشکل IDOR/BOLA را حل می‌کند",
            "مخفی کردن مسیر ادمین صرفاً در UI بدون قفل `Authorize(Policy)` سمت سرور (`BFLA`)",
        ],
        project_checklist=[
            "تمامی اکشن‌های **Ticketing API** را ممیزی کن که `OwnerId` و `TenantId` صرفاً از `ClaimsPrincipal` بیایند و هیچ کوئری تک‌رکوردی (`FindAsync(id)`) بدون بررسی دسترسی رها نشده باشد.",
            "سیاست `FallbackPolicy` یا `.RequireAuthorization()` گروهی را اعمال کن و Endpointهای ادمین را صریح با `Policy = \"AdminOnly\"` ببند.",
        ],
        interview=interview_challenge(
            "ممیزی کامل BOLA (IDOR)، BFLA و ضد-Enumeration در سرویس چندسازمانی",
            "تست نفوذ نشان داده کاربرِ شرکت A وقتی آدرس `GET /api/tickets/502` می‌فرستد، می‌تواند تیکت محرمانهٔ شرکت B را ببیند و حتی `DELETE /api/tickets/502` را اجرا کند، در حالی که برنامه‌نویس بالای کنترلر `[Authorize]` نوشته و کلیدهای تیکت را هم به `Guid` تغییر داده بود! دلیل ناکارآمدی هر دو کار، راه‌حل سه-لایه و انتخاب `404` یا `403` چیست؟",
            """
[Authorize]
[HttpGet("{id:guid}")]
public async Task<IActionResult> Get(Guid id) => Ok(await _db.Tickets.FindAsync(id));
""",
            [
                "در طراحی سیستم، `Resource-Based Authorization` (`IAuthorizationService`) را چه زمانی باید در کنار فیلتر دیتابیس به کار برد؟",
            ],
            "داشتن `[Authorize]` به تنهایی فقط احراز هویت (`401`) را چک می‌کند (نه مالکیت رکورد و نه سطح دسترسی تابع)، و `Guid` هم فقط حدس زدن آیدی را سخت می‌کند (Security through Obscurity) نه بستن BOLA چون ممکن است از لاگ یا لینک لو برود! بنابراین هم **BOLA/IDOR** (دیدن تیکت شرکت دیگر در `GET`) و هم **BFLA** (فراخوانی متد `DELETE` مدیریتی توسط کاربر عادی) رخ داده است. راه‌حل درست: ۱) برای بستن BFLA روی متدها و گروه‌ها Policy صریح (`[Authorize(Policy = \"AdminOrOwner\")]`) و `FallbackPolicy` بگذاریم؛ ۲) برای بستن BOLA، **`TenantId` و `UserId` را منحصراً از Claims توکن بخوانیم** و هم در سطح کوئری (`EF Core Global Query Filter` یا شرط صریح `Where(t => t.Id == id && t.TenantId == tenantId)`) و هم برای قوانین پیچیده‌تر (مثل «نویسنده فقط تا ۱۵ دقیقه یا زمانی که وضعیت Open است حق ویرایش دارد») از **`IAuthorizationService.AuthorizeAsync(User, ticket, requirement)`** کمک بگیریم؛ ۳) هنگام دسترسی غیرمجاز به منبع یک Tenant/کاربر دیگر، پاسخ **`404 Not Found`** بدهیم تا با `403` به مهاجم اطلاع ندهیم این منبع در سیستم وجود دارد (**Anti-Enumeration**).",
            [
                rubric_item("تشخیص دقیق BOLA/IDOR در GET و BFLA در DELETE و رد کفاف `[Authorize]` یا `Guid`", 35, "ادعای اینکه استفاده از `Guid` جایگزین کافی برای Authorization است"),
                rubric_item("ترکیب قفل `TenantId`/`OwnerId` از Claims در کوئری + Policy + `IAuthorizationService`", 40, "گرفتن TenantId از هدر یا Query کلاینت بدون اعتبارسنجی در برابر توکن"),
                rubric_item("تشریح کاربرد `404 Not Found` به‌عنوان ضد-Enumeration در برابر `403 Forbidden`", 25, ""),
            ],
        ),
    ),
)


RAJ17 = ra_unit(
    17,
    3,
    "CORS عمیق (Preflight OPTIONS) و مرز واقعی CSRF در APIهای Bearer در برابر Cookie",
    "Same-Origin Policy (سیاست امنیتی مرورگر، نه Postman/curl!)؛ درخواست ساده vs Preflight OPTIONS؛ جایگاه UseCors؛ باگ/اکسپلویت AllowAnyOrigin + AllowCredentials و انعکاس کور Origin؛ تفاوت CSRF در Cookie vs Bearer Token",
    "حذف خطاهای گیج‌کنندهٔ CORS در مرورگر بدون باز کردن رخنهٔ امنیتی سرقت اطلاعات کاربر و درک دقیق جایگاه واقعی محافظت CSRF",
    "جمله‌های «با یه خط کد `AllowAnyOrigin` کل CORS را باز کن!» یا «برای API مبتنی بر Header `Authorization: Bearer` حتماً Anti-Forgery CSRF بگذار!» دو دام کلاسیک مصاحبه‌ها هستند که اینجا ریشه‌کن می‌شوند.",
    prerequisites=["RAJ06", "RAJ15"],
    example="""
// شبیه‌سازی موتور بررسی Origin امن در برابر لیست مجاز:
var allowedOrigins = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
{
    "https://app.ticketing.ir",
    "https://admin.ticketing.ir"
};

Console.WriteLine("Allowed origin: " + EvaluateCors("https://app.ticketing.ir", allowAnyOrigin: false, allowCreds: true, allowedOrigins));
Console.WriteLine("Wildcard+Creds trap: " + EvaluateCors("https://app.ticketing.ir", allowAnyOrigin: true, allowCreds: true, allowedOrigins));
Console.WriteLine("Evil origin blocked: " + EvaluateCors("https://evil-phish.com", allowAnyOrigin: false, allowCreds: true, allowedOrigins));

static string EvaluateCors(string requestOrigin, bool allowAnyOrigin, bool allowCreds, HashSet<string> whitelist)
{
    if (allowAnyOrigin && allowCreds)
        return "FORBIDDEN PROTOCOL COMBO: AllowAnyOrigin() + AllowCredentials() throws/is illegal in CORS!";
    return whitelist.Contains(requestOrigin)
        ? $"Access-Control-Allow-Origin: {requestOrigin}, Access-Control-Allow-Credentials: true"
        : "No CORS header returned (Browser blocks JS from reading response!)";
}
""",
    example_output="""
Allowed origin: Access-Control-Allow-Origin: https://app.ticketing.ir, Access-Control-Allow-Credentials: true
Wildcard+Creds trap: FORBIDDEN PROTOCOL COMBO: AllowAnyOrigin() + AllowCredentials() throws/is illegal in CORS!
Evil origin blocked: No CORS header returned (Browser blocks JS from reading response!)
""",
    sessions=[
        session(
            "Same-Origin Policy، درخواست `OPTIONS Preflight` و تلهٔ کشندهٔ CORS",
            "چرایی اجرای CORS در مرورگر (نه curl)، سازوکار OPTIONS و خطر AllowAnyOrigin + AllowCredentials",
            """### مهم‌ترین حقیقت CORS و تعریف دقیق `Origin`

**CORS (اشتراک منابع متقابل)** هیچ درخواستی را از `curl`، Postman یا سرور هکر مسدود نمی‌کند! این **مرورگر** کاربر است که به دلیل **Same-Origin Policy (سیاست هم‌ریشگی)** اجازه نمی‌دهد سایت `https://evil.com` پاسخ حساب تو را در `https://api.bank.com` بخواند.

توجه کن که در وب **`Origin = Scheme + Host + Port`** است؛ یعنی `https://app.ticketing.ir` با `http://app.ticketing.ir` یا `https://app.ticketing.ir:3000` هم‌ریشه نیست و در `.WithOrigins(...)` هرگز اسلش انتهایی (`/`) نگذار!

### درخواست ساده vs Preflight `OPTIONS` و هدر `Access-Control-Expose-Headers`

| نوع درخواست در مرورگر | شرط‌ها | آیا `OPTIONS Preflight` می‌فرستد؟ |
| --- | --- | --- |
| **Simple Request** | متدهای `GET`/`HEAD`/`POST` + فقط یکی از `Content-Type`های فرم (`application/x-www-form-urlencoded`، `multipart/form-data` یا `text/plain`) و بدون هدر سفارشی | **خیر!** (مستقیم به سرور می‌رسد — خطر CSRF روی کوکی!) |
| **Preflighted Request** | متد `PUT`/`DELETE`/`PATCH`، بدنهٔ `application/json` یا هدر `Authorization: Bearer ...` | **بله!** (مرورگر اول `OPTIONS` بی‌توکن می‌فرستد) |

در تنظیم `CorsPolicyBuilder` به این موارد دقت کن: با **`.SetPreflightMaxAge(TimeSpan.FromMinutes(10))`** پاسخ `OPTIONS` را در مرورگر کش کن، و **`UseCors`** حتماً پیش از `UseAuthentication`/`UseAuthorization` بیاید.

- **نکتهٔ `Access-Control-Expose-Headers` و `Vary: Origin`:** مرورگر به‌طور پیش‌فرض هدرهای پاسخ مثل `Location`, `ETag` یا `Retry-After` را به JS نشان نمی‌دهد مگر **`.WithExposedHeaders("Location", "ETag", "Retry-After")`** بگذاری. همچنین در پشتیبانی از چند دامنه در `WithOrigins(...)`, ASP.NET Core خودش هدر **`Vary: Origin`** می‌فرستد تا CDN پاسخ یک دامنه را به دامنهٔ دیگر ندهد!

### دو اشتباه مرگبار امنیتی در CORS

1. **ترکیب `.AllowAnyOrigin().AllowCredentials()`:** این کار در مشخصات HTTP ممنوع است و ASP.NET Core هنگام راه‌اندازی استثنا پرتاب می‌کند (چون اجازه به هر سایت ناشناس برای ارسال درخواست با کوکی یعنی دزدیدن کامل اطلاعات!).
2. **ترفند فاجعه‌بارِ `.SetIsOriginAllowed(_ => true).AllowCredentials()` یا انعکاس کورکورانهٔ `Origin`:** بعضی‌ها برای دور زدن خطای بالا، هر `Origin`ی را عیناً تایید می‌کنند؛ اما با این کار سایت `https://evil.com` همراه با **کوکی نشست** به API درخواست می‌زند و داده‌ها را می‌دزدد! همیشه دامنه‌های دقیق (`WithOrigins(...)`) را Whitelist کن.""",
            """
// نمونه پیکربندی صحیح و سخت‌گیرانهٔ CORS با دامنه‌های Whitelist:
var allowed = new[] { "https://app.ticketing.ir" };
Console.WriteLine("WithOrigins strict list count=" + allowed.Length + ", Preflight MaxAge=600s");
""",
            """
WithOrigins strict list count=1, Preflight MaxAge=600s
""",
            "گذاشتن `.SetIsOriginAllowed(_ => true).AllowCredentials()` در Production، یا تصور اینکه تنظیم CORS مانع ارسال درخواست از ابزارهای غیراز مرورگر مثل Postman/curl می‌شود.",
            "بگو اگر سروری درخواست فرم سادهٔ `POST /api/tickets/5/close` را با احراز هویت کوکی از یک دامنهٔ غیرمجاز در بک‌اند اجرا کند و تنها بعد از بستن تیکت هدر `Access-Control-Allow-Origin` نفرستد چه خطری پیش می‌آید.",
            "چون فرم HTML با `application/x-www-form-urlencoded` یک Simple Request است، مرورگر بدون `OPTIONS Preflight` درخواست `POST` را همراه کوکی به سرور می‌فرستد و تیکت را می‌بندد؛ CORS تنها جلوی خواندن پاسخ توسط سایت بیگانه را می‌گیرد (جلوگیری از اجرا نیازمند CSRF است!).",
            ["raj17-cors-bug"],
            resume_index=0,
            after_text="""حالا به همان پرسش مهم رسیدیم: وقتی Auth با **Header Bearer** است در برابر وقتی Auth با **Cookie** است، وضعیت خطرات **CSRF** دقیقاً چه فرقی می‌کند؟""",
        ),
        session(
            "مرز واقعی CSRF: چرا Cookie نیازمند دفاع است اما Header `Authorization: Bearer` نیست؟",
            "تشریح مکانیزم Cross-Site Request Forgery، نقش SameSite=Strict/Lax و IAntiforgery در ASP.NET Core",
            """### CSRF (تزریق درخواست از سایت دیگر) دقیقاً چطور کار می‌کند؟

فرض کن به سایت بانکی لاگین هستی و **کوکی نشست** درون مرورگرت ذخیره شده است. حالا یک صفحهٔ مخربِ `evil.com` را باز می‌کنی؛ آن صفحه یک فرم HTML مخفی می‌فرستد به آدرس `POST https://api.bank.com/transfer`.

نکتهٔ خطرناک: **مرورگر کوکی‌های آن دامنه را به‌شکل خودکار همراه هر درخواست به آن دامنه می‌فرستد!** بنابراین سرور `bank.com` کوکیِ معتبر تو را می‌بیند و پول را جابه‌جا می‌کند!

### جدول طلایی مصاحبه: چه زمانی API در معرض CSRF است؟

| روش ارسال توکن احراز هویت | آیا مرورگر خودکار می‌فرستد؟ | نیاز به دفاع CSRF (`SameSite` / Antiforgery)؟ | توضیح فنی دقیق |
| --- | --- | --- | --- |
| **Cookie Authentication** (از جمله کوکی Refresh Token!) | **بله — خودکار!** | **بله — صددرصد ضروری!** | مرورگر بدون دخالت جاوااسکریپت روی درخواست‌های متقابل کوکی می‌فرستد؛ پس حتماً **`SameSite = Strict`/`Lax`** و در فرم‌های تغییر حالت **`IAntiforgery` (`X-CSRF-TOKEN`)** لازم است |
| **سربرگ صریح `Authorization: Bearer <jwt>`** | **خیر!** | **خیر!** | جاوااسکریپتِ `evil.com` نه دسترسی به حافظهٔ تبِ تو دارد تا توکن بخواند و نه مرورگر هیچ‌وقت خودش هدر `Authorization` را به درخواست‌های متقابل اضافه می‌کند |

- **تنظیمات `SameSite` در کوکی:** مقدار **`SameSite=Strict`** کوکی را حتی هنگام کلیک از ایمیل هم نمی‌فرستد (مناسب Refresh Cookie روی `/api/auth/refresh`)؛ **`SameSite=Lax`** اجازهٔ `GET`های پیوندی عادی را می‌دهد و `POST` متقابل را می‌بندد؛ و **`SameSite=None`** (فقط روی HTTPS) در همه جا می‌فرستد!

- **محافظت `Sec-Fetch-Site` و `IAntiforgery` در SPA و فرم:** در مسیرهای کوکی‌محور کنار هدر مرورگر **`Sec-Fetch-Site`** (هدر غیرقابل جعل در JS که برای بیگانه `cross-site` می‌دهد)، با **`IAntiforgery`** هنگام ورود SPA با `GetAndStoreTokens` کوکی داخلی `HttpOnly` ست می‌شود و باید مقدار `tokens.RequestToken!` را صریح درون کوکیِ قابل خواندن در JS (`XSRF-TOKEN`) بنویسی تا فرانت‌اند آن را در هدر `X-CSRF-TOKEN` برگرداند و سرور با `ValidateRequestAsync` بسنجد:

```csharp
builder.Services.AddAntiforgery(o => o.HeaderName = "X-CSRF-TOKEN");
// صدور اولیه برای SPA در Endpoint ورود/توکن:
// var tokens = antiforgery.GetAndStoreTokens(httpContext);
// httpContext.Response.Cookies.Append("XSRF-TOKEN", tokens.RequestToken!, new CookieOptions { HttpOnly = false, Secure = true, SameSite = SameSiteMode.Strict });
// سپس در Endpointهای تغییر حالتِ کوکی‌محور:
await antiforgery.ValidateRequestAsync(httpContext); // رد خودکار بدون X-CSRF-TOKEN معتبر!
```

```output
// خروجی ساختار: ترکیب SameSite=Strict، هدر Sec-Fetch-Site و IAntiforgery راه CSRF را کامل می‌بندد
```""",
            """
// تطبیق سطح خطر CSRF با مکانیزم ارسال Credential:
Console.WriteLine("Header Authorization: Bearer  => AutoSentByBrowser=False => CSRF Risk=None");
Console.WriteLine("Session/Refresh Cookie (None) => AutoSentByBrowser=True  => Needs SameSite=Strict/Lax + Antiforgery");
""",
            """
Header Authorization: Bearer  => AutoSentByBrowser=False => CSRF Risk=None
Session/Refresh Cookie (None) => AutoSentByBrowser=True  => Needs SameSite=Strict/Lax + Antiforgery
""",
            "تصور اینکه CORS جایگزین حفاظت CSRF است، یا فراموش کردن دفاع `SameSite`/`Antiforgery` روی Endpointهایی که به کوکی متکی هستند (مثل `/api/auth/refresh`).",
            "توضیح بده چرا روی مسیرهایی که فقط هدر `Authorization: Bearer ...` می‌گیرند نیازی به Anti-Forgery Token نیست، اما برای `/api/auth/refresh` کوکی‌محور چرا دفاع CSRF لازم می‌شود.",
            "عدم ارسال خودکار هدر Authorization توسط مرورگر (عدم نیاز به CSRF در مسیرهای صرفاً Bearer) در برابر نیاز جدیِ مسیرهای کوکی‌محور (`/refresh`) به `SameSite=Strict`.",
            ["raj17-csrf-choice", "raj17-origin-blank"],
            resume_index=1,
            after_text="""در فصل پایانیِ فاز امنیت (`RAJ18`)، API را با **Rate Limiting داخلی `.NET`، محدودیت بدنه (`413`)، Security Headers و مدیریت امن اسرار (`ValidateOnStart`)** سخت‌سازی می‌کنیم.""",
        ),
    ],
    activities=[
        bug_line_act(
            "raj17-cors-bug",
            "یافتن رخنهٔ بحرانی انعکاس همه مبداها در سیاست مبدا",
            "کدام خط از این تنظیمات CORS در `Program.cs` عملاً تمام محدودیت دامنه‌ها را دور زده و اجازه می‌دهد هر سایت مهاجمی همراه با کوکی‌های کاربر داده‌های خصوصی را بخواند؟",
            """
builder.Services.AddCors(o => o.AddPolicy("Spa", p => p
    .WithMethods("GET", "POST", "DELETE")
    .AllowAnyHeader()
    .SetIsOriginAllowed(_ => true)
    .AllowCredentials()));
""",
            4,
            "تابع بازگشتی که همیشه `true` برمی‌گرداند عملاً معادل باز کردن دست همهٔ وب‌سایت‌ها برای خواندن پاسخ با اعتبارنامهٔ کاربر است!",
            "استفاده از `.SetIsOriginAllowed(_ => true)` همراه `.AllowCredentials()` خطرناک‌ترین ترفند دور زدن محدودیت `AllowAnyOrigin + AllowCredentials` است؛ حتماً باید آرایهٔ دقیق دامنه‌های مجاز را به `.WithOrigins(\"https://app.ticketing.ir\")` بدهی.",
            ".WithOrigins(\"https://app.ticketing.ir\")",
        ),
        choice_act(
            "raj17-csrf-choice",
            "تشخیص دقیق مرز نیاز به CSRF",
            "در پروژه‌ای تمام اکشن‌های کاری از `Authorization: Bearer <jwt>` استفاده می‌کنند، ولی Endpoint تمدید توکن (`POST /api/auth/refresh`) از کوکی `HttpOnly` می‌خواند. تحلیل درست کدام است؟",
            [
                "هیچ‌کدام به حفاظت CSRF نیاز ندارند چون همهٔ Endpointها از نوع REST JSON هستند",
                "`Bearer` ایمن است ولی `/refresh` کوکی می‌خواند و `SameSite=Strict` می‌خواهد",
                "فقط گذاشتن `.WithOrigins(...)` در CORS تمام حملات CSRF فرم‌های مخفی HTML را در سرور ناممکن می‌کند",
                "کافی است کدهای پاسخ خطای `/api/auth/refresh` را از ۴۰۱ به ۴۰۴ تغییر دهیم تا مشکل CSRF در فرم‌ها حل شود",
            ],
            [1],
            [
                "اگر Endpointی به کوکی اتکا کند و `SameSite=None` داشته باشد، حتی با JSON/Form می‌تواند هدف CSRF قرار بگیرد.",
                "",
                "درخواست‌های سادهٔ فرم HTML می‌توانند بدون CORS Preflight با کوکی به سرور برسند و عملیات تغییر حالت را اجرا کنند!",
                "تغییر کد وضعیت خروجی جلوی ارسال کوکیِ خودکار از سوی مرورگر را نمی‌گیرد.",
            ],
            "CSRF دقیقاً سوءاستفاده از «ارسال خودکار کوکی توسط مرورگر» است.",
            "هدر `Authorization: Bearer` خودکار توسط مرورگر فرستاده نمی‌شود پس در برابر CSRF ایمن است؛ اما کوکی `/auth/refresh` چون اتوماتیک ارسال می‌شود به `SameSite=Strict` یا هدر سفارشی/Antiforgery نیاز دارد.",
        ),
        fill_blank_act(
            "raj17-origin-blank",
            "محدود کردن سیاست مبدا به دامنه‌های تاییدشده",
            "برای بستن رخنهٔ انعکاس کورکورانهٔ دامنه در پیکربندی CORS، جای خالی را با متد استانداردِ پذیرش فهرست مشخص مبداها پر کن.",
            """
builder.Services.AddCors(options =>
{
    options.AddPolicy("TicketingWeb", policy => policy
        .___("https://app.ticketing.ir")
        .AllowAnyMethod()
        .AllowAnyHeader()
        .AllowCredentials());
});
""",
            "WithOrigins",
            ["WithOrigins"],
            "متد تعیین دامنه‌های دقیق مجاز روی CorsPolicyBuilder را بنویس",
            "این متد یک یا چند رشتهٔ دقیق URL مبدأ را به‌عنوان Whitelist می‌گیرد.",
            "`.WithOrigins(...)` دقیقاً فقط همان دامنه‌های تاییدشدهٔ محصول را می‌پذیرد و با `.AllowCredentials()` هم کاملاً ایمن و قانونی است.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="رفع خطاهای بلوکه شدن کلاینت وب در `OPTIONS Preflight` بدون سقوط به رخنهٔ خطرناک `.SetIsOriginAllowed(_ => true)` و پیاده‌سازی حفاظت CSRF دقیقاً در جای واقعی نیازش (مسیرهای کوکی‌محور).",
        when_not_to_use="وقتی کلاینت‌ها فقط اپلیکیشن‌های موبایل بومی یا سرویس‌های بک‌اند هستند (`curl`/gRPC) و هیچ کد مرورگر بین-دامنه‌ای صدا نمی‌زند، CORS اصلاً تاثیری ندارد و می‌توانی هیچ مبدأیی باز نگذاری.",
        prerequisites_note="مبتنی بر ترتیب `UseRouting -> UseCors -> UseAuthentication` از `RAJ06` و کوکی `HttpOnly` از `RAJ15`.",
        review_deep_summary="CORS یک سیاست دفاعی در **مرورگر** است (`curl`/Postman آن را نادیده می‌گیرند). برای درخواست‌های دارای JSON یا `Bearer`، مرورگر پیش از درخواست اصلی یک **`OPTIONS Preflight`** بدون توکن می‌فرستد؛ پس `UseCors` باید بعد از `UseRouting` و قبل از `UseAuthentication` باشد. هرگز `.AllowAnyOrigin()` یا `.SetIsOriginAllowed(_ => true)` را کنار `.AllowCredentials()` نگذار؛ فقط از `.WithOrigins(...)` دقیق استفاده کن. درخواست‌های صرفاً `Bearer` آسیب‌پذیر به CSRF نیستند، اما مسیرهای متکی بر **کوکی** (مثل `/api/auth/refresh`) حتماً به **`SameSite=Strict` + توکن/هدر Antiforgery** نیاز دارند.",
        red_flags=[
            "توصیه به `.SetIsOriginAllowed(_ => true).AllowCredentials()` در محیط Production برای ساکت کردن خطای CORS",
            "تصور اینکه CORS حملات از طریق `curl` یا کلاینت‌های غیرمرورگری را مسدود می‌کند",
            "نادیده گرفتن خطر CSRF در مسیرهایی که کوکی احراز هویت/Refresh را می‌پذیرند",
        ],
        project_checklist=[
            "پیکربندی CORS در **Ticketing API** را با `.WithOrigins(...)` خوانده‌شده از تنظیمات محیطی ببند و جایگاه `UseCors()` پیش از `UseAuthentication()` را تایید کن.",
            "مسیر `/api/auth/refresh` مبتنی بر کوکی را بررسی کن که هم `SameSite=Strict` دارد و هم با نداشتن هدر/تطابق مجاز رد می‌شود.",
        ],
        interview=interview_challenge(
            "تشخیص اکسپلویت `SetIsOriginAllowed(_ => true)`، چرخه `OPTIONS Preflight` و رابطه CORS با CSRF",
            "یک برنامه‌نویس می‌خواهد بدون خطای مرورگر، درخواست‌های React همراه با کوکی‌های کاربر را بپذیرد؛ چون `.AllowAnyOrigin().AllowCredentials()` خطا داده، آن را به `.SetIsOriginAllowed(_ => true).AllowCredentials()` تغییر داده و گفته: «ضمناً چون CORS را ست کردیم، دیگر نیازی به چک CSRF روی مسیرهای کوکی نداریم و دیگر هکری با curl نمی‌تواند صدایش بزند!» چند اشتباه مهلک در این صحبت است؟",
            """
// Audited dangerous code:
policy.SetIsOriginAllowed(_ => true).AllowAnyMethod().AllowAnyHeader().AllowCredentials();
""",
            [
                "اگر کل API فقط با هدر `Authorization: Bearer ...` و بدون هیچ کوکی کار کند، چرا معمولاً نیاز به محافظت CSRF ندارد؟",
            ],
            "چهار اشتباه جدی وجود دارد: ۱) **اکسپلویت `.SetIsOriginAllowed(_ => true).AllowCredentials()`:** این خط دقیقاً معادل Reflection کورکورانهٔ `Origin` است! حالا *هر* سایت مخربی (`evil.com`) می‌تواند به API تو درخواست با **کوکی نشست (`AllowCredentials`)** بزند و **پاسخ JSON را هم بخواند!** باید منحصراً از `.WithOrigins(...)` با دامنه‌های دقیق Whitelist استفاده کرد. ۲) **CORS جلوی `curl`/Postman/سرویس هکر را نمی‌گیرد:** CORS فقط در مرورگر اعمال می‌شود و به هیچ وجه جایگزین Auth و Rate Limiting نیست. ۳) **CORS جایگزین CSRF نیست:** مرورگر فرم‌های سادهٔ `POST` HTML را بدون Preflight و همراه با کوکی می‌فرستد و تغییر سرور رخ می‌دهد! مسیرهای کوکی‌محور (از جمله `/api/auth/refresh`) همچنان به `SameSite=Strict` و `Antiforgery` نیاز دارند. ۴) پاسخ سؤال پیگیری: در APIهای صرفاً `Authorization: Bearer ...` مرورگر هرگز خودش خودکار این هدر را همراه درخواست بین-سایتی اضافه نمی‌کند و سایت ثالث نیز دسترسی خواندن توکن از تبِ ما ندارد؛ بنابراین مسیرهای فاقد کوکی در برابر CSRF آسیب‌پذیر نیستند (هرچند اگر در `localStorage` باشد خطر XSS بسیار مهم‌تر است!).",
            [
                rubric_item("کشف حفره بحرانی `SetIsOriginAllowed(_ => true) + AllowCredentials` و الزام `.WithOrigins(...)` دقیق", 35, "تایید این ترفند به عنوان راهکار مجاز Production"),
                rubric_item("تاکید بر اینکه CORS فقط در مرورگر است و جلوی curl یا درخواست ساده CSRF روی کوکی را نمی‌گیرد", 35, "گفتن اینکه CORS جلوی هر درخواست غیرمجاز یا curl را هم در سرور می‌گیرد"),
                rubric_item("توضیح دقیق چرایی بی‌خطر بودن نسبی Bearer Header در برابر CSRF نسبت به کوکی خودکار", 30, ""),
            ],
        ),
    ),
)


RAJ18 = ra_unit(
    18,
    3,
    "سخت‌سازی API، محدودسازی نرخ (RateLimiter)، سقف بدنه (413) و اسرار",
    "OWASP API4 (Unrestricted Resource Consumption)؛ محدودیت حجم بدنه Kestrel (413)؛ AddRateLimiter داخلی .NET (Fixed Window، Sliding Window، Token Bucket، Concurrency + Partition Key بر پایه User/ApiKey vs NAT IP + 429 + Retry-After)؛ Security Headers؛ Secrets و ValidateOnStart",
    "ایستادگی API در برابر طوفان درخواست (DoS / Brute Force) و جلوگیری از بوت شدن سرور با تنظیمات خراب یا نشت کلیدها",
    "فاز ۳ امنیت با **محدودسازی مصرف منابع (OWASP API4)** کامل می‌شود: چرا هر کاربر پشت IP مشترکِ شرکت یا اینترنت موبایل با کلید IP قفل می‌شود و تفاوت ۴ الگوریتم RateLimiter چیست؟",
    prerequisites=["RAJ06", "RAJ16", "RAJ17"],
    example="""
using System.Threading.RateLimiting;

using var limiter = new FixedWindowRateLimiter(new FixedWindowRateLimiterOptions
{
    PermitLimit = 2,
    Window = TimeSpan.FromMinutes(1),
    QueueLimit = 0
});

for (int i = 1; i <= 3; i++)
{
    using var lease = await limiter.AcquireAsync(permitCount: 1);
    if (lease.IsAcquired)
        Console.WriteLine($"Request #{i}: 200 OK (Allowed)");
    else
    {
        var retry = lease.TryGetMetadata(MetadataName.RetryAfter, out var ts) ? (int)Math.Ceiling(ts.TotalSeconds) : 60;
        Console.WriteLine($"Request #{i}: 429 Too Many Requests | Retry-After={retry}s");
    }
}
""",
    example_output="""
Request #1: 200 OK (Allowed)
Request #2: 200 OK (Allowed)
Request #3: 429 Too Many Requests | Retry-After=60s
""",
    sessions=[
        session(
            "محدودسازی نرخ (`AddRateLimiter` در `.NET`)، چهار الگوریتم و کلید پارتیشن درست",
            "انتخاب میان Fixed، Sliding، Token Bucket و Concurrency و جلوگیری از مسدود کردن ده‌ها کاربر بی‌گناه پشت یک IP شرکتی (NAT)",
            """> **به زبان ساده:** محدودسازی نرخ (`Rate Limiting`) مثل نوبت‌دهی در بانک است؛ اگر کسی بخواهد در یک ثانیه هزار بار درخواست بفرستد یا بستهٔ غول‌پیکر بفرستد، سرور قبل از اشغال منابع ردش می‌کند.

### دفاع در برابر مصرف بی‌رویهٔ منابع (**OWASP API4**): Rate Limit + `413`

بدون **Rate Limiting (محدودسازی نرخ درخواست)** و سقف اندازهٔ درخواست، مهاجم با چند ثانیه ارسال رگبار به `/login` (حملهٔ Brute Force) یا فرستادن یک بدنهٔ JSON ۵۰۰ مگابایتی، سرور را از کار می‌اندازد!

- **سقف بدنه در Kestrel (`MaxRequestBodySize`):** به‌صورت پیش‌فرض Kestrel تا ~۳۰ مگابایت بدنه می‌پذیرد؛ برای Endpointهای سادهٔ JSON می‌توانی با `[RequestSizeLimit(1_048_576)]` سقف ۱ مگابایت بگذاری تا بدنه‌های بزرگتر همان ابتدا با **`413 Content Too Large`** رد شوند!

### چهار الگوریتم توکار `System.Threading.RateLimiting` در `.NET`

| الگوریتم | نحوهٔ کارکرد به زبان ساده | بهترین جای استفاده |
| --- | --- | --- |
| **Fixed Window** | مثلاً ۱۰۰ درخواست در هر دقیقهٔ ساعتی (ساده ولی مرز دقیقه خطر **Burst ۲ برابری** در ثانیه ۵۹ و ثانیه ۰۱ دارد!) | مسیرهای عمومی ساده |
| **Sliding Window (`SlidingWindowRateLimiter`)** | پنجره را به چند تکه (Segment) تقسیم می‌کند تا پرش مرزی از بین برود | جلوگیری از دور زدن سقف در مرز دقیقه |
| **Token Bucket (`AddTokenBucketLimiter` / `TokenBucket`)** | سطل توکن با نرخ ثابت پر می‌شود؛ هم **جهش کوتاه‌مدت مجاز (`Burst`)** را راه می‌دهد هم نرخ میانگین را کنترل می‌کند | APIهای تجاری عمومی، Webhook، تیکتینگ |
| **Concurrency Limiter** | اجازهٔ هم‌زمانی مثلاً فقط ۱۰ درخواست *در لحظه* روی عملیات سنگین | تولید PDF، گزارش سنگین یا عملیات پرمصرف CPU |

### دام معروف Partition Key: NAT، پیش‌فرض `503` (!)، و کش توزیع‌شده در Redis

- **NAT (ترجمهٔ نشانی شبکه):** ده‌ها کارمند یک سازمان یا هزاران گوشی موبایل پشت یک IP خروجی مشترک شبکه می‌شوند؛ پس اگر روی `/api/tickets` فقط بر اساس **`HttpContext.Connection.RemoteIpAddress`** محدودیت بگذاری، **یک کاربر شلوغ کل سازمان را قفل می‌کند!** کلید مسیر احرازشده باید `UserId`/`TenantId`/`ApiKey` باشد.
- **تلهٔ مهم `.NET` — پیش‌فرض `RejectionStatusCode` برابر `503` است نه `429`!** اگر یادت برود تنظیمات **`RateLimitOptions`** را (با **`QueueLimit = 0`** برای رد فوری بدون انباشت صف در حافظه) همراه **`options.RejectionStatusCode = StatusCodes.Status429TooManyRequests`** و رویداد `OnRejected` برای هدر `Retry-After` ست کنی، کاربر `503` بدون هدر انتظار می‌گیرد یا رم زیر صف درخواست پر می‌شود!
- **سلامت پاد در Kubernetes (`/health/live` و `/health/ready`) و کش توزیع‌شده (Redis):** هر **پاد (Pod — یک نمونهٔ مستقل سرویس روی Kubernetes)** پراب سلامت `/health/live` (نشانهٔ زنده بودن پروسس) و `/health/ready` (آمادگی دریافت ترافیک) دارد که باید `.DisableRateLimiting()` داشته باشند تا در شلوغی با `429` ری‌استارت نشوند! بعلاوه نرخ‌شمار بومی درون RAM هر پاد می‌شمارد (با ۵ پاد سقف ۵ برابر می‌شود)، پس برای سقف دقیق سراسری از Gateway یا **Redis** استفاده کن:

```csharp
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests; // حیاتی: پیش‌فرض ۵۰۳ است!
    options.OnRejected = (ctx, _) => {
        if (ctx.Lease.TryGetMetadata(MetadataName.RetryAfter, out var ra))
            ctx.HttpContext.Response.Headers["Retry-After"] = ((int)Math.Ceiling(ra.TotalSeconds)).ToString();
        return ValueTask.CompletedTask;
    };
    // هرگز مستقیم از AddTokenBucketLimiter برای مسیر کاربرمحور استفاده نکن؛ فقط AddPolicy روی هر کلید جدا می‌سازد!
    options.AddPolicy("api", ctx =>
    {
        var key = ctx.User.FindFirstValue("sub") ?? ctx.Connection.RemoteIpAddress?.ToString() ?? "anon";
        return RateLimitPartition.GetTokenBucketLimiter(key, _ => new TokenBucketRateLimiterOptions
        {
            TokenLimit = 60, TokensPerPeriod = 20, ReplenishmentPeriod = TimeSpan.FromSeconds(10)
        });
    });
});
app.MapGet("/health/live", () => TypedResults.Ok()).DisableRateLimiting();
```

```output
// خروجی ساختار: کد ۴۲۹ به‌جای ۵۰۳ و آزاد گذاشتن مسیر سلامت Kubernetes
```""",
            """
// انتخاب هوشمند Partition Key (User/TenantId برای مسیر احرازشده، IP واقعی تنها برای مسیر عمومی):
Console.WriteLine("Authenticated ticket POST partition => " + PartitionKeyFor(userId: "user-88", ip: "198.51.100.2"));
Console.WriteLine("Anonymous login POST partition     => " + PartitionKeyFor(userId: null, ip: "198.51.100.2"));

static string PartitionKeyFor(string? userId, string ip) =>
    !string.IsNullOrWhiteSpace(userId) ? $"user:{userId}" : $"anon-ip:{ip}";
""",
            """
Authenticated ticket POST partition => user:user-88
Anonymous login POST partition     => anon-ip:198.51.100.2
""",
            "تنظیم Rate Limit فقط بر اساس `RemoteIpAddress` در کل API (قفل کردن کاربران پشت یک NAT)، یا رها کردن کلید `429` بدون هدر `Retry-After`، یا نادیده گرفتن `UseRateLimiter` پس از `UseAuthentication` هنگام استفاده از `UserId`.",
            "بگو چرا اگر بخواهیم پارتیشن‌بندی RateLimiter بر اساس `HttpContext.User` باشد، باید در پایپ‌لاین جایگاه `app.UseRateLimiter()` را کجا بگذاریم و در Fixed Window چه ایرادی سرِ ساعت وجود دارد.",
            "قرارگیری `UseRateLimiter()` پس از `UseAuthentication()` تا `User` پر شده باشد؛ و خطر دوبرابر شدن نرخ در ثانیه ۵۹ و ۰۱ در Fixed Window.",
            ["raj18-ratelimit-choice"],
            resume_index=0,
            after_text="""سخت‌سازی تنها به ترافیک ختم نمی‌شود؛ نشت یک کلید در `appsettings.json` یا استارت خوردن اپ بدون کلیدهای اجباری هم فاجعهٔ Production است.""",
        ),
        session(
            "سربرگ‌های امنیتی پاسخ، مدیریت اسرار و `ValidateDataAnnotations().ValidateOnStart()`",
            "بستن MIME Sniffing و افشای سرور، جداسازی Secrets از سورس Git و شکست سریع اپ در نبود تنظیمات بحرانی",
            """### چهار Security Header سریع و مهم برای هر REST API

- **`Strict-Transport-Security` (HSTS):** به مرورگر می‌فهماند حداقل یک سال فقط از HTTPS استفاده کند (`app.UseHsts()` در Production).
- **`X-Content-Type-Options: nosniff`:** جلوی مرورگر را می‌گیرد تا یک فایل `.txt` یا پاسخ JSON را اشتباهی به عنوان کد HTML/JS اجرا نکند!
- **`Cache-Control: no-store`:** برای پاسخ‌های حاوی اطلاعات شخصی، مالی یا توکن (در فصل ۱۹ عمیق می‌بینیم).
- **حذف سربرگ `Server: Kestrel`:** با `builder.WebHost.ConfigureKestrel(o => o.AddServerHeader = false);` نوع وب‌سرور را به رایگان تبلیغ نکن!

### ترتیب اولویت پیکربندی در .NET (Configuration Precedence) و مدیریت اسرار

در `.NET` تنظیمات بعدی مقدار قبلی را بازنویسی می‌کنند (از ضعیف‌ترین به قوی‌ترین): `appsettings.json` -> `appsettings.{Environment}.json` -> **`dotnet user-secrets`** (فقط Development) -> **Environment Variables** (با دو خط زیرین مثل `Jwt__SigningKey`) -> آرگومان‌های خط فرمان.

- **قانون مطلق:** هرگز Connection String، رمز عبور یا کلید `API Key` را درون `appsettings.json` در Git یا داخل Query String نشانی (`?apiKey=...` که در لاگ Proxy و مرورگر می‌ماند!) نگذار! در محیط توسعه از `dotnet user-secrets`، در سرور از **Env Vars / Key Vault**، برای تایید **API Keyهای کلاینت‌ها** از نگهداری **هش SHA-256/HMAC** در DB (همراه نمایش فقط پیشوند مثل `tk_live_9f...`)، و برای ارتباط بسیار حساس B2B از گواهی دوطرفه **mTLS** استفاده کن.
- **اعتبارسنجی هنگام Start (`ValidateOnStart` + `IValidateOptions<T>`):** متد `ValidateOnStart()` هنگام بوت هاست واقعی (`app.Run()` / `StartAsync()`) اجرا می‌شود (در دموی کنسولیِ بدون هاستِ پایین با خواندن `.Value` آن را تحریک کرده‌ایم). در کنار `ValidateDataAnnotations().ValidateOnStart()` می‌توانی قوانین بین‌فیلدی را با **`IValidateOptions<T>`** کنترل کنی!""",
            """
using System.ComponentModel.DataAnnotations;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

var services = new ServiceCollection();
services.AddOptions<JwtOptions>()
    .Configure(o => o.SigningKey = "short") // خطای تنظیم ناقص!
    .ValidateDataAnnotations()
    .ValidateOnStart();

using var sp = services.BuildServiceProvider();
try
{
    _ = sp.GetRequiredService<IOptions<JwtOptions>>().Value;
}
catch (OptionsValidationException ex)
{
    Console.WriteLine("Fail-fast caught invalid config: " + ex.Failures.First());
}

sealed class JwtOptions
{
    [Required, MinLength(32, ErrorMessage = "کلید امضای JWT باید حداقل ۳۲ کاراکتر باشد")]
    public string SigningKey { get; set; } = "";
}
""",
            """
Fail-fast caught invalid config: DataAnnotation validation failed for 'JwtOptions' members: 'SigningKey' with the error: 'کلید امضای JWT باید حداقل ۳۲ کاراکتر باشد'.
""",
            "کامیت کردن رمز دیتابیس در `appsettings.Production.json`، و کشف کردن خالی بودن کلید امضای JWT سه ساعت بعد از دیپلوی هنگام ورود اولین کاربر.",
            "بگو چطور `ValidateDataAnnotations().ValidateOnStart()` زمان استقرار با Docker یا Kubernetes از بالا آمدن کانتینر خراب جلوگیری می‌کند.",
            "شکست فوری اپ در Startup پیش از ترافیک واقعی، پس Readiness Probe کانتینر خراب را قبول نمی‌کند و ترافیک روی نسخهٔ قبلیِ سالم می‌ماند.",
            ["raj18-secrets-blank", "raj18-limiter-match"],
            resume_index=1,
            after_text="""فاز ۳ (امنیت API) هم با قدرت تمام شد! در **فاز ۴ (پایانی)** وارد پرفورمنس واقعی می‌شویم: کشینگ مدرن `.NET 9/10 HybridCache` و `OutputCache`، تاب‌آوری Polly، تست یکپارچگی، OpenTelemetry و gRPC vs REST!""",
        ),
    ],
    activities=[
        choice_act(
            "raj18-ratelimit-choice",
            "انتخاب الگوریتم و کلید تفکیک درست در محدودسازی نرخ",
            "اپلیکیشن تیکتینگ برای صدها کارمند یک شرکت بزرگ کار می‌کند که همگی پشت یک IP عمومیِ ثابت (NAT) به اینترنت وصل‌اند. محدودیت ۶۰ درخواست در دقیقه با الگوریتم Fixed Window بر پایهٔ `IP` گذاشته‌اند و کاربران مدام خطای `429` می‌گیرند! بهترین اصلاح چیست؟",
            [
                "پارتیشن با `UserId`/`TenantId`، الگوریتم `TokenBucket` و هدر `Retry-After`",
                "حذف کامل `AddRateLimiter` از سرور تا هیچ کاربری خطای ۴۲۹ نبیند",
                "محدود کردن سقف `FixedWindow` به ۵ درخواست در ثانیه با همان IP تا سریع‌تر آزاد شود",
                "جابه‌جایی `UseRateLimiter()` به قبل از `UseForwardedHeaders()` تا همه با IP لوپ‌بک یکی شوند",
            ],
            [0],
            [
                "",
                "حذف Rate Limit کل سیستم را به OWASP API4 (مصرف بی‌رویه منابع و DoS) آسیب‌پذیر می‌کند.",
                "مشکل اصلیِ به هم زدن بقیهٔ کاربران همکارِ پشت یک NAT با این کار حل نمی‌شود و مرز Fixed Window هم پرش دارد.",
                "گذاشتن RateLimiter قبل از `ForwardedHeaders` اصلاً باعث می‌شود همه کاربران IP پروکسی (`127.0.0.1`) دیده شوند و کل سیستم یک‌جا قفل کند!",
            ],
            "وقتی چندین کاربر بی‌گناه یک IP عمومی مشترک دارند، نباید همگی به پای یک کلید بیفتند.",
            "تفکیک پارتیشن بر پایهٔ هویت تاییدشده (`UserId` یا `TenantId`) به همراه الگوریتم نرم‌تر `TokenBucket` و ارسال `Retry-After` با `429` دقت و تاب‌آوری را تامین می‌کند.",
        ),
        match_act(
            "raj18-limiter-match",
            "تطبیق ابزارهای سخت‌سازی و محافظت منابع با نقش آن‌ها",
            "هر مکانیزم سخت‌سازی زیر را به کاربرد دقیق آن متصل کن.",
            [
                "جلوگیری از بوت شدن اپ هنگام خالی ماندن کلید امضای توکن در سرور",
                "محدود کردن هم‌زمانیِ حداکثر ۵ گزارش سنگین PDF در یک لحظه",
                "برگرداندن ۴۱۳ پیش از ورود یک فایل یا JSON غول‌پیکر به اکشن",
                "جلوگیری از تشخیص اشتباهی فایل آپلودی یا متنی به عنوان اسکریپت HTML",
            ],
            [
                "ConcurrencyLimiter",
                "RequestSizeLimit / MaxRequestBodySize",
                "X-Content-Type-Options: nosniff",
                "ValidateDataAnnotations().ValidateOnStart()",
            ],
            [3, 0, 1, 2],
            "سقف هم‌زمانی لحظه‌ای Concurrency است، ۴۱۳ از Kestrel Size Limit می‌آید، nosniff هدر مرورگر است و ValidateOnStart از تنظیمات هنگام استارت مراقبت می‌کند.",
            "ترکیب این چهار کنترل لایه‌به‌لایه امنیت و پایداری سرور را در مقابل حملات منابع و خطاهای پیکربندی تضمین می‌کند.",
        ),
        fill_blank_act(
            "raj18-secrets-blank",
            "بررسی اعتبار تنظیمات حساس بلافاصله هنگام استارت سرور",
            "برای اینکه اگر مقدار `SigningKey` در متغیرهای محیطی سرور فراموش شده یا کوتاه بود، برنامه در همان لحظهٔ راه‌اندازی خطا بدهد (نه هنگام لاگین اولین کاربر)، زنجیره را کامل کن.",
            """
builder.Services.AddOptions<JwtOptions>()
    .BindConfiguration("Jwt")
    .ValidateDataAnnotations()
    .___();
""",
            "ValidateOnStart",
            ["ValidateOnStart"],
            "متد اجرای اجباری اعتبارسنجی گزینه‌ها هنگام استارت برنامه را بنویس",
            "این متد باعث می‌شود `IStartupValidator` بلافاصله پیش از پذیرش اولین درخواست اجرا شود.",
            "`.ValidateOnStart()` از خطای خاموش استقرار جلوگیری کرده و پیش از ورود ترافیک کاربر به پادِ تازه، خطای تنظیمات را فاش می‌کند.",
        ),
    ],
    job_ready=job_ready_meta(
        problem_solved="محافظت از CPU، دیتابیس و حافظهٔ سرور در برابر حملات حجمی و تکرار بی‌رویه (**OWASP API4**)، تنظیم عادلانهٔ پارتیشن Rate Limit برای کاربران واقعی پشت NAT، و Fail-Fast کردن تنظیمات مفقود در زمان دیپلوی.",
        when_not_to_use="برای فراخوانی‌های داخلی سلامت (`/health/live`) نباید Rate Limit بگذاری تا Orchestratorهایی مثل Kubernetes اشتباهاً `429` نگیرند و پاد را ری‌استارت نکنند.",
        prerequisites_note="بخش پایانیِ امنیت و تکمیل‌کنندهٔ جایگاه `UseRateLimiter` بعد از `UseForwardedHeaders` و `UseAuthentication` در `RAJ06` و `RAJ14`.",
        review_deep_summary="محدودسازی نرخ (`AddRateLimiter`) چهار الگوریتم اصلی دارد (Fixed با باگ Burst مرزی، Sliding، **Token Bucket** ایده‌آل برای Burst مجاز API، و Concurrency برای عملیات هم‌زمان سنگین) و هنگام رد باید `429` + `Retry-After` بدهد. در مسیرهای احرازشده کلید پارتیشن باید `UserId`/`TenantId` باشد (نه صرفاً IP به‌خاطر NAT)، و همیشه بعد از `UseForwardedHeaders` بیاید. سقف بدنه `MaxRequestBodySize` کد `413` می‌دهد. اسرار با UserSecrets/Env/KeyVault و `ValidateDataAnnotations().ValidateOnStart()` مدیریت می‌شوند.",
        red_flags=[
            "پارتیشن کردن Rate Limiter در کل اپ تنها روی `RemoteIpAddress` یا گذاشتنش قبل از `UseForwardedHeaders`",
            "نگه داشتن رمز دیتابیس و کلید JWT در فایل‌های `appsettings.json` درون Git",
            "گذاشتن Rate Limit روی Endpoint بررسی سلامت `/health/live` یا فراموش کردن `ValidateOnStart()`",
        ],
        project_checklist=[
            "در **Ticketing API** یک `TokenBucket` یا `SlidingWindow` Rate Limiter (تفکیک‌شده روی `UserId` برای مسیرهای لاگین‌شده و `Ip` برای مسیر ورود) همراه با پاسخ `429 ProblemDetails` + `Retry-After` فعال کن.",
            "گزینهٔ تنظیمات مهم (`JwtSettings`، `DbSettings`) را با `[Required]` و `.ValidateDataAnnotations().ValidateOnStart()` قفل کن و Kestrel `AddServerHeader = false` + `nosniff` را بگذار.",
        ],
        interview=interview_challenge(
            "عیب‌یابی قفل شدن کاربران NAT در Rate Limiter و ریسک Burst در Fixed Window",
            "روی سرویس تیکتینگ سازمانی Rate Limiter با `FixedWindow` (۱۰۰ درخواست در دقیقه) بر اساس `HttpContext.Connection.RemoteIpAddress` گذاشته‌اند و کانتینر پشت Nginx اجرا می‌شود. اکنون سه مشکل پیش آمده: ۱) همهٔ هزاران کاربر پشت اینترنت موبایل یا شرکت یک‌جا `429` می‌گیرند! ۲) گاهی در ۵ ثانیهٔ مرز دقیقه ۲۰۰ درخواست عبور می‌کند! ۳) در نبود کلید JWT سرور بالا می‌آید ولی ساعت ۱۲ شب روی درخواست اول کرش می‌کند! علت و راه اصلاح هر سه چیست؟",
            """
// Buggy configuration: Single global bucket (AddFixedWindowLimiter instead of AddPolicy) + no UseForwardedHeaders + no ValidateOnStart
builder.Services.AddRateLimiter(o => o.AddFixedWindowLimiter("api", opt => { opt.PermitLimit = 100; opt.Window = TimeSpan.FromMinutes(1); }));
""",
            [
                "اگر محدودیت یک API پولی را برای هر کاربر روی ۱۰۰ درخواست در دقیقه بگذاریم اما `app.UseRateLimiter()` را در `Program.cs` *قبل* از `app.UseAuthentication()` نوشته باشیم چه اتفاقی می‌افتد؟",
            ],
            "۱) این کد با فراخوانی مستقیم `AddFixedWindowLimiter` به‌جای `AddPolicy(..., RateLimitPartition.Get...)` **فقط یک سطل مشترک سراسری** برای تمام کاربران کل سایت می‌سازد (علاوه بر آن در نبود `UseForwardedHeaders` پشت Nginx همه با یک IP داخلی دیده می‌شوند و پشت NAT هم فقط IP گذاشتن یک شرکت را قفل می‌کند)! پس همیشه با `AddPolicy` کلید پارتیشن را برای مسیر احرازشده `UserId`/`TenantId` بگذار و کنار `429` هدر **`Retry-After`** بفرست. ۲) پرش ۲۰۰ درخواستی، عیب معروف **Fixed Window** است (۱۰۰ تا در ثانیهٔ ۵۹ و ۱۰۰ تا در ثانیهٔ ۰۱ دقیقهٔ بعد)؛ باید از **Sliding Window** یا **Token Bucket** استفاده کرد. ۳) برای جلوگیری از کرش در ساعت ۱۲ شب باید روی Options صفت `[Required]` + `.ValidateDataAnnotations().ValidateOnStart()` بگذاریم تا سرور در استارت خطا دهد. و اگر `UseRateLimiter()` قبل از `UseAuthentication()` قرار بگیرد، `HttpContext.User` هنوز خالی (`Anonymous`) است و تمام پارتیشن‌ها روی کاربر ناشناس یکی می‌شوند!",
            [
                rubric_item("تشخیص باگ IP بدون UseForwardedHeaders و مشکل هم‌پوشانی کاربران پشت NAT (تغییر پارتیشن به UserId/TenantId)", 35, "توجیه اینکه خواندن مستقیم RemoteIpAddress پشت Nginx همیشه IP واقعی کاربر است"),
                rubric_item("تحلیل دقیق Burst دو برابری مرز Fixed Window و پیشنهاد Sliding/TokenBucket + هدر `Retry-After`", 35, "پیشنهاد کاهش زمان Fixed Window به ۱ ثانیه با همان باگ"),
                rubric_item("آگاهی از ترتیب `UseAuthentication -> UseRateLimiter` و کاربرد `ValidateOnStart()`", 30, ""),
            ],
        ),
    ),
)

MODULES_P3 = [RAJ14, RAJ15, RAJ16, RAJ17, RAJ18]
