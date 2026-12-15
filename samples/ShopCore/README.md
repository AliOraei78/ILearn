# ShopCore — مخزن آماده و راهنمای ساخت از صفر آزمایش‌های PRIMM

این مخزن به‌صورت **بدون اصطکاک (Zero-Friction)** آماده شده است تا هر آزمایشگاه را مستقیم روی `.NET 10` اجرا کنی. همچنین اگر تازه‌کار هستی، در پایین همین فایل راهنمای گام‌به‌گام ساخت کل مخزن و اولین تست xUnit از صفر مطلق آمده است.

## مسیر سریع (اجرای فوری از همین مخزن)

- **آزمایشگاه‌های سینتکسی، دامنه، حافظه، هم‌زمانی و WebAPI (`TestServer` / `.ToQueryString()`):** بدون نیاز به Docker، PostgreSQL یا Redis با یک دستور اجرا می‌شوند:
  ```bash
  cd samples/ShopCore
  dotnet build ShopCore.slnx
  dotnet test tests/ShopCore.Tests --filter <InitialTestsName>
  ```
- **اجرای همهٔ تست‌های اولیهٔ بدون نیاز به Docker:**
  ```bash
  dotnet test tests/ShopCore.Tests --filter "Category!=PostgresLive"
  ```
- **تست‌های اختیاری پایگاه‌دادهٔ زنده (`PostgresLive`):** فقط در صورت نیاز به تست یکپارچگی زنده با PostgreSQL 18، دستور `docker compose up -d` را اجرا کن.

## مسیر ساخت از صفر مطلق (برای کاربر تازه‌کار)

### ۰. نصب ابزارها (یک‌بار)
1. **.NET 10 SDK** (نه Runtime) را از `https://dotnet.microsoft.com` نصب کن.
2. **Git** را از `https://git-scm.com` نصب کن.
3. **VS Code** را همراه با افزونهٔ رسمی **C# Dev Kit** نصب کن.

### ۱. تأیید ابزارها و تنظیم Git
```bash
dotnet --list-sdks
git --version
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

### ۲. ساخت پوشه، مخزن Git، `.gitignore` و Solution (`.slnx`)
```bash
mkdir ShopCore
cd ShopCore
git init -b main
dotnet new gitignore
dotnet new sln -n ShopCore --format slnx
```

### ۳. ساخت فایل مشترک `Directory.Build.props`
در ریشهٔ پوشهٔ `ShopCore`:
```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
```

### ۴. ساخت پروژه‌های Web API و تست xUnit و اتصال آن‌ها
```bash
dotnet new webapi -n ShopCore.Api -o src/ShopCore.Api --framework net10.0 --no-restore
dotnet new xunit -n ShopCore.Tests -o tests/ShopCore.Tests --framework net10.0 --no-restore
dotnet sln ShopCore.slnx add src/ShopCore.Api/ShopCore.Api.csproj tests/ShopCore.Tests/ShopCore.Tests.csproj
dotnet add tests/ShopCore.Tests/ShopCore.Tests.csproj reference src/ShopCore.Api/ShopCore.Api.csproj
```

### ۵. نوشتن اولین کلاس و اولین تست xUnit
- فایل `src/ShopCore.Api/Features/Orders/OrderCalculator.cs`:
  ```csharp
  namespace ShopCore.Api.Features.Orders;

  public static class OrderCalculator
  {
      public static decimal ApplyDiscount(decimal amount, int percent)
      {
          if (amount < 0)
              throw new ArgumentOutOfRangeException(nameof(amount));
          if (percent is < 0 or > 100)
              throw new ArgumentOutOfRangeException(nameof(percent));

          return amount - (amount * percent / 100m);
      }
  }
  ```
- فایل `tests/ShopCore.Tests/OrderCalculatorTests.cs`:
  ```csharp
  using ShopCore.Api.Features.Orders;

  namespace ShopCore.Tests;

  public sealed class OrderCalculatorTests
  {
      [Fact]
      public void ApplyDiscount_ReducesAmountByPercent()
      {
          decimal amount = 200m;
          int percent = 15;

          decimal finalAmount = OrderCalculator.ApplyDiscount(amount, percent);

          Assert.Equal(170m, finalAmount);
      }
  }
  ```

### ۶. بیلد و اجرای اولین تست
```bash
dotnet build ShopCore.slnx
dotnet test ShopCore.slnx
dotnet test tests/ShopCore.Tests --filter OrderCalculatorTests
```
> نکته: با دستور `dotnet test ShopCore.slnx` به‌دلیل وجود فایل پیش‌فرض `UnitTest1.cs` قالب xUnit معمولاً `Passed: 2` چاپ می‌شود؛ با فیلتر `--filter OrderCalculatorTests` دقیقاً همان تست جدید (`Passed: 1`) اجرا می‌شود.

### ۷. اولین Commit امن
```bash
git status
git add .
git commit -m "chore: initial ShopCore solution and first xUnit test"
```

### ۸. پکیج‌های NuGet (اختیاری و هماهنگ با `.csproj`های همین مخزن)
پکیج‌های اصلی (`ShopCore.Api.csproj`):
- پایه (بدون Docker): `Microsoft.EntityFrameworkCore.Sqlite` (`10.*`), `Bogus` (`35.*`), `Microsoft.AspNetCore.OpenApi` (`10.*`), `Scalar.AspNetCore`, `Microsoft.Extensions.Caching.Hybrid` (`10.*`), `Microsoft.Extensions.Http.Resilience` (`10.*`), `Microsoft.Extensions.TimeProvider.Testing` (`10.*`), `Microsoft.AspNetCore.TestHost` (`10.*`), `Asp.Versioning.Http`, `OpenTelemetry.Extensions.Hosting`, `MediatR` (`12.*`), `BenchmarkDotNet`
- زنده (با Docker): `Npgsql.EntityFrameworkCore.PostgreSQL` (`10.*`), `StackExchange.Redis`

پکیج‌های تست (`ShopCore.Tests.csproj`):
- پیش‌فرض قالب xUnit: `xunit`, `Microsoft.NET.Test.Sdk`, `xunit.runner.visualstudio`
- اضافی: `Microsoft.AspNetCore.Mvc.Testing` (`10.*`), `Microsoft.AspNetCore.TestHost` (`10.*`), `Microsoft.EntityFrameworkCore.Sqlite` (`10.*`), `Microsoft.Extensions.TimeProvider.Testing` (`10.*`), `Moq` (`4.*`), `NSubstitute` (`6.*`)

### عیب‌یابی سریع خطاهای رایج
| خطای مشاهده‌شده | راه‌حل سریع |
|---|---|
| `dotnet is not recognized` | نسخهٔ SDK را نصب کن و همهٔ ترمینال‌ها و VS Code را ببند و دوباره باز کن. |
| `NETSDK1045` (پشتیبانی نشدن `net10.0`) | با `dotnet --list-sdks` مطمئن شو `.NET 10 SDK` (یا جدیدتر) نصب است. |
| `Project file does not exist` | با `pwd` و `ls` (در CMD: `dir`) بررسی کن دقیقاً داخل پوشهٔ `ShopCore` (کنار `ShopCore.slnx`) هستی. |
| `CS0246: ShopCore.Api could not be found` | دستور `dotnet add ... reference ...` گام ۴ را دوباره اجرا کن و `dotnet build ShopCore.slnx` بزن. |
| `Author identity unknown` هنگام `git commit` | دو دستور `git config --global user.name` و `user.email` گام ۱ را با اطلاعات خودت اجرا کن. |
