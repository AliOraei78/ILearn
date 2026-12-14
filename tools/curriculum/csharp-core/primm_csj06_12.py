"""Upgraded single-concept PRIMM labs for CSJ06..CSJ12 (Phase 1..2)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_CSJ06_12: dict[str, list[dict]] = {
    "CSJ06": [
        make_lab(
            "CSJ06-LAB-01",
            "چندریختی کلاس پایه و فرزند در موتور تخفیف `BaseDiscountRule`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/MethodHiding/BaseDiscountRule.cs",
            [1, 2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در کد زیر `VipDiscountRule` متد `Calculate` را با `new` تعریف کرده است؛ اگر نمونهٔ `new VipDiscountRule()` را داخل متغیری از نوع `BaseDiscountRule` بگذاری، فراخوانی `Calculate(1000m)` چه عددی (`0m` یا `200m`) برمی‌گرداند؟",
            """namespace ShopCore.Api.Features.Orders.MethodHiding;

public class BaseDiscountRule
{
    public virtual decimal Calculate(decimal amount) => 0m;
}

public class VipDiscountRule : BaseDiscountRule
{
    public new decimal Calculate(decimal amount) => amount * 0.20m;
}""",
            "به دلیل `new` (Static Binding)، با وجود اینکه شیء واقعی از نوع `VipDiscountRule` است، روی مرجع `BaseDiscountRule` نسخهٔ پایه اجرا شده و تخفیف `0m` برمی‌گردد.",
            "",
            """namespace ShopCore.Api.Features.Orders.MethodHiding;

public abstract class BaseDiscountRule
{
    public virtual decimal Calculate(decimal amount) => 0m;
}

public sealed class VipDiscountRule : BaseDiscountRule
{
    public override decimal Calculate(decimal amount) => amount * 0.20m;
}""",
            """using ShopCore.Api.Features.Orders.MethodHiding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MethodHiding;

public sealed class CSJ06Lab01Tests
{
    [Fact]
    public void OverridePreservesPolymorphismThroughBaseReference()
    {
        BaseDiscountRule rule = new VipDiscountRule();
        Assert.Equal(200m, rule.Calculate(1000m));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.MethodHiding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MethodHiding;

public sealed class CSJ06Lab01InitialTests
{
    [Fact]
    public void NewKeywordHidesMethodAndDispatchesToBaseOnBaseReference()
    {
        BaseDiscountRule rule = new VipDiscountRule();
        Assert.Equal(0m, rule.Calculate(1000m));
        Assert.Equal(200m, ((VipDiscountRule)rule).Calculate(1000m));
    }
}""",
            investigate_steps=[
                "در کد اولیه روی متد `BaseDiscountRule.Calculate` کلیدواژهٔ `virtual` را بردار و `new` را نگه دار؛ ببین چرا کامپایلر بدون نیاز به `override` باز همان رفتار قبلی را نشان می‌دهد.",
                "حالا کلاس `VipDiscountRule` را با `sealed` تعریف کن و یک `DiscountRuleChild : VipDiscountRule` بنویس تا خطای کامپایل جلوگیری از ارث‌بری (`CS0509`) را ببینی.",
            ],
            modify_task=(
                "در همان `BaseDiscountRule.cs`، `VipDiscountRule` را با `sealed` و متد `Calculate` را با `override` اصلاح کن تا فراخوانی از طریق `BaseDiscountRule` مقدار `200m` را برگرداند و `CSJ06Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ShippingRule/BaseShippingFee.cs` و تست `tests/ShopCore.Tests/Features/Orders/ShippingRule/BaseShippingFeeTests.cs` | "
                "در `ShopCore` سلسله‌مراتب `BaseShippingFee` و `ExpressShippingFee` را با `override` بساز و با `dotnet test tests/ShopCore.Tests --filter BaseShippingFeeTests` نشان بده `List<BaseShippingFee>` نرخ پیک فوری را برمی‌گرداند."
            ),
        ),
        make_lab(
            "CSJ06-LAB-02",
            "ترتیب مقداردهی سازندهٔ پایه و فرزند در `OrderRuleEngine`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/VirtualInCtor/OrderRuleEngine.cs",
            [1, 2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderRuleEngineBase` سازنده متد مجازی `BuildTag()` را صدا می‌زند که در `OrderRuleEngine` به فیلد `_tag` وابسته است؛ هنگام `new OrderRuleEngine(\"vip\")` مقدار `InitialResult` برمی‌گردد یا `NullReferenceException` رخ می‌دهد؟",
            """namespace ShopCore.Api.Features.Orders.VirtualInCtor;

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
}""",
            "پیش از اجرای بدنهٔ سازندهٔ `OrderRuleEngine(string tag)`، سازندهٔ پایه `BuildTag()` را اجرا می‌کند درحالی‌که `_tag` هنوز `null` است و `NullReferenceException` رخ می‌دهد.",
            "",
            """namespace ShopCore.Api.Features.Orders.VirtualInCtor;

public interface ITagFormatter { string Format(); }

public sealed class UpperTagFormatter(string tag) : ITagFormatter
{
    public string Format() => tag.ToUpperInvariant();
}

public sealed class OrderRuleEngine(ITagFormatter formatter)
{
    public string InitialResult { get; } = formatter.Format();
}""",
            """using ShopCore.Api.Features.Orders.VirtualInCtor;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VirtualInCtor;

public sealed class CSJ06Lab02Tests
{
    [Fact]
    public void CompositionInitializesFormatterSafelyBeforeReadingHeader()
    {
        var engine = new OrderRuleEngine(new UpperTagFormatter("vip"));
        Assert.Equal("VIP", engine.InitialResult);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.VirtualInCtor;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VirtualInCtor;

public sealed class CSJ06Lab02InitialTests
{
    [Fact]
    public void VirtualCallInsideBaseConstructorReadsUninitializedChildField()
    {
        Assert.Throws<NullReferenceException>(() => new OrderRuleEngine("vip"));
    }
}""",
            investigate_steps=[
                "در کد اولیه فیلد `private readonly string _tag;` را موقتاً با `= \"DEF\";` مقداردهی inline بده و تست را اجرا کن؛ چرا با وجود این تغییر، استثنا رفع می‌شود و مقدار `\"DEF\"` به‌جای `\"VIP\"` می‌نشیند؟",
                "در کلاس `OrderRuleEngine` نوع فیلد `_tag` را موقتاً به `int _percent;` تغییر بده و `BuildTag()` را به برگرداندن `_percent.ToString()` تغییر بده تا خروجی خاموش `\"0\"` را ببینی.",
            ],
            modify_task=(
                "در همان فایل `OrderRuleEngine.cs` وراثت شکنندهٔ سازنده را حذف و `OrderRuleEngine(ITagFormatter formatter)` را با الگوی Composition و `UpperTagFormatter` پیاده‌سازی کن تا `CSJ06Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/FooterFormat/InvoiceFooterEngine.cs` و تست `tests/ShopCore.Tests/Features/Orders/FooterFormat/InvoiceFooterEngineTests.cs` | "
                "در `ShopCore` موتور `InvoiceFooterEngine(IFooterFormatter formatter)` را با Composition بساز و با `dotnet test tests/ShopCore.Tests --filter InvoiceFooterEngineTests` صحت خروجی را بدون `virtual` در سازنده تأیید کن."
            ),
            failure_mode="در نوع‌های عددی مقداردهی‌نشده داخل متد مجازی، سازندهٔ پایه بی‌سرصدا مقدار `0` می‌خواند.",
            tradeoff="الگوی Composition در کنار `sealed` تمام وابستگی‌ها را پیش از اجرای منطق اصلی آماده و ایزوله برای تست می‌کند.",
        ),
    ],
    "CSJ07": [
        make_lab(
            "CSJ07-LAB-02",
            "مسیریابی چندکانالهٔ پرداخت در کانتینر DI با `PaymentDiRouter`",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/KeyedDi/PaymentDiRouter.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.Extensions.DependencyInjection` و `xunit`",
            "در `PaymentDiRouter.BuildSampleProvider()` وقتی همهٔ پیاده‌سازی‌های `IPaymentChannel` با `AddScoped` بدون کلید ثبت می‌شوند، فراخوانی `PaymentDiRouter.DispatchViaServiceLocator(sp, \"card\", 500m)` با `GetRequiredService<CardChannel>()` چه نتیجه‌ای دارد؟",
            """using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.KeyedDi;

public interface IPaymentChannel { string Pay(decimal amount); }
public sealed class CardChannel : IPaymentChannel { public string Pay(decimal amount) => $"CARD:{amount}"; }
public sealed class WalletChannel : IPaymentChannel { public string Pay(decimal amount) => $"WALLET:{amount}"; }

public static class PaymentDiRouter
{
    public static ServiceProvider BuildSampleProvider()
    {
        var services = new ServiceCollection();
        services.AddScoped<IPaymentChannel, CardChannel>();
        services.AddScoped<IPaymentChannel, WalletChannel>();
        return services.BuildServiceProvider(validateScopes: true);
    }

    public static string DispatchViaServiceLocator(IServiceProvider sp, string kind, decimal amount)
    {
        var impl = kind == "card" ? sp.GetRequiredService<CardChannel>() : throw new InvalidOperationException("Unregistered concrete type");
        return impl.Pay(amount);
    }
}""",
            "`GetRequiredService<CardChannel>()` به دلیل ثبت‌نشدن نوعِ مشخص (یا مجبور شدن به `IServiceProvider` در سازنده) خطای `InvalidOperationException` می‌اندازد و از انتخاب با کلید `OCP` محروم است.",
            "",
            """using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.KeyedDi;

public interface IPaymentChannel { string Pay(decimal amount); }
public sealed class CardChannel : IPaymentChannel { public string Pay(decimal amount) => $"CARD:{amount}"; }
public sealed class WalletChannel : IPaymentChannel { public string Pay(decimal amount) => $"WALLET:{amount}"; }

public static class PaymentDiRouter
{
    public static ServiceProvider BuildSampleProvider()
    {
        var services = new ServiceCollection();
        services.AddKeyedScoped<IPaymentChannel, CardChannel>("card");
        services.AddKeyedScoped<IPaymentChannel, WalletChannel>("wallet");
        return services.BuildServiceProvider(validateScopes: true);
    }

    public static string DispatchByKey(IServiceProvider scopeProvider, string key, decimal amount)
        => scopeProvider.GetRequiredKeyedService<IPaymentChannel>(key).Pay(amount);
}""",
            """using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.KeyedDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.KeyedDi;

public sealed class CSJ07Lab02Tests
{
    [Fact]
    public void KeyedServicesResolveCorrectChannelWithoutConcreteCoupling()
    {
        using var sp = PaymentDiRouter.BuildSampleProvider();
        using var scope = sp.CreateScope();

        Assert.Equal("CARD:500", PaymentDiRouter.DispatchByKey(scope.ServiceProvider, "card", 500m));
        Assert.Equal("WALLET:500", PaymentDiRouter.DispatchByKey(scope.ServiceProvider, "wallet", 500m));
    }
}""",
            initial_tests="""using System;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.KeyedDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.KeyedDi;

public sealed class CSJ07Lab02InitialTests
{
    [Fact]
    public void UnkeyedRegistrationFailsConcreteServiceLocatorResolution()
    {
        using var sp = PaymentDiRouter.BuildSampleProvider();
        using var scope = sp.CreateScope();
        Assert.Throws<InvalidOperationException>(() =>
            PaymentDiRouter.DispatchViaServiceLocator(scope.ServiceProvider, "card", 500m));
    }
}""",
            investigate_steps=[
                "در `BuildSampleProvider()` نوع درخواست `DispatchViaServiceLocator` را به `sp.GetRequiredService<IPaymentChannel>().Pay(amount)` تغییر بده و تست را اجرا کن؛ کدام کلاس (`CardChannel` یا `WalletChannel`) به‌تنهایی انتخاب و دیگری نادیده گرفته می‌شود؟",
                "در یک کلاس مصرف‌کنندهٔ تستی صفت `[FromKeyedServices(\"card\")] IPaymentChannel ch` را در سازنده بگذار و با `AddKeyedScoped` ببین بدون تزریق `IServiceProvider` چطور حل می‌شود.",
            ],
            modify_task=(
                "در همان `PaymentDiRouter` متد ثبت را به `AddKeyedScoped<IPaymentChannel, ...>(key)` تغییر بده و `DispatchByKey` را با `GetRequiredKeyedService` پیاده کن تا `CSJ07Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/DiscountRouter/KeyedDiscountRouter.cs` و تست `tests/ShopCore.Tests/Features/Orders/DiscountRouter/KeyedDiscountRouterTests.cs` | "
                "در `ShopCore` دو استراتژی `\"vip\"` و `\"holiday\"` را با `AddKeyedScoped<IDiscountStrategy, ...>` ثبت کن و با `dotnet test tests/ShopCore.Tests --filter KeyedDiscountRouterTests` حل مستقیم هر کلید را سبز کن."
            ),
        ),
        make_lab(
            "CSJ07-LAB-01",
            "طراحی قرارداد درگاه پرداخت در `CashOnDeliveryGateway`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/PaymentIsp/CashOnDeliveryGateway.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CashOnDeliveryGateway` که قراردادی یکپارچه `IPaymentGateway` را پیاده‌سازی کرده، فراخوانی `RefundOnline(\"TX-1\")` چه خطایی ایجاد می‌کند؟",
            """using System;

namespace ShopCore.Api.Features.Orders.PaymentIsp;

public interface IPaymentGateway
{
    string Authorize(decimal amount);
    string RefundOnline(string refId);
}

public sealed class CashOnDeliveryGateway : IPaymentGateway
{
    public string Authorize(decimal amount) => $"COD:{amount}";
    public string RefundOnline(string refId) => throw new NotSupportedException();
}""",
            "فراخوانی `RefundOnline` استثنای `NotSupportedException` پرتاب می‌کند که نشانهٔ روشن نقض هم‌زمان `ISP` (قرارداد چاق) و `LSP` است.",
            "",
            """namespace ShopCore.Api.Features.Orders.PaymentIsp;

public interface IPaymentAuthorizer { string Authorize(decimal amount); }
public interface IOnlineRefundProvider { string RefundOnline(string refId); }

public sealed class CardPaymentGateway : IPaymentAuthorizer, IOnlineRefundProvider
{
    public string Authorize(decimal amount) => $"CARD:{amount}";
    public string RefundOnline(string refId) => $"REFUND:{refId}";
}

public sealed class CashOnDeliveryGateway : IPaymentAuthorizer
{
    public string Authorize(decimal amount) => $"COD:{amount}";
}""",
            """using ShopCore.Api.Features.Orders.PaymentIsp;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PaymentIsp;

public sealed class CSJ07Lab01Tests
{
    [Fact]
    public void SegregatedInterfacesPreventNotSupportedRefundOnCodGateway()
    {
        IPaymentAuthorizer cod = new CashOnDeliveryGateway();
        CardPaymentGateway card = new();

        Assert.Equal("COD:500", cod.Authorize(500m));
        Assert.Equal("REFUND:TX-1", card.RefundOnline("TX-1"));
        Assert.IsNotAssignableFrom<IOnlineRefundProvider>(cod);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.PaymentIsp;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PaymentIsp;

public sealed class CSJ07Lab01InitialTests
{
    [Fact]
    public void FatInterfaceForcesCodGatewayToThrowNotSupported()
    {
        IPaymentGateway cod = new CashOnDeliveryGateway();
        Assert.Throws<NotSupportedException>(() => cod.RefundOnline("TX-1"));
    }
}""",
            investigate_steps=[
                "در کد اولیه فرض کن فقط یک تست برای `Authorize(500m)` روی کلاس سرویس `CheckoutService(IPaymentGateway gw)` می‌نویسی؛ اگر اینترفیس `IPaymentGateway` ده متد نامرتبط دیگر داشته باشد در پیاده‌سازی Fake/Mock چند متد اضافی تحمیل می‌شود؟ آزمایش کن.",
                "در `CashOnDeliveryGateway` پیاده‌سازی صریح `string IPaymentGateway.RefundOnline(string refId)` بنویس و `CSJ07Lab01InitialTests` را اجرا کن تا ببینی چرا باز هم روی متغیر `IPaymentGateway` استثنا می‌افتد.",
            ],
            modify_task=(
                "در همان فایل `CashOnDeliveryGateway.cs` اینترفیس بزرگ را به `IPaymentAuthorizer` و `IOnlineRefundProvider` بشکن تا `CashOnDeliveryGateway` فقط `IPaymentAuthorizer` را پیاده کند و `CSJ07Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/NotifyChannels/NotificationChannels.cs` و تست `tests/ShopCore.Tests/Features/Orders/NotifyChannels/NotificationChannelsTests.cs` | "
                "در `ShopCore` قرارداد ارسال را به `ISmsSender` و `IHtmlEmailSender` تفکیک کن و با `dotnet test tests/ShopCore.Tests --filter NotificationChannelsTests` نشان بده کلاس SMS پیاده‌ساز `IHtmlEmailSender` نیست."
            ),
        ),
        make_lab(
            "CSJ07-LAB-03",
            "طول عمر سرویس پس‌زمینه و اسکوپ درخواست در `AuditSingletonWorker`",
            "CrisisLab",
            "BugAndFix",
            22,
            3,
            "src/ShopCore.Api/Features/Orders/CaptiveDi/AuditSingletonWorker.cs",
            [0, 2],
            "فقط `.NET SDK`، `Microsoft.Extensions.DependencyInjection` و `xunit`",
            "در `AuditSingletonWorker` سرویس `RequestAuditScope` به‌صورت `Scoped` و `AuditSingletonWorker` به‌صورت `Singleton` ثبت شده‌اند؛ وقتی `BuildProvider(validateScopes: true)` صدا زده شود چه رخ می‌دهد؟",
            """using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.CaptiveDi;

public sealed class RequestAuditScope { public Guid ScopeId { get; } = Guid.NewGuid(); }

public sealed class AuditSingletonWorker(RequestAuditScope capturedScope)
{
    public Guid ExecuteAudit() => capturedScope.ScopeId;
}

public static class AuditDiSetup
{
    public static ServiceProvider BuildProvider(bool validateScopes)
    {
        var sc = new ServiceCollection();
        sc.AddScoped<RequestAuditScope>();
        sc.AddSingleton<AuditSingletonWorker>();
        return sc.BuildServiceProvider(new ServiceProviderOptions
        {
            ValidateScopes = validateScopes,
            ValidateOnBuild = validateScopes,
        });
    }
}""",
            "با روشن بودن `ValidateScopes` / `ValidateOnBuild` بلافاصله `AggregateException` یا `InvalidOperationException` از `Singleton` به `Scoped` رخ می‌دهد و بدون آن یک `ScopeId` یکتا برای همیشه اسیر می‌ماند.",
            "",
            """using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.CaptiveDi;

public sealed class RequestAuditScope { public Guid ScopeId { get; } = Guid.NewGuid(); }

public sealed class AuditSingletonWorker(IServiceScopeFactory scopeFactory)
{
    public Guid ExecuteAudit()
    {
        using var scope = scopeFactory.CreateScope();
        var scoped = scope.ServiceProvider.GetRequiredService<RequestAuditScope>();
        return scoped.ScopeId;
    }
}

public static class AuditDiSetup
{
    public static ServiceProvider BuildProvider(bool validateScopes)
    {
        var sc = new ServiceCollection();
        sc.AddScoped<RequestAuditScope>();
        sc.AddSingleton<AuditSingletonWorker>();
        return sc.BuildServiceProvider(new ServiceProviderOptions
        {
            ValidateScopes = validateScopes,
            ValidateOnBuild = validateScopes,
        });
    }
}""",
            """using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.CaptiveDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CaptiveDi;

public sealed class CSJ07Lab03Tests
{
    [Fact]
    public void ScopeFactoryResolvesCaptiveDependencyAndGivesFreshScopePerCall()
    {
        using var sp = AuditDiSetup.BuildProvider(validateScopes: true);
        var worker = sp.GetRequiredService<AuditSingletonWorker>();
        Assert.NotEqual(worker.ExecuteAudit(), worker.ExecuteAudit());
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.CaptiveDi;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CaptiveDi;

public sealed class CSJ07Lab03InitialTests
{
    [Fact]
    public void CaptiveScopedDependencyInsideSingletonFailsScopeValidation()
    {
        Assert.Throws<AggregateException>(() => AuditDiSetup.BuildProvider(validateScopes: true));
    }
}""",
            investigate_steps=[
                "در تست اولیه `validateScopes: false` بفرست و دو بار متوالی `worker.ExecuteAudit()` را با `Assert.Equal` مقایسه کن تا ببینی بدون خطای ساخت کانتینر، هر دو فراخوانی همان `Guid` اسیرشده را برمی‌گردانند.",
                "مقدار `ValidateOnBuild = false` و `ValidateScopes = true` را امتحان کن؛ چرا خطا به‌جای زمان ساخت کانتینر تا اولین `GetRequiredService<AuditSingletonWorker>()` پنهان می‌ماند؟",
            ],
            modify_task=(
                "در همان `AuditSingletonWorker` تزریق مستقیم `RequestAuditScope` را بردار و از `IServiceScopeFactory` همراه `using var scope = scopeFactory.CreateScope();` استفاده کن تا `CSJ07Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/OrderCleanup/OrderCleanupWorker.cs` و تست `tests/ShopCore.Tests/Features/Orders/OrderCleanup/OrderCleanupWorkerTests.cs` | "
                "در `ShopCore` سرویس `Singleton` به نام `OrderCleanupWorker` را با `IServiceScopeFactory` بساز و با `dotnet test tests/ShopCore.Tests --filter OrderCleanupWorkerTests` تحت `ValidateScopes = true, ValidateOnBuild = true` و دریافت دو `ScopeId` متمایز سبز کن."
            ),
            failure_mode="تزریق `DbContext` (`Scoped`) درون `HostedService` (`Singleton`) بدون `IServiceScopeFactory` موجب خطای استارتاپ یا نشت حافظهٔ `ChangeTracker` می‌شود.",
            tradeoff="`IServiceScopeFactory` طول عمر کنترل‌شده برای وابستگی‌های کوتاه‌عمر می‌سازد در حالی که سرویس مادر سبک و `Singleton` می‌ماند.",
        ),
    ],
    "CSJ08": [
        make_lab(
            "CSJ08-LAB-01",
            "ارسال `struct` با پارامتر `in` و شمارش فراخوانی در `OrderThresholdBox`",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/DefensiveCopy/OrderThresholdBox.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در کد زیر پس از فراخوانی `OrderThresholdEvaluator.DoubleLimit(in box)` روی `box`، مقدار `box.Calls` برابر `0` است یا `1` و مقدار بازگشتی متد چند است؟",
            """namespace ShopCore.Api.Features.Orders.DefensiveCopy;

public struct OrderThresholdBox
{
    public decimal Limit { get; set; }
    public int Calls { get; private set; }

    public decimal ComputeCap()
    {
        Calls++;
        return Limit * 2m;
    }
}

public static class OrderThresholdEvaluator
{
    public static decimal DoubleLimit(in OrderThresholdBox box) => box.ComputeCap();
}""",
            "با وجود اینکه `ComputeCap()` یک بار اجرا می‌شود و `300m` را برمی‌گرداند، به دلیل `struct` غیر-`readonly` هنگام ارسال با `in` روی یک کپی مخفی اجرا می‌شود و `box.Calls` روی متغیر اصلی همچنان `0` باقی می‌ماند.",
            "",
            """namespace ShopCore.Api.Features.Orders.DefensiveCopy;

public readonly struct OrderThresholdBox(decimal limit)
{
    public decimal Limit { get; } = limit;

    public decimal ComputeCap() => Limit * 2m;
}

public static class OrderThresholdEvaluator
{
    public static decimal DoubleLimit(in OrderThresholdBox box) => box.ComputeCap();
}""",
            """using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.DefensiveCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DefensiveCopy;

public sealed class CSJ08Lab01Tests
{
    [Fact]
    public void ReadonlyStructWithInParameterAvoidsDefensiveCopy()
    {
        Assert.True(typeof(OrderThresholdBox).IsDefined(typeof(IsReadOnlyAttribute), inherit: false));
        var box = new OrderThresholdBox(150m);
        Assert.Equal(300m, OrderThresholdEvaluator.DoubleLimit(in box));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.DefensiveCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DefensiveCopy;

public sealed class CSJ08Lab01InitialTests
{
    [Fact]
    public void CallingNonReadonlyMethodThroughInMutatesHiddenDefensiveCopy()
    {
        var box = new OrderThresholdBox { Limit = 150m };
        decimal cap = OrderThresholdEvaluator.DoubleLimit(in box);

        Assert.Equal(300m, cap);
        Assert.Equal(0, box.Calls);
    }
}""",
            investigate_steps=[
                "در امضای `DoubleLimit` کلیدواژهٔ `in` را موقتاً به `ref` تغییر بده و ببین چرا `box.Calls` برابر `1` می‌شود.",
                "کلیدواژهٔ `readonly` را به‌تنهایی فقط سرِ متد `ComputeCap()` اضافه کن و ببین چرا کامپایلر خطای تغییر وضعیت `Calls++` می‌دهد.",
            ],
            modify_task=(
                "در همان `OrderThresholdBox.cs`، `OrderThresholdBox` را به `readonly struct OrderThresholdBox(decimal limit)` تغییر بده و `ComputeCap()` را بدون تغییر وضعیت پنهان بنویس تا `CSJ08Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponCap/CouponCapRule.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponCap/CouponCapRuleTests.cs` | "
                "در `ShopCore` یک `readonly struct` به نام `CouponCapRule` برای محاسبهٔ سقف تخفیف با پارامتر `in` بساز و با `dotnet test tests/ShopCore.Tests --filter CouponCapRuleTests` وجود `IsReadOnlyAttribute` و خروجی درست را سبز کن."
            ),
        ),
        make_lab(
            "CSJ08-LAB-02",
            "فراخوانی `Extension Method` روی `null` و هم‌نامی در `OrderHintExtensions`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/Extensions/OrderHintExtensions.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در کد زیر: ۱) آیا `((OrderHint?)null).HasPriority()` هنگام اجرا `NullReferenceException` می‌دهد یا `false` برمی‌گرداند؟ ۲) خروجی `new OrderHint { Code = \"A1\" }.Describe()` از متد نمونه می‌آید یا از `OrderHintExtensions`؟",
            """using System;

namespace ShopCore.Api.Features.Orders.Extensions;

public sealed class OrderHint
{
    public string? Code { get; init; }
    public string Describe() => "instance:" + (Code ?? "none");
}

public static class OrderHintExtensions
{
    public static bool HasPriority(this OrderHint? hint) =>
        hint?.Code is not null && hint.Code.StartsWith("VIP", StringComparison.OrdinalIgnoreCase);

    public static string Describe(this OrderHint? hint) =>
        "extension:" + (hint?.Code ?? "none");
}""",
            "`((OrderHint?)null).HasPriority()` به یک متد `static` ترجمه می‌شود و بدون استثنا `false` برمی‌گرداند؛ اما `Describe()` چون در کلاس `OrderHint` وجود دارد اولویت با متد نمونه است (`\"instance:A1\"`) و روی `null` هم به متد نمونه وصل شده و `NullReferenceException` می‌اندازد.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.Extensions;

public sealed class OrderHint
{
    public string? Code { get; init; }
    public string Describe() => "instance:" + (Code ?? "none");
}

public static class OrderHintExtensions
{
    public static bool HasPriority(this OrderHint? hint) =>
        hint?.Code is not null && hint.Code.StartsWith("VIP", StringComparison.OrdinalIgnoreCase);

    public static string DescribeSafe(this OrderHint? hint) =>
        "extension:" + (hint?.Code ?? "none");
}""",
            """using ShopCore.Api.Features.Orders.Extensions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Extensions;

public sealed class CSJ08Lab02Tests
{
    [Fact]
    public void DistinctNullSafeExtensionWorksOnNullWithoutInstanceShadowing()
    {
        OrderHint? missing = null;
        Assert.False(missing.HasPriority());
        Assert.Equal("extension:none", missing.DescribeSafe());
        Assert.Equal("extension:VIP-1", new OrderHint { Code = "VIP-1" }.DescribeSafe());
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.Extensions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Extensions;

public sealed class CSJ08Lab02InitialTests
{
    [Fact]
    public void ExtensionAllowsNullButInstanceMethodShadowsSameNameAndThrowsOnNull()
    {
        OrderHint? missing = null;
        Assert.False(missing.HasPriority());
        Assert.Equal("instance:A1", new OrderHint { Code = "A1" }.Describe());
        Assert.Throws<NullReferenceException>(() => missing!.Describe());
    }
}""",
            investigate_steps=[
                "در تست اولیه با نوشتن مستقیم `OrderHintExtensions.HasPriority(missing)` ببین خروجی دقیقاً برابر `missing.HasPriority()` است (یعنی متد الحاقی در اصل فراخوانی `static` است).",
                "متد نمونهٔ `Describe()` داخل `OrderHint` را موقتاً به `DescribeDirect()` تغییر نام بده و `CSJ08Lab02InitialTests` را بزن تا ببینی به محض نبود متد هم‌نام، چگونه فراخوانی به متد الحاقی بدون استثنا منتقل می‌شود.",
            ],
            modify_task=(
                "در همان `OrderHintExtensions.cs`، متد الحاقی هم‌نام `Describe` را به `DescribeSafe(this OrderHint? hint)` با گارد `null` تغییر بده تا تداخل نام رفع شده و `CSJ08Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/NoteExt/OrderNoteExtensions.cs` و تست `tests/ShopCore.Tests/Features/Orders/NoteExt/OrderNoteExtensionsTests.cs` | "
                "در `ShopCore` برای رکورد `OrderNote(string? Text)` متد الحاقی `IsInternalNote(this OrderNote? note)` ایمن روی `null` بساز و با `dotnet test tests/ShopCore.Tests --filter OrderNoteExtensionsTests` برای `null` و رشتهٔ واقعی سبز کن."
            ),
        ),
        make_lab(
            "CSJ08-LAB-03",
            "مسیریابی رویداد سفارش با `dynamic` و الگوها در `OrderEventRouter`",
            "CrisisLab",
            "ComparisonXY",
            16,
            3,
            "src/ShopCore.Api/Features/Orders/Patterns/OrderEventRouter.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "اگر به متد `OrderEventRouter.Route(dynamic payload)` یک `ExpandoObject` بدون فیلد `UnknownField` داده شود، آیا خطا در زمان کامپایل است یا در زمان اجرا؟",
            """namespace ShopCore.Api.Features.Orders.Patterns;

public static class OrderEventRouter
{
    public static string Route(dynamic payload) => (string)payload.UnknownField;
}""",
            "کد بدون هیچ خطای کامپایل ساخته می‌شود اما در زمان اجرا با `RuntimeBinderException` سقوط می‌کند و هیچ طرح دادهٔ مشخصی ندارد.",
            "",
            """namespace ShopCore.Api.Features.Orders.Patterns;

public sealed record OrderWebhookEvent(string Kind, decimal Amount, string[] Tags);

public static class OrderEventRouter
{
    public static string Route(OrderWebhookEvent evt) => evt switch
    {
        { Kind: "Paid", Amount: >= 1000m, Tags: ["vip", ..] } => "VIP-HIGH-VALUE",
        { Kind: "Paid", Amount: > 0m } => "STANDARD-PAID",
        { Kind: "Refunded" } => "REFUND",
        _ => "IGNORED"
    };
}""",
            """using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ08Lab03Tests
{
    [Fact]
    public void PatternMatchingReplacesDynamicWithCompileTimeSafety()
    {
        Assert.Equal("VIP-HIGH-VALUE", OrderEventRouter.Route(new OrderWebhookEvent("Paid", 2500m, ["vip", "fast"])));
        Assert.Equal("STANDARD-PAID", OrderEventRouter.Route(new OrderWebhookEvent("Paid", 120m, [])));
        Assert.Equal("REFUND", OrderEventRouter.Route(new OrderWebhookEvent("Refunded", 50m, [])));
        Assert.Equal("IGNORED", OrderEventRouter.Route(new OrderWebhookEvent("Unknown", 0m, [])));
    }
}""",
            initial_tests="""using System.Dynamic;
using Microsoft.CSharp.RuntimeBinder;
using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ08Lab03InitialTests
{
    [Fact]
    public void DynamicPayloadFailsOnlyAtRuntimeWithRuntimeBinderException()
    {
        dynamic payload = new ExpandoObject();
        payload.Kind = "Paid";
        Assert.Throws<RuntimeBinderException>(() => OrderEventRouter.Route(payload));
    }
}""",
            investigate_steps=[
                "در کد اولیه بدون تغییر امضا، خط `(string)payload.UnknownField` را به `(int)payload.Kind` تغییر بده؛ آیا کامپایلر خطای تایپ می‌گیرد یا فقط هنگام اجرا سقوط می‌کند؟",
                "موقتاً در `ExpandoObject` مقدار `payload.Kind = \"Paid\"` بگذار اما نام فیلد را اشتباهی `payload.UnknownFeild` تایپ کن و اجرای تست اولیه را ببین.",
            ],
            modify_task=(
                "در همان `OrderEventRouter.cs` رکورد `OrderWebhookEvent(string Kind, decimal Amount, string[] Tags)` را تعریف و `Route` را با `switch` مبتنی بر `Property` و `List Pattern Matching` بازنویسی کن تا `CSJ08Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ShipmentMatch/ShipmentRuleMatcher.cs` و تست `tests/ShopCore.Tests/Features/Orders/ShipmentMatch/ShipmentRuleMatcherTests.cs` | "
                "در `ShopCore` روتر `ShipmentRuleMatcher` را با `Pattern Matching` برای `" + r'\"Express\"' + r"`، وزن بالای `20` و برچسب `" + r'\"fragile\"' + r"` بساز و با `dotnet test tests/ShopCore.Tests --filter ShipmentRuleMatcherTests` همهٔ شاخه‌ها را سبز کن."
            ),
            failure_mode="در List Pattern طول حداقل را با `..` کنترل کن تا آرایهٔ خالی به‌اشتباه خطا نسازد.",
            tradeoff="حذف `dynamic` هزینهٔ DLR و خطای زمان اجرا را از بین برده و قرارداد داده را شفاف می‌کند.",
        ),
    ],
    "CSJ09": [
        make_lab(
            "CSJ09-LAB-01",
            "بازپرتاب استثنا و خواندن Stack Trace در `OrderRethrowService`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/RethrowStack/OrderRethrowService.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderRethrowService.Run()` وقتی خطای `InnerInventoryCheck()` با `catch (Exception ex) { throw ex; }` دوباره پرتاب می‌شود، آیا نام متد `InnerInventoryCheck` در `ex.StackTrace` باقی می‌ماند؟",
            """#pragma warning disable CA2200
using System;

namespace ShopCore.Api.Features.Orders.RethrowStack;

public static class OrderRethrowService
{
    public static void Run()
    {
        try { InnerInventoryCheck(); }
        catch (Exception ex) { throw ex; }
    }

    private static void InnerInventoryCheck()
        => throw new InvalidOperationException("OutOfStock");
}
#pragma warning restore CA2200""",
            "دستور `throw ex;` مبدأ قبلی خطا را پاک می‌کند و نام متد واقعی `InnerInventoryCheck` از `StackTrace` حذف می‌شود.",
            "",
            """using System;
using System.Runtime.ExceptionServices;

namespace ShopCore.Api.Features.Orders.RethrowStack;

public static class OrderRethrowService
{
    public static void Run()
    {
        try { InnerInventoryCheck(); }
        catch { throw; }
    }

    public static void RethrowCaptured(ExceptionDispatchInfo captured) => captured.Throw();

    private static void InnerInventoryCheck()
        => throw new InvalidOperationException("OutOfStock");
}""",
            """using System;
using System.Runtime.ExceptionServices;
using ShopCore.Api.Features.Orders.RethrowStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RethrowStack;

public sealed class CSJ09Lab01Tests
{
    [Fact]
    public void PlainThrowAndDispatchInfoPreserveInnerInventoryCheckFrame()
    {
        var ex = Assert.Throws<InvalidOperationException>(() => OrderRethrowService.Run());
        Assert.Contains("InnerInventoryCheck", ex.StackTrace ?? "");

        var captured = ExceptionDispatchInfo.Capture(ex);
        var ex2 = Assert.Throws<InvalidOperationException>(() => OrderRethrowService.RethrowCaptured(captured));
        Assert.Contains("InnerInventoryCheck", ex2.StackTrace ?? "");
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.RethrowStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RethrowStack;

public sealed class CSJ09Lab01InitialTests
{
    [Fact]
    public void ThrowExStripsOriginalThrowingMethodFromStackTrace()
    {
        var ex = Assert.Throws<InvalidOperationException>(() => OrderRethrowService.Run());
        Assert.DoesNotContain("InnerInventoryCheck", ex.StackTrace ?? "");
    }
}""",
            investigate_steps=[
                "در کد اولیه `#pragma warning disable CA2200` را حذف کن و `dotnet build ShopCore.slnx` را اجرا کن تا ببینی خود تحلیلگر Roslyn روی `throw ex;` چه هشداری (`CA2200`) صادر می‌کند.",
                "در بلوک `catch (Exception ex) when (RecordMetric(ex))` یک متد کمکی بگذار که همیشه `false` برگرداند؛ ببین چگونه بدون ورود به `catch` (و بدون خراب شدن خط اصلی Stack) خطا ثبت می‌شود.",
            ],
            modify_task=(
                "در همان `OrderRethrowService` عبارت `throw ex;` را به `throw;` تغییر بده و `RethrowCaptured` را با `ExceptionDispatchInfo` بیفزا تا `CSJ09Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentRetry/PaymentRetryRunner.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentRetry/PaymentRetryRunnerTests.cs` | "
                "در `ShopCore` سرویس `PaymentRetryRunner` را با `ExceptionDispatchInfo` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentRetryRunnerTests` وجود نام متد مبدأ را در `StackTrace` تأیید کن."
            ),
        ),
        make_lab(
            "CSJ09-LAB-02",
            "مدیریت شکست پیش‌بینی‌پذیر موجودی در `OrderPlacementService`",
            "CrisisLab",
            "ComparisonXY",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/ResultFlow/OrderPlacementService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPlacementService.TryReserve(5, 2)` کد فعلی از `StockException` استفاده می‌کند؛ آیا تماس‌گیرنده بدون نوشتن `try/catch` می‌تواند کد خطای `409` را دریافت کند؟",
            """using System;

namespace ShopCore.Api.Features.Orders.ResultFlow;

public sealed class StockException(string msg) : Exception(msg);

public static class OrderPlacementService
{
    public static string TryReserve(int requested, int available)
    {
        if (requested > available)
            throw new StockException("INSUFFICIENT_STOCK");
        return "RESERVED";
    }
}""",
            "خیر؛ شکست پیش‌بینی‌پذیر موجودی ناکافی یک `StockException` پرتاب می‌کند و پشته را باز می‌کند تا کنترل به `catch` برگردد.",
            "",
            """namespace ShopCore.Api.Features.Orders.ResultFlow;

public sealed record OrderError(string Code, int HttpStatus, string Detail);

public readonly record struct OrderResult<T>(bool IsSuccess, T? Value, OrderError? Error)
{
    public static OrderResult<T> Ok(T value) => new(true, value, null);
    public static OrderResult<T> Fail(string code, int httpStatus, string detail)
        => new(false, default, new OrderError(code, httpStatus, detail));
}

public static class OrderPlacementService
{
    public static OrderResult<string> TryReserve(int requested, int available)
        => requested > available
            ? OrderResult<string>.Fail("INSUFFICIENT_STOCK", 409, $"موجودی کافی نیست ({available} عدد موجود است).")
            : OrderResult<string>.Ok("RESERVED");
}""",
            """using ShopCore.Api.Features.Orders.ResultFlow;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ResultFlow;

public sealed class CSJ09Lab02Tests
{
    [Fact]
    public void ResultPatternReturns409ErrorWithoutThrowingException()
    {
        var fail = OrderPlacementService.TryReserve(requested: 5, available: 2);
        Assert.False(fail.IsSuccess);
        Assert.Equal(409, fail.Error?.HttpStatus);
        Assert.Equal("INSUFFICIENT_STOCK", fail.Error?.Code);

        var ok = OrderPlacementService.TryReserve(requested: 2, available: 5);
        Assert.True(ok.IsSuccess);
        Assert.Equal("RESERVED", ok.Value);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.ResultFlow;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ResultFlow;

public sealed class CSJ09Lab02InitialTests
{
    [Fact]
    public void PredictableStockShortageThrowsExceptionAndUnwindsStack()
    {
        Assert.Throws<StockException>(() => OrderPlacementService.TryReserve(requested: 5, available: 2));
    }
}""",
            investigate_steps=[
                "در کد اولیه یک حلقهٔ `1_000` تایی با `try { TryReserve(5, 2); } catch { }` زمان‌گیری کن و با مسیر موفق `TryReserve(2, 5)` مقایسه کن تا هزینهٔ سنگین باز کردن پشتهٔ `Exception` در ترافیک بالا را عددی ببینی.",
                "در متد `TryReserve` امضای `public static bool TryReserve(int requested, int available, out string status)` بنویس؛ چرا وجود `out` برای پیام و کد HTTP متنی مثل `Result<T>` گویا نیست؟",
            ],
            modify_task=(
                "در همان `OrderPlacementService.cs` الگوی `OrderResult<string>` را جایگزین پرتاب `StockException` کن تا شکست موجودی بدون استثنا و با کد `409` برگردد و `CSJ09Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponResult/CouponValidationService.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponResult/CouponValidationServiceTests.cs` | "
                "در `ShopCore` متد `TryApply(decimal total, bool expired)` را با `Result<decimal>` بنویس تا در انقضا کد `422` بدون استثنا برگرداند و با `dotnet test tests/ShopCore.Tests --filter CouponValidationServiceTests` سبز شود."
            ),
            failure_mode="فراموش‌کردن بررسی `IsSuccess` در مصرف‌کننده ریسک خواندن `Value` پیش‌فرض را دارد.",
            tradeoff="`Result<T>` کنترل جریان بیزینسی را شفاف و سریع نگه می‌دارد و به `ProblemDetails` RFC 9457 نگاشت می‌شود.",
        ),
    ],
    "CSJ10": [
        make_lab(
            "CSJ10-LAB-02",
            "ارسال `struct`ها به تجمیع‌گر ژنریک در `OrderMetricAggregator`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            1,
            "src/ShopCore.Api/Features/Orders/GenericStructJit/OrderMetricAggregator.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderMetricAggregator.SumObjects` وقتی آرایه‌ای از `OrderLineMetric` (`struct`) به `IEnumerable<object>` پاس داده می‌شود، آیا تخصیص حافظه صفر می‌ماند؟",
            """using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.GenericStructJit;

public interface IOrderAmountMetric { decimal Amount { get; } }
public readonly record struct OrderLineMetric(decimal Amount) : IOrderAmountMetric;

public static class OrderMetricAggregator
{
    public static (decimal Sum, long AllocatedBytes) SumObjects(IEnumerable<object> metrics)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        decimal sum = metrics.Cast<IOrderAmountMetric>().Sum(m => m.Amount);
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "ارسال `OrderLineMetric` به `object[]` و `IEnumerable<object>` هر عنصر را Box کرده و همراه Enumerator خطای تخصیص غیرصفر (`AllocatedBytes > 0`) می‌سازد.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.GenericStructJit;

public interface IOrderAmountMetric { decimal Amount { get; } }
public readonly record struct OrderLineMetric(decimal Amount) : IOrderAmountMetric;

public static class OrderMetricAggregator
{
    public static (decimal Sum, long AllocatedBytes) SumStructMetrics<T>(T[] items)
        where T : struct, IOrderAmountMetric
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        decimal total = 0m;
        for (int i = 0; i < items.Length; i++)
            total += items[i].Amount;
        return (total, GC.GetAllocatedBytesForCurrentThread() - before);
    }

    public static T[] BuildBatch<T>(int count, Func<T> factory)
    {
        var arr = new T[count];
        for (int i = 0; i < count; i++) arr[i] = factory();
        return arr;
    }
}""",
            """using ShopCore.Api.Features.Orders.GenericStructJit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GenericStructJit;

public sealed class CSJ10Lab02Tests
{
    [Fact]
    public void SpecializedStructGenericSumRunsWithZeroAllocation()
    {
        OrderLineMetric[] lines = [new(120m), new(80m)];
        _ = OrderMetricAggregator.SumStructMetrics(lines);

        var (sum, alloc) = OrderMetricAggregator.SumStructMetrics(lines);
        Assert.Equal(200m, sum);
        Assert.Equal(0, alloc);
        Assert.Equal(3, OrderMetricAggregator.BuildBatch(3, () => new OrderLineMetric(10m)).Length);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.GenericStructJit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GenericStructJit;

public sealed class CSJ10Lab02InitialTests
{
    [Fact]
    public void ObjectCollectionAndLinqBoxStructElementsAndAllocate()
    {
        object[] boxed = [new OrderLineMetric(120m), new OrderLineMetric(80m)];
        _ = OrderMetricAggregator.SumObjects(boxed);
        var (sum, alloc) = OrderMetricAggregator.SumObjects(boxed);
        Assert.Equal(200m, sum);
        Assert.True(alloc > 0, $"Expected >0 allocation from enumerator/LINQ, got {alloc}");
    }
}""",
            investigate_steps=[
                "در کد اولیه پارامتر `IEnumerable<object>` را موقتاً به `IEnumerable<IOrderAmountMetric>` تغییر بده و با یک آرایهٔ `OrderLineMetric[]` تست کن تا ببینی پیمایش LINQ روی `IEnumerable<IOrderAmountMetric>` هنوز یک Enumerator شیئی می‌سازد و حافظه مصرف می‌کند.",
                "آزمایش کن اگر در متد ژنریک قید را فقط `where T : IOrderAmountMetric` (بدون `struct`) بگذاری اما آرگومان `OrderLineMetric[]` بدهی، با حلقهٔ `for` روی آرایه چه فرقی با `IEnumerable<object>` می‌بینی؟",
            ],
            modify_task=(
                "در همان `OrderMetricAggregator` متد `SumStructMetrics<T>(T[] items) where T : struct, IOrderAmountMetric` و `BuildBatch<T>` را پیاده کن تا تست `CSJ10Lab02Tests` صفر بایت تخصیص را تأیید کند."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/TaxAccumulator/TaxLineAccumulator.cs` و تست `tests/ShopCore.Tests/Features/Orders/TaxAccumulator/TaxLineAccumulatorTests.cs` | "
                "در `ShopCore` تجمیع‌کنندهٔ ژنریک `TotalTax<T>(T[] items) where T : struct, ITaxItem` را بساز و با `dotnet test tests/ShopCore.Tests --filter TaxLineAccumulatorTests` تخصیص `0` بایت را ثابت کن."
            ),
            failure_mode="فراخوانی متدهای مجازی `object` یا بسته‌بندی در `params object[]` مجدداً موجب Boxing پنهان می‌شود.",
            tradeoff="قید `where T : struct` کنار آرایه/اسپن سریع‌ترین مسیر محاسبات عددی بدون فشار GC است.",
        ),
        make_lab(
            "CSJ10-LAB-01",
            "انتساب مجموعهٔ فرزند به نوع پایه در `ProductVarianceService`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/Variance/ProductVarianceService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `ProductVarianceService.AssignThroughBaseArray` آرایهٔ `DigitalProduct[]` به متغیر `CatalogProduct[]` داده شده و سپس `new PhysicalProduct(...)` در اندیس `0` قرار می‌گیرد؛ خروجی زمان اجرا چیست؟",
            """namespace ShopCore.Api.Features.Orders.Variance;

public abstract record CatalogProduct(string Title);
public sealed record DigitalProduct(string Title) : CatalogProduct(Title);
public sealed record PhysicalProduct(string Title) : CatalogProduct(Title);

public static class ProductVarianceService
{
    public static void AssignThroughBaseArray()
    {
        CatalogProduct[] arr = new DigitalProduct[1];
        arr[0] = new PhysicalProduct("کیبورد");
    }
}""",
            "کد بدون هشدار کامپایل می‌شود اما در زمان اجرا به علت ناسازگاری نوع آرایه خطای `ArrayTypeMismatchException` پرتاب می‌کند.",
            "",
            """using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.Variance;

public abstract record CatalogProduct(string Title);
public sealed record DigitalProduct(string Title) : CatalogProduct(Title);
public sealed record PhysicalProduct(string Title) : CatalogProduct(Title);

public static class ProductVarianceService
{
    public static IReadOnlyList<string> ExtractTitles(IEnumerable<CatalogProduct> products)
        => products.Select(p => p.Title).ToList();
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.Variance;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Variance;

public sealed class CSJ10Lab01Tests
{
    [Fact]
    public void OutCovariantEnumerableAllowsSafeReadOnlyBaseConsumption()
    {
        IReadOnlyList<DigitalProduct> digital = [new("ای‌بوک .NET 10")];
        IReadOnlyList<string> titles = ProductVarianceService.ExtractTitles(digital);
        Assert.Equal(["ای‌بوک .NET 10"], titles);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.Variance;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Variance;

public sealed class CSJ10Lab01InitialTests
{
    [Fact]
    public void BrokenArrayCovarianceThrowsArrayTypeMismatchAtRuntime()
    {
        Assert.Throws<ArrayTypeMismatchException>(() => ProductVarianceService.AssignThroughBaseArray());
    }
}""",
            investigate_steps=[
                "در کد اولیه آرایه `CatalogProduct[]` را موقتاً به `List<CatalogProduct> list = new List<DigitalProduct>();` تغییر بده و بیلد بگیر تا ببینی چرا `List<T>` همان درِ ناامن را همان موقع کامپایل با خطای `CS0029` می‌بندد.",
                "در یک خط تستی نوع `IEnumerable<CatalogProduct> items = new List<DigitalProduct>();` بنویس؛ چرا کامپایلر این یکی را با اطمینان می‌پذیرد؟",
            ],
            modify_task=(
                "در همان `ProductVarianceService` آرایهٔ ناامن را کنار بگذار و متد کوواریانت خواندنی `ExtractTitles(IEnumerable<CatalogProduct> products)` را بنویس تا `CSJ10Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CatalogTitles/CatalogTitleCounter.cs` و تست `tests/ShopCore.Tests/Features/Orders/CatalogTitles/CatalogTitleCounterTests.cs` | "
                "در `ShopCore` متدی با پارامتر `IReadOnlyList<CatalogProduct>` یا `IEnumerable<CatalogProduct>` بنویس و با `dotnet test tests/ShopCore.Tests --filter CatalogTitleCounterTests` لیست‌های `DigitalProduct` و `PhysicalProduct` را بدون کست تست کن."
            ),
        ),
    ],
    "CSJ11": [
        make_lab(
            "CSJ11-LAB-03",
            "رسیدگی به استثنای مشترک‌ها در رویداد `OrderEventBus`",
            "CrisisLab",
            "BugAndFix",
            16,
            1,
            "src/ShopCore.Api/Features/Orders/MulticastBus/OrderEventBus.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderEventBus` وقتی دو مشترک روی `OrderPlaced` ثبت شده‌اند و اولی استثنا می‌اندازد، آیا در فراخوانی `Publish(101)` مشترک دوم اصلاً اجرا می‌شود؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.MulticastBus;

public sealed class OrderEventBus
{
    public event Action<long>? OrderPlaced;

    public IReadOnlyList<Exception> Publish(long orderId)
    {
        OrderPlaced?.Invoke(orderId);
        return [];
    }
}""",
            "خیر؛ زنجیرهٔ `MulticastDelegate` با اولین استثنا قطع شده و مشترک دوم هرگز اجرا نمی‌شود.",
            "",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.MulticastBus;

public sealed class OrderEventBus
{
    public event Action<long>? OrderPlaced;

    public IReadOnlyList<Exception> Publish(long orderId)
    {
        var handler = OrderPlaced;
        if (handler is null) return [];

        var errors = new List<Exception>();
        foreach (Action<long> subscriber in handler.GetInvocationList())
        {
            try
            {
                subscriber(orderId);
            }
            catch (Exception ex)
            {
                errors.Add(ex);
            }
        }
        return errors;
    }
}""",
            """using System;
using ShopCore.Api.Features.Orders.MulticastBus;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MulticastBus;

public sealed class CSJ11Lab03Tests
{
    [Fact]
    public void GetInvocationListIsolatesSubscriberFailuresSoOthersExecute()
    {
        bool secondCalled = false;
        var bus = new OrderEventBus();
        bus.OrderPlaced += _ => throw new InvalidOperationException("SMTP down");
        bus.OrderPlaced += _ => secondCalled = true;

        var errs = bus.Publish(101);
        Assert.Single(errs);
        Assert.True(secondCalled);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.MulticastBus;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MulticastBus;

public sealed class CSJ11Lab03InitialTests
{
    [Fact]
    public void DirectEventInvokeAbortsRemainingSubscribersWhenFirstThrows()
    {
        bool secondCalled = false;
        var bus = new OrderEventBus();
        bus.OrderPlaced += _ => throw new InvalidOperationException("SMTP down");
        bus.OrderPlaced += _ => secondCalled = true;

        Assert.Throws<InvalidOperationException>(() => bus.Publish(101));
        Assert.False(secondCalled);
    }
}""",
            investigate_steps=[
                "در تست اولیه یک مشترک سوم هم بعد از مشترک خراب اضافه کن و با `OrderPlaced.GetInvocationList().Length` ببین چند مشترک ثبت شده‌اند اما چندتا واقعاً اجرا می‌شوند.",
                "در کد اولیه بعد از حلقه، مقدار بازگشتی متد سومین مشترک را اگر `Func<long, string>` بود چاپ کن؛ ببین چرا `?.Invoke` معمولی فقط خروجی آخرین مشترک را نگه می‌دارد و بقیه را دور می‌ریزد.",
            ],
            modify_task=(
                "در همان `OrderEventBus.Publish` پیمایش تک‌تک اعضای `handler.GetInvocationList()` را درون `try/catch` بنویس و آرایهٔ خطاها را برگردان تا `CSJ11Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentBus/PaymentCapturedBus.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentBus/PaymentCapturedBusTests.cs` | "
                "در `ShopCore` رویداد `PaymentCapturedBus` را با `GetInvocationList` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentCapturedBusTests` ادامه یافتن مشترک دوم پس از خطای اولی را سبز کن."
            ),
            failure_mode="در نبود ایزوله‌سازی، خطای یک سرویس غیرحیاتی مثل لاگر کل رویدادهای بعدی (مثل رزرو موجودی) را متوقف می‌کند.",
            tradeoff="استفاده از `GetInvocationList()` کنترل کامل بر ادامهٔ زنجیره می‌دهد و برای تماس‌های I/O بهتر است پیام‌ها از صف غیرهم‌زمان بگذرند.",
        ),
        make_lab(
            "CSJ11-LAB-02",
            "مصرف حافظه هنگام خواندن از کش با لامبدا در `OrderTagCache`",
            "MicroLab",
            "PerformanceBenchmark",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/StaticLambda/OrderTagCache.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از گرم‌کردن برای ثبت دقیق تخصیص `DisplayClass` استفاده می‌شود)",
            "در `OrderTagCache.GetOrCreateFormatted` باوجود آنکه کلید `42` از قبل درون کش هست، آیا فراخوانی `cache.GetOrAdd(orderId, id => $\"{prefix}-{id}\")` روی هر بار صدا زدن حافظهٔ Heap مصرف می‌کند؟",
            """using System;
using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Orders.StaticLambda;

public static class OrderTagCache
{
    public static (string Value, long AllocatedBytes) GetOrCreateFormatted(
        ConcurrentDictionary<int, string> cache,
        int orderId,
        string prefix)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string val = cache.GetOrAdd(orderId, id => $"{prefix}-{id}");
        return (val, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "باوجود Cache Hit، چون لامبدا متغیر بیرونی `prefix` را Capture کرده است، کامپایلر قبل از ورود به `GetOrAdd` یک شیء Closure (`DisplayClass`) و یک `Func` تازه روی Heap می‌سازد.",
            "",
            """using System;
using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Orders.StaticLambda;

public static class OrderTagCache
{
    public static (string Value, long AllocatedBytes) GetOrCreateFormatted(
        ConcurrentDictionary<int, string> cache,
        int orderId,
        string prefix)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string val = cache.GetOrAdd(orderId, static (id, p) => $"{p}-{id}", prefix);
        return (val, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using System.Collections.Concurrent;
using ShopCore.Api.Features.Orders.StaticLambda;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticLambda;

public sealed class CSJ11Lab02Tests
{
    [Fact]
    public void StaticLambdaWithFactoryArgumentAllocatesZeroOnCacheHit()
    {
        var cache = new ConcurrentDictionary<int, string> { [42] = "ORD-42" };
        _ = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");

        var (val, alloc) = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");
        Assert.Equal("ORD-42", val);
        Assert.Equal(0, alloc);
    }
}""",
            initial_tests="""using System.Collections.Concurrent;
using ShopCore.Api.Features.Orders.StaticLambda;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticLambda;

public sealed class CSJ11Lab02InitialTests
{
    [Fact]
    public void CapturingLambdaAllocatesClosureObjectEvenOnCacheHit()
    {
        var cache = new ConcurrentDictionary<int, string> { [42] = "ORD-42" };
        _ = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");

        var (_, alloc) = OrderTagCache.GetOrCreateFormatted(cache, 42, "ORD");
        Assert.True(alloc > 0, $"Expected >0 closure allocation on cache hit, got {alloc}");
    }
}""",
            investigate_steps=[
                "در کد اولیه فقط کلمهٔ `static` را سر لامبدا بگذار (`static id => $\"{prefix}-{id}\"`) و بیلد بگیر؛ ببین چگونه کامپایلر فوراً خطای `CS8820` می‌دهد و نشت Capture را در همان ادیتور می‌گیرد.",
                "تغییر کوچکی در کد بده: یک کلید ناموجود (`999`) را صدا بزن و سپس کلید موجود (`42`) را؛ چرا در کد اولیه با وجود آماده بودن کلید `42` هنوز ده‌ها بایت مصرف می‌شود؟",
            ],
            modify_task=(
                "در همان `OrderTagCache.GetOrCreateFormatted` از نسخهٔ سه‌پارامتری (overload) به شکل `GetOrAdd(orderId, static (id, p) => $\"{p}-{id}\", prefix)` استفاده کن تا در Cache Hit تخصیص `0` بایت شود و `CSJ11Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/RouteCache/RouteNameFormatter.cs` و تست `tests/ShopCore.Tests/Features/Orders/RouteCache/RouteNameFormatterTests.cs` | "
                "در `ShopCore` متد `GetOrAddPath(ConcurrentDictionary<string, string> cache, string entity, string version)` را با `static lambda` بساز و با `dotnet test tests/ShopCore.Tests --filter RouteNameFormatterTests` تخصیص `0` بایت روی Cache Hit را تأیید کن."
            ),
        ),
        make_lab(
            "CSJ11-LAB-01",
            "ذخیره و اجرای لامبدا در حلقهٔ `OrderCallbackScheduler`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/LoopClosure/OrderCallbackScheduler.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderCallbackScheduler.BuildCallbacks()` درون حلقهٔ `for (int i = 0; i < 3; i++)` لامبدای `() => i` ذخیره شده است؛ خروجی `[0, 1, 2]` برمی‌گردد یا `[3, 3, 3]`؟",
            """using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.LoopClosure;

public static class OrderCallbackScheduler
{
    public static int[] BuildCallbacks()
    {
        var funcs = new List<Func<int>>();
        for (int i = 0; i < 3; i++)
            funcs.Add(() => i);
        return funcs.Select(f => f()).ToArray();
    }
}""",
            "هر سه تابع متغیر مشترک `i` درون یک `DisplayClass` را می‌خوانند و پس از اتمام حلقه (`i == 3`) هر سه مقدار `[3, 3, 3]` برمی‌گردانند.",
            "",
            """using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.LoopClosure;

public static class OrderCallbackScheduler
{
    public static int[] BuildCallbacks()
    {
        var funcs = new List<Func<int>>();
        for (int i = 0; i < 3; i++)
        {
            int captured = i;
            funcs.Add(() => captured);
        }
        return funcs.Select(f => f()).ToArray();
    }
}""",
            """using ShopCore.Api.Features.Orders.LoopClosure;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LoopClosure;

public sealed class CSJ11Lab01Tests
{
    [Fact]
    public void LocalCopyPerIterationCapturesDistinctLoopValues()
    {
        Assert.Equal([0, 1, 2], OrderCallbackScheduler.BuildCallbacks());
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.LoopClosure;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LoopClosure;

public sealed class CSJ11Lab01InitialTests
{
    [Fact]
    public void ForLoopVariableClosureCapturesSingleSharedFinalValue()
    {
        Assert.Equal([3, 3, 3], OrderCallbackScheduler.BuildCallbacks());
    }
}""",
            investigate_steps=[
                "در کد اولیه `for (int i = 0; i < 3; i++)` را موقتاً با `foreach (int item in new[] { 0, 1, 2 }) funcs.Add(() => item);` جایگزین و تست را اجرا کن تا تفاوت رفتار `foreach` (نسخهٔ C# 5 به بعد) را ببینی.",
                "با ابزار اندازهٔ تخصیص حافظه چک کن وقتی `int captured = i;` داخل حلقه اضافه می‌کنی، در مقایسه با کد اولیه برای هر تکرار یک نمونهٔ مجزا از Closure ساخته می‌شود یا یک نمونهٔ مشترک.",
            ],
            modify_task=(
                "در همان `OrderCallbackScheduler.BuildCallbacks` یک متغیر محلی `int captured = i;` درون بدنهٔ حلقه تعریف و داخل لامبدا استفاده کن تا `CSJ11Lab01Tests` با خروجی `[0, 1, 2]` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/BatchDelay/BatchDelayFactories.cs` و تست `tests/ShopCore.Tests/Features/Orders/BatchDelay/BatchDelayFactoriesTests.cs` | "
                "در `ShopCore` متد `Create(int count)` بساز که `Func<string>[]` برای `batch-0` تا `batch-(count-1)` برگرداند و با `dotnet test tests/ShopCore.Tests --filter BatchDelayFactoriesTests` خروجی یکتای هر خانه را سبز کن."
            ),
        ),
    ],
    "CSJ12": [
        make_lab(
            "CSJ12-LAB-01",
            "حذف سطرهای لغوشده در حلقهٔ `OrderLineCleaner`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/VersionMutation/OrderLineCleaner.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderLineCleaner.RemoveCancelled` هنگام پیمایش با `foreach` وقتی اولین سطر لغوشده (`lines.Remove(line)`) پاک می‌شود، حلقه ادامه می‌یابد یا `InvalidOperationException` می‌اندازد؟",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.VersionMutation;

public sealed record OrderLine(string Sku, bool Cancelled);

public static class OrderLineCleaner
{
    public static void RemoveCancelled(List<OrderLine> lines)
    {
        foreach (var line in lines)
        {
            if (line.Cancelled)
                lines.Remove(line);
        }
    }
}""",
            "تغییر `List<T>` مقدار داخلی `_version` را بالا می‌برد و در مرحلهٔ بعدی `Enumerator.MoveNext()` استثنای `InvalidOperationException` پرتاب می‌شود.",
            "",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.VersionMutation;

public sealed record OrderLine(string Sku, bool Cancelled);

public static class OrderLineCleaner
{
    public static void RemoveCancelled(List<OrderLine> lines)
    {
        for (int i = lines.Count - 1; i >= 0; i--)
        {
            if (lines[i].Cancelled)
                lines.RemoveAt(i);
        }
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.VersionMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VersionMutation;

public sealed class CSJ12Lab01Tests
{
    [Fact]
    public void BackwardForLoopRemovesCancelledItemsSafely()
    {
        var lines = new List<OrderLine> { new("A", true), new("B", false), new("C", true) };
        OrderLineCleaner.RemoveCancelled(lines);
        Assert.Single(lines);
        Assert.Equal("B", lines[0].Sku);
    }
}""",
            initial_tests="""using System;
using System.Collections.Generic;
using ShopCore.Api.Features.Orders.VersionMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.VersionMutation;

public sealed class CSJ12Lab01InitialTests
{
    [Fact]
    public void RemovingDuringForeachIncrementsVersionAndThrows()
    {
        var lines = new List<OrderLine> { new("A", true), new("B", false), new("C", true) };
        Assert.Throws<InvalidOperationException>(() => OrderLineCleaner.RemoveCancelled(lines));
    }
}""",
            investigate_steps=[
                "در تست اولیه لیست را تک‌عضوی با `new(\"A\", true)` بگذار و تست را بزن تا ببینی حتی روی لیست یک‌عضوی هم به محض صدا زدن `MoveNext()` پس از `Remove` خطای `_version` رخ می‌دهد.",
                "در کد اولیه به جای `foreach` موقتاً خط `lines.RemoveAll(l => l.Cancelled);` را بگذار و `dotnet test` را بزن؛ این متد در یک پاس `O(n)` با نگه داشتن اندیس بدون جابه‌جایی اضافی کار می‌کند.",
            ],
            modify_task=(
                "در همان `OrderLineCleaner.RemoveCancelled` حلقهٔ `foreach` را با حلقهٔ معکوس `for (int i = lines.Count - 1; i >= 0; i--)` و `RemoveAt(i)` (یا `RemoveAll`) جایگزین کن تا `CSJ12Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CartPrune/ExpiredCartCleaner.cs` و تست `tests/ShopCore.Tests/Features/Orders/CartPrune/ExpiredCartCleanerTests.cs` | "
                "در `ShopCore` متد `PruneExpired(List<DateTimeOffset> expiries, DateTimeOffset now)` را با حذف امن بساز و با `dotnet test tests/ShopCore.Tests --filter ExpiredCartCleanerTests` شامل دو عضو منقضیِ متوالی سبز کن."
            ),
        ),
        make_lab(
            "CSJ12-LAB-02",
            "سنجش تعداد مقایسه‌ها هنگام تطبیق فهرست در `FastSkuMatcher`",
            "MicroLab",
            "PerformanceBenchmark",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/HashSetMatch/FastSkuMatcher.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `FastSkuMatcher.FilterMatchingSkus` برای هر عضو `orderSkus` یک حلقه روی کل `allowedSkus` می‌چرخد و `comparisons++` می‌شمارد؛ برای `200` سفارش و `200` مجاز غیرهم‌نام، چند مقایسه انجام می‌شود؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.HashSetMatch;

public static class FastSkuMatcher
{
    public static (IReadOnlyList<string> Matched, int Comparisons) FilterMatchingSkus(
        IReadOnlyList<string> orderSkus,
        IReadOnlyList<string> allowedSkus)
    {
        var matched = new List<string>();
        int comparisons = 0;
        for (int i = 0; i < orderSkus.Count; i++)
        {
            for (int j = 0; j < allowedSkus.Count; j++)
            {
                comparisons++;
                if (string.Equals(orderSkus[i], allowedSkus[j], StringComparison.OrdinalIgnoreCase))
                {
                    matched.Add(orderSkus[i]);
                    break;
                }
            }
        }
        return (matched, comparisons);
    }
}""",
            "در نبود `HashSet` با جست‌وجوی تو در تو روی ناموجودها `n × m` مقایسه (`40_000` عملیات برای ۲۰۰ تا ۲۰۰) انجام می‌شود.",
            "",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.HashSetMatch;

public static class FastSkuMatcher
{
    public static (IReadOnlyList<string> Matched, int Comparisons) FilterMatchingSkus(
        IReadOnlyList<string> orderSkus,
        IReadOnlyList<string> allowedSkus)
    {
        var allowedSet = new HashSet<string>(allowedSkus, StringComparer.OrdinalIgnoreCase);
        var matched = new List<string>();
        int comparisons = 0;
        for (int i = 0; i < orderSkus.Count; i++)
        {
            comparisons++;
            if (allowedSet.Contains(orderSkus[i]))
                matched.Add(orderSkus[i]);
        }
        return (matched, comparisons);
    }
}""",
            """using System.Linq;
using ShopCore.Api.Features.Orders.HashSetMatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.HashSetMatch;

public sealed class CSJ12Lab02Tests
{
    [Fact]
    public void HashSetLookupReducesQuadraticComparisonsToLinearPass()
    {
        var orderSkus = Enumerable.Range(0, 200).Select(i => $"sku-{i}").ToArray();
        var allowedSkus = Enumerable.Range(1000, 200).Select(i => $"SKU-{i}").Append("SKU-1").ToArray();

        var (matched, comparisons) = FastSkuMatcher.FilterMatchingSkus(orderSkus, allowedSkus);
        Assert.Equal(["sku-1"], matched);
        Assert.Equal(200, comparisons);
    }
}""",
            initial_tests="""using System.Linq;
using ShopCore.Api.Features.Orders.HashSetMatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.HashSetMatch;

public sealed class CSJ12Lab02InitialTests
{
    [Fact]
    public void NestedListLookupCausesQuadraticComparisonExplosion()
    {
        var orderSkus = Enumerable.Range(0, 200).Select(i => $"SKU-{i}").ToArray();
        var allowedSkus = Enumerable.Range(1000, 200).Select(i => $"SKU-{i}").ToArray();

        var (matched, comparisons) = FastSkuMatcher.FilterMatchingSkus(orderSkus, allowedSkus);
        Assert.Empty(matched);
        Assert.Equal(40_000, comparisons);
    }
}""",
            investigate_steps=[
                "در تست اولیه اندازهٔ هر دو لیست را موقتاً از `200` به `400` دو برابر کن و خروجی `comparisons` را ثبت کن تا رشد ۴ برابری (`40_000` به `160_000`) را مستقیم ببینی.",
                "در کد اولیه `allowedSkus` را داخل `List<string>` بگذار و قبل از `FilterMatchingSkus` مقایسه کن اگر کلید `\"sku-1\"` با حروف کوچک باشد و `StringComparer.OrdinalIgnoreCase` فراموش شود چه نتیجه‌ای می‌دهد.",
            ],
            modify_task=(
                "در همان `FastSkuMatcher.FilterMatchingSkus` آرایهٔ مجازها را ابتدا وارد `HashSet<string>(allowedSkus, StringComparer.OrdinalIgnoreCase)` کرده و در یک حلقهٔ خطی بررسی کن تا `Comparisons == 200` شود و `CSJ12Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/DuplicateDetect/DuplicateOrderDetector.cs` و تست `tests/ShopCore.Tests/Features/Orders/DuplicateDetect/DuplicateOrderDetectorTests.cs` | "
                "در `ShopCore` متد `HasDuplicates(IReadOnlyList<long> ids)` را با `HashSet<long>(capacity: ids.Count)` بساز و با `dotnet test tests/ShopCore.Tests --filter DuplicateOrderDetectorTests` حالت خالی، تکراری و یکتا را سبز کن."
            ),
        ),
        make_lab(
            "CSJ12-LAB-03",
            "نمای خواندنی جدول تعرفه پس از تغییر منبع در `TariffLookupService`",
            "CrisisLab",
            "ComparisonXY",
            16,
            3,
            "src/ShopCore.Api/Features/Orders/FrozenLookup/TariffLookupService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `TariffLookupService.BuildLookup(backing)` خروجی با `AsReadOnly()` برگردانده می‌شود؛ اگر پس از ساخت خروجی مقدار `backing[\"STD\"]` را به `999m` تغییر بدهیم، خواندن کلید `\"STD\"` از خروجی `BuildLookup` چه عددی (`100m` یا `999m`) برمی‌گرداند؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.FrozenLookup;

public static class TariffLookupService
{
    public static IReadOnlyDictionary<string, decimal> BuildLookup(Dictionary<string, decimal> backing)
        => backing.AsReadOnly();
}""",
            "متد `AsReadOnly()` فقط یک پوشش زنده می‌سازد؛ بنابراین تغییر دیکشنری اصلی بلافاصله در `lookup[\"STD\"]` منعکس شده و مقدار `999m` خوانده می‌شود.",
            "",
            """using System;
using System.Collections.Frozen;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.FrozenLookup;

public static class TariffLookupService
{
    public static IReadOnlyDictionary<string, decimal> BuildLookup(Dictionary<string, decimal> backing)
        => backing.ToFrozenDictionary(StringComparer.OrdinalIgnoreCase);
}""",
            """using System.Collections.Frozen;
using System.Collections.Generic;
using ShopCore.Api.Features.Orders.FrozenLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FrozenLookup;

public sealed class CSJ12Lab03Tests
{
    [Fact]
    public void FrozenDictionaryPreservesSnapshotDespiteSourceMutation()
    {
        var backing = new Dictionary<string, decimal> { ["STD"] = 100m };
        var lookup = TariffLookupService.BuildLookup(backing);
        backing["STD"] = 999m;

        Assert.IsAssignableFrom<FrozenDictionary<string, decimal>>(lookup);
        Assert.Equal(100m, lookup["std"]);
    }
}""",
            initial_tests="""using System.Collections.Generic;
using ShopCore.Api.Features.Orders.FrozenLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FrozenLookup;

public sealed class CSJ12Lab03InitialTests
{
    [Fact]
    public void AsReadOnlyReflectsMutationsMadeToBackingDictionary()
    {
        var backing = new Dictionary<string, decimal> { ["STD"] = 100m };
        var lookup = TariffLookupService.BuildLookup(backing);
        backing["STD"] = 999m;

        Assert.Equal(999m, lookup["STD"]);
    }
}""",
            investigate_steps=[
                "در تست اولیه پیش از چک نهایی، کلید جدیدی مثل `backing[\"VIP\"] = 50m;` اضافه کن و ببین چرا عضو جدید هم فوراً درون `lookup` قبلی ظاهر می‌شود.",
                "اگر یک نخ در حلقه در حال `foreach (var kv in lookup)` باشد و نخ دیگر هم‌زمان `backing[\"VIP\"] = 50m;` بنویسد، چه استثنایی رخ می‌دهد؟ با تغییر دادن موقت `backing` به `ImmutableDictionary` یا کپی مستقل تفاوت رفتار را ببین.",
            ],
            modify_task=(
                "در همان `TariffLookupService.BuildLookup` خروجی را به `backing.ToFrozenDictionary(StringComparer.OrdinalIgnoreCase)` تغییر بده تا کپی غیرقابل‌تغییر و مستقل بسازد و `CSJ12Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/VatLookup/CountryVatLookup.cs` و تست `tests/ShopCore.Tests/Features/Orders/VatLookup/CountryVatLookupTests.cs` | "
                "در `ShopCore` سرویس `CountryVatLookup` را با `FrozenDictionary<string, decimal>` بساز و با `dotnet test tests/ShopCore.Tests --filter CountryVatLookupTests` استقلال از منبع ورودی و بی‌حساسیتی به حروف را سبز کن."
            ),
            failure_mode="اتکای ناآگاهانه به `IReadOnlyCollection`/`AsReadOnly` به‌جای کپی تغییرناپذیر باعث Race Condition هنگام ویرایش از نخ دیگر می‌شود.",
            tradeoff="`FrozenDictionary` بالاترین هزینهٔ ساخت اما سریع‌ترین خواندن و ایمنی اسنپ‌شات را برای پیکربندی راه‌اندازی دارد.",
        ),
    ],
}
