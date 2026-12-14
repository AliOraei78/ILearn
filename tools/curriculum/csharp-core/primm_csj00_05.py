"""Upgraded single-concept PRIMM labs for CSJ00..CSJ05 (Phase 0..1)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_CSJ00_05: dict[str, list[dict]] = {
    "CSJ00": [
        make_lab(
            "CSJ00-LAB-01",
            "محاسبهٔ تخفیف درصدی سفارش در `OrderPricingCalculator`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/DecimalDivision/OrderPricingCalculator.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ `[Fact]` یک متد تست را نشان می‌دهد و `Assert.Equal` مقدار مورد انتظار و واقعی را مقایسه می‌کند)",
            "در `OrderPricingCalculator.ComputeFinalTotal(100m, 2, 15)` وقتی `discountPercent / 100` روی دو عدد صحیح (`int`) انجام می‌شود، مقدار بازگشتی چند می‌شود (`170m` یا `200m`)؟",
            """namespace ShopCore.Api.Features.Orders.DecimalDivision;

public static class OrderPricingCalculator
{
    public static decimal ComputeFinalTotal(decimal unitPrice, int quantity, int discountPercent)
    {
        decimal subtotal = unitPrice * quantity;
        decimal factor = discountPercent / 100;
        return subtotal - (subtotal * factor);
    }
}""",
            "تخفیف صفر حساب می‌شود (`15 / 100 == 0`) و کل مبلغ `200m` بدون کسر ۱۵٪ برمی‌گردد.",
            "",
            """namespace ShopCore.Api.Features.Orders.DecimalDivision;

public static class OrderPricingCalculator
{
    public static decimal ComputeFinalTotal(decimal unitPrice, int quantity, int discountPercent)
    {
        if (unitPrice < 0m || quantity < 0)
            return 0m;
        if (discountPercent < 0 || discountPercent > 100)
            return unitPrice * quantity;

        decimal subtotal = unitPrice * quantity;
        decimal discount = subtotal * (discountPercent / 100m);
        return subtotal - discount;
    }
}""",
            """using ShopCore.Api.Features.Orders.DecimalDivision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DecimalDivision;

public sealed class CSJ00Lab01Tests
{
    [Fact]
    public void ComputeFinalTotal_AppliesDecimalDiscountAccurately()
    {
        decimal total = OrderPricingCalculator.ComputeFinalTotal(100m, 2, 15);
        Assert.Equal(170.00m, total);
        Assert.Equal(200m, OrderPricingCalculator.ComputeFinalTotal(100m, 2, 150));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.DecimalDivision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DecimalDivision;

public sealed class CSJ00Lab01InitialTests
{
    [Fact]
    public void IntegerDivisionTruncatesDiscountFactorToZero()
    {
        decimal total = OrderPricingCalculator.ComputeFinalTotal(100m, 2, 15);
        Assert.Equal(200m, total);
    }
}""",
            investigate_steps=[
                "در کد اولیه `OrderPricingCalculator.cs` عدد `100` را موقتاً به `100.0` (نوع `double`) تغییر بده و `dotnet build ShopCore.slnx` را اجرا کن تا ببینی چرا کامپایلر اجازهٔ ضرب `double` و `decimal` را نمی‌دهد.",
                "حالا عدد `100` را به `100m` تغییر بده و `CSJ00Lab01InitialTests` را دوباره اجرا کن؛ چرا با وجود درست شدن نتیجهٔ `170m`، تستِ اولیه قرمز شد؟",
            ],
            modify_task=(
                "در همان `OrderPricingCalculator.ComputeFinalTotal`، مخرج را به `100m` تغییر بده و دو شرط سادهٔ `if` برای کنترل منفی نبودن قیمت/تعداد و محدودهٔ `0..100` درصد تخفیف اضافه کن تا تست پذیرش `CSJ00Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "در همان فایل `OrderPricingCalculator.cs` درون `ShopCore` متد `ComputeFee(decimal orderTotal, int taxPercent)` را اضافه کن که نرخ درصد را با `100m` محاسبه کند؛ سپس در همان `CSJ00Lab01Tests.cs` یک `[Fact]` بنویس و با `dotnet test tests/ShopCore.Tests --filter CSJ00Lab01Tests` نتیجهٔ `9m` روی مبلغ `100m` و نرخ `9٪` را تأیید کن."
            ),
        ),
        make_lab(
            "CSJ00-LAB-02",
            "یافتن بیشینهٔ مبالغ سفارش در `OrderSummaryStats`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/ArrayMax/OrderSummaryStats.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderSummaryStats.FindMaxOrNull` وقتی آرایهٔ `amounts` برابر `[-20, -5, -90]` یا آرایهٔ خالی باشد، متد چه مقداری برمی‌گرداند؟",
            """namespace ShopCore.Api.Features.Orders.ArrayMax;

public static class OrderSummaryStats
{
    public static int? FindMaxOrNull(int[]? amounts)
    {
        if (amounts == null)
            return 0;

        int max = 0;
        foreach (int amount in amounts)
        {
            if (amount > max)
                max = amount;
        }
        return max;
    }
}""",
            "در هر سه حالت `[-20, -5, -90]`، آرایهٔ خالی و `null` مقدار نادرست `0` برمی‌گردد؛ چون مقدار شروع `max = 0` از تمام اعداد منفی بزرگ‌تر است و برای خالی هم `null` برنگشته است.",
            "",
            """namespace ShopCore.Api.Features.Orders.ArrayMax;

public static class OrderSummaryStats
{
    public static int? FindMaxOrNull(int[]? amounts)
    {
        if (amounts == null || amounts.Length == 0)
            return null;

        int max = amounts[0];
        for (int i = 1; i < amounts.Length; i++)
        {
            if (amounts[i] > max)
                max = amounts[i];
        }
        return max;
    }
}""",
            """using ShopCore.Api.Features.Orders.ArrayMax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ArrayMax;

public sealed class CSJ00Lab02Tests
{
    [Fact]
    public void FindMaxOrNull_HandlesNullEmptyAndAllNegativeArrays()
    {
        Assert.Null(OrderSummaryStats.FindMaxOrNull(null));
        Assert.Null(OrderSummaryStats.FindMaxOrNull(new int[0]));
        Assert.Equal(-5, OrderSummaryStats.FindMaxOrNull(new[] { -20, -5, -90 }));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.ArrayMax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ArrayMax;

public sealed class CSJ00Lab02InitialTests
{
    [Fact]
    public void ZeroSeedProducesWrongZeroOnNegativeAndEmptyArrays()
    {
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(new[] { -20, -5, -90 }));
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(new int[0]));
        Assert.Equal(0, OrderSummaryStats.FindMaxOrNull(null));
    }
}""",
            investigate_steps=[
                "در کد اولیه موقتاً شرط `if (amounts == null)` را بردار و یک ورودی `null` به متد بفرست تا خطای واقعی `NullReferenceException` را هنگام `foreach` ببینی.",
                "اگر فقط `int max = int.MinValue;` (`int.MinValue` یعنی کمترین عدد صحیح حدود `-۲ میلیارد`) بگذاری و آرایهٔ خالی `new int[0]` بدهی، با اجرای تست چه عدد عجیبی به‌جای `null` برمی‌گردد؟",
            ],
            modify_task=(
                "در همان `OrderSummaryStats.FindMaxOrNull` ابتدا با شرط `if (amounts == null || amounts.Length == 0) return null;` آرایهٔ نامعتبر را رد کن و سپس `max` را با `amounts[0]` آغاز کن تا `CSJ00Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ArrayMin/OrderMinAmountFinder.cs` و تست `tests/ShopCore.Tests/Features/Orders/ArrayMin/OrderMinAmountFinderTests.cs` | "
                "در `ShopCore` متد `FindMinOrNull(int[]? amounts)` را بساز و با `dotnet test tests/ShopCore.Tests --filter OrderMinAmountFinderTests` حالت `null`، آرایهٔ خالی و تمام‌مثبت (`[300, 120, 450] -> 120`) را سبز کن."
            ),
        ),
        make_lab(
            "CSJ00-LAB-03",
            "واکشی تعداد کالا از دیکشنری در `OrderSkuCounter`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/DictLookup/OrderSkuCounter.cs",
            [3],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ نکته: در تست اولیه `Assert.Throws<KeyNotFoundException>` چک می‌کند متد واقعاً آن خطا را بدهد)",
            "در `OrderSkuCounter.GetCount` وقتی کلید `\"MISSING\"` درون دیکشنری `skuCounts` نباشد، خواندن مستقیم `skuCounts[sku]` چه نتیجه‌ای دارد؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.DictLookup;

public static class OrderSkuCounter
{
    public static int GetCount(Dictionary<string, int>? skuCounts, string? sku)
    {
        ArgumentNullException.ThrowIfNull(skuCounts);
        ArgumentNullException.ThrowIfNull(sku);
        return skuCounts[sku];
    }
}""",
            "فراخوانی `GetCount` برای کلید ناموجود استثنای `KeyNotFoundException` پرتاب می‌کند.",
            "",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.DictLookup;

public static class OrderSkuCounter
{
    public static int GetCount(Dictionary<string, int>? skuCounts, string? sku)
    {
        if (skuCounts == null || sku == null)
            return 0;

        if (skuCounts.TryGetValue(sku, out int count))
            return count;

        return 0;
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.DictLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DictLookup;

public sealed class CSJ00Lab03Tests
{
    [Fact]
    public void TryGetValueReturnsCountOrZeroSafelyWithoutThrowing()
    {
        var counts = new Dictionary<string, int> { ["SKU-1"] = 3 };
        Assert.Equal(3, OrderSkuCounter.GetCount(counts, "SKU-1"));
        Assert.Equal(0, OrderSkuCounter.GetCount(counts, "MISSING"));
        Assert.Equal(0, OrderSkuCounter.GetCount(null, "SKU-1"));
        Assert.Equal(0, OrderSkuCounter.GetCount(counts, null));
    }
}""",
            initial_tests="""using System.Collections.Generic;
using ShopCore.Api.Features.Orders.DictLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DictLookup;

public sealed class CSJ00Lab03InitialTests
{
    [Fact]
    public void IndexerLookupThrowsKeyNotFoundExceptionWhenKeyMissing()
    {
        var counts = new Dictionary<string, int> { ["SKU-1"] = 3 };
        Assert.Throws<KeyNotFoundException>(() => OrderSkuCounter.GetCount(counts, "MISSING"));
    }
}""",
            investigate_steps=[
                "در کد اولیه قبل از خواندن `skuCounts[sku]` موقتاً یک شرط `ContainsKey(sku)` بگذار و تست را اجرا کن؛ چرا با وجود کارکرد درست، جست‌وجوی جدول هش دو بار انجام شده است؟",
                "مقدار `sku` را در تست موقتاً به `null` تغییر بده و خطای `ArgumentNullException` را در مقایسه با گارد `if (sku == null) return 0;` ببین.",
            ],
            modify_task=(
                "در همان `OrderSkuCounter.GetCount` شرط‌های پرتاب خطا را بردار، پیش از دسترسی `skuCounts == null || sku == null` را چک کن و با تک‌جست‌وجوی `skuCounts.TryGetValue(sku, out int count)` مقدار یا `0` را برگردان تا `CSJ00Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponLookup/CouponRateRegistry.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponLookup/CouponRateRegistryTests.cs` | "
                "در `ShopCore` متد `GetRateOrZero(Dictionary<string, decimal>? rates, string? code)` را با `TryGetValue` بنویس و با `dotnet test tests/ShopCore.Tests --filter CouponRateRegistryTests` برای کلید موجود، ناموجود و `null` سبز کن."
            ),
        ),
    ],
    "CSJ01": [
        make_lab(
            "CSJ01-LAB-01",
            "ویرایش عضوِ فهرست تخفیف‌ها در `DiscountRuleUpdater`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/StructListCopy/DiscountRuleUpdater.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `DiscountRuleUpdater.TryIncreaseFirst` وقتی `var item = list[0]; item.Increase(5m);` اجرا می‌شود، مقدار `list[0].Percent` روی خروجی برابر `10m` می‌ماند یا `15m` می‌شود؟",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.StructListCopy;

public struct DiscountRule
{
    public decimal Percent;
    public void Increase(decimal delta) => Percent += delta;
}

public static class DiscountRuleUpdater
{
    public static decimal TryIncreaseFirst()
    {
        var list = new List<DiscountRule> { new() { Percent = 10m } };
        var item = list[0];
        item.Increase(5m);
        return list[0].Percent;
    }
}""",
            "`list[0].Percent` همچنان `10m` باقی می‌ماند، چون ایندکسر `List<T>` یک کپی از `DiscountRule` را برمی‌گرداند و تغییر فقط روی متغیر محلی `item` رخ داده است.",
            "",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.StructListCopy;

public readonly struct DiscountRule(decimal percent)
{
    public decimal Percent { get; } = percent;
    public DiscountRule Increase(decimal delta) => new(Percent + delta);
}

public static class DiscountRuleUpdater
{
    public static decimal ApplyIncrease(List<DiscountRule> list, int index, decimal delta)
    {
        list[index] = list[index].Increase(delta);
        return list[index].Percent;
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.StructListCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StructListCopy;

public sealed class CSJ01Lab01Tests
{
    [Fact]
    public void ImmutableStructUpdateRequiresExplicitReassignmentInList()
    {
        var rules = new List<DiscountRule> { new(10m) };
        DiscountRule copy = rules[0];
        _ = copy.Increase(5m);
        Assert.Equal(10m, rules[0].Percent);

        Assert.Equal(15m, DiscountRuleUpdater.ApplyIncrease(rules, 0, 5m));
        Assert.Equal(15m, rules[0].Percent);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.StructListCopy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StructListCopy;

public sealed class CSJ01Lab01InitialTests
{
    [Fact]
    public void MutatingCopiedStructFromListIndexerLeavesOriginalElementUnchanged()
    {
        Assert.Equal(10m, DiscountRuleUpdater.TryIncreaseFirst());
    }
}""",
            investigate_steps=[
                "در کد اولیه خط `var item = list[0];` را بردار و مستقیم `list[0].Increase(5m);` بنویس؛ چه خطای کامپایل (`CS1612`) ظاهر می‌شود و اگر نوع کلکسیون آرایهٔ `DiscountRule[]` باشد چه فرقی دارد؟",
                "روی `public struct DiscountRule` موقتاً کلیدواژهٔ `readonly` اضافه کن (`public readonly struct`) و بیلد بگیر تا خطای کامپایل روی `Percent += delta;` را مستقیم ببینی.",
            ],
            modify_task=(
                "در همان فایل `DiscountRuleUpdater.cs`، `DiscountRule` را به `readonly struct` تبدیل کن و در `DiscountRuleUpdater` متد `ApplyIncrease(List<DiscountRule> list, int index, decimal delta)` را با انتساب صریح بنویس تا `CSJ01Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WeightBonus/ShippingWeightBonus.cs` و تست `tests/ShopCore.Tests/Features/Orders/WeightBonus/ShippingWeightBonusTests.cs` | "
                "در `ShopCore` یک `readonly struct` به نام `ShippingWeightBonus` بساز و با به‌روزرسانی مقدار درون `Dictionary<string, ShippingWeightBonus>` و اجرای `dotnet test tests/ShopCore.Tests --filter ShippingWeightBonusTests` تغییر مبلغ کلید `\"heavy\"` را ثابت کن."
            ),
        ),
        make_lab(
            "CSJ01-LAB-02",
            "سنجش مصرف حافظه در ارسال مکرر `struct` به `ZeroBoxAuditDispatcher`",
            "CrisisLab",
            "PerformanceBenchmark",
            22,
            2,
            "src/ShopCore.Api/Features/Orders/ZeroBoxAudit/ZeroBoxAuditDispatcher.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ نکته: `GC.GetAllocatedBytesForCurrentThread()` بایت‌های تخصیص‌یافته در نخ جاری را اندازه می‌گیرد و `(long Sum, long AllocatedBytes)` یک ValueTuple برای برگرداندن هم‌زمان دو مقدار نام‌دار است)",
            "در `ZeroBoxAuditDispatcher.MeasureSum` وقتی درون حلقهٔ `10_000` تایی `IAuditMetric boxed = new OrderAuditEntry(i);` می‌نویسیم، آیا `GC.GetAllocatedBytesForCurrentThread()` صفر می‌ماند یا برای هر تکرار حافظه تخصیص داده می‌شود؟",
            """using System;

namespace ShopCore.Api.Features.Orders.ZeroBoxAudit;

public interface IAuditMetric { int OrderCode { get; } }

public readonly struct OrderAuditEntry(int orderCode) : IAuditMetric
{
    public int OrderCode { get; } = orderCode;
}

public static class ZeroBoxAuditDispatcher
{
    public static (long Sum, long AllocatedBytes) MeasureSum(int iterations)
    {
        _ = new OrderAuditEntry(0);
        long before = GC.GetAllocatedBytesForCurrentThread();
        long sum = 0;
        for (int i = 0; i < iterations; i++)
        {
            IAuditMetric boxed = new OrderAuditEntry(i);
            sum += boxed.OrderCode;
        }
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "تخصیص هر `OrderAuditEntry` داخل مرجع اینترفیس `IAuditMetric` یک `Box` روی Heap می‌سازد و برای ۱۰٬۰۰۰ تکرار ده‌ها کیلوبایت حافظه مصرف می‌کند (`AllocatedBytes > 200_000`).",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.ZeroBoxAudit;

public interface IAuditMetric { int OrderCode { get; } }

public readonly struct OrderAuditEntry(int orderCode) : IAuditMetric
{
    public int OrderCode { get; } = orderCode;
}

public static class ZeroBoxAuditDispatcher
{
    public static (long Sum, long AllocatedBytes) MeasureSum<T>(T sample, int iterations)
        where T : struct, IAuditMetric
    {
        long sum = 0;
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < iterations; i++)
            sum += sample.OrderCode;
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using ShopCore.Api.Features.Orders.ZeroBoxAudit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ZeroBoxAudit;

public sealed class CSJ01Lab02Tests
{
    [Fact]
    public void GenericStructConstraint_AllocatesZeroBytes()
    {
        var sample = new OrderAuditEntry(7);
        _ = ZeroBoxAuditDispatcher.MeasureSum(sample, 10);
        var (sum, allocated) = ZeroBoxAuditDispatcher.MeasureSum(sample, 10_000);

        Assert.Equal(70_000, sum);
        Assert.Equal(0, allocated);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.ZeroBoxAudit;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ZeroBoxAudit;

public sealed class CSJ01Lab02InitialTests
{
    [Fact]
    public void CastingStructToInterfaceInsideLoopCausesHeavyHeapBoxing()
    {
        var (_, allocated) = ZeroBoxAuditDispatcher.MeasureSum(10_000);
        Assert.True(allocated >= 200_000, $"Expected >200KB boxed allocation, got {allocated}");
    }
}""",
            investigate_steps=[
                "در کد اولیه به‌جای `IAuditMetric boxed = new OrderAuditEntry(i);` از نوع مستقیم `var entry = new OrderAuditEntry(i);` استفاده کن و `dotnet test` را دوباره بزن تا افت فوری `AllocatedBytes` به `0` را ببینی.",
                "حالا نوع پارامتر `boxed` را به یک اینترفیس ژنریک (مثل `IComparable<int>`) تغییر بده یا `_ = new OrderAuditEntry(i).GetType();` صدا بزن تا ببینی حتی اینترفیس ژنریک و متد `GetType()` نیز `struct` را درون Box قرار می‌دهند.",
            ],
            modify_task=(
                "در همان کلاس `ZeroBoxAuditDispatcher` متد `MeasureSum` را به شکل ژنریکِ مقید به ساختار یعنی `MeasureSum<T>(T sample, int iterations) where T : struct, IAuditMetric` (`where T : struct, IAuditMetric` قید کامپایلر برای جلوگیری از Boxing است) اصلاح کن تا تست `CSJ01Lab02Tests` مقدار دقیق `0` بایت تخصیص را ثبت کند."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/MetricBatcher/ZeroAllocMetricBatcher.cs` و تست `tests/ShopCore.Tests/Features/Orders/MetricBatcher/ZeroAllocMetricBatcherTests.cs` | "
                "در `ShopCore` رابط `IMetricScore` و متد ژنریک `ZeroAllocMetricBatcher.Aggregate<T>` را بساز و با `dotnet test tests/ShopCore.Tests --filter ZeroAllocMetricBatcherTests` تخصیص `0` بایت را در ۱۰٬۰۰۰ تکرار ثبت کن."
            ),
            failure_mode="فراخوانی `GetType()` یا ارسال `struct` به `string.Format`/`params object[]` هم بی‌سرصدا باعث Boxing می‌شود.",
            tradeoff="قید `where T : struct, IAuditMetric` سرعت بالا و صفر تخصیص می‌دهد، اما اگر اندازهٔ `struct` بزرگ‌تر از ۲۴ بایت باشد هزینهٔ کپی هنگام ارسال زیاد می‌شود.",
        ),
    ],
    "CSJ02": [
        make_lab(
            "CSJ02-LAB-01",
            "برابری دو بستهٔ سفارش با فهرست شناسه در `OrderBatch`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/RecordEquality/OrderBatch.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "دو نمونهٔ `new OrderBatch(\"B1\", [101L, 102L])` (پسوند L نشانهٔ نوع `long` است) مقدار یکسانی دارند؛ در کد فعلی `OrderBatch` آیا `a == b` برابر `true` است یا `false`؟",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.RecordEquality;

public sealed record OrderBatch(string BatchCode, List<long> OrderIds);""",
            "`a == b` مقدار `false` برمی‌گرداند و داخل `HashSet<OrderBatch>` دو عضو مجزا ساخته می‌شود، زیرا `record` برای فیلد `List<long>` فقط برابری مرجع (`ReferenceEquals`) را بررسی می‌کند.",
            "",
            """using System;
using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.RecordEquality;

public sealed record OrderBatch(string BatchCode, IReadOnlyList<long> OrderIds)
{
    public bool Equals(OrderBatch? other) =>
        other is not null &&
        string.Equals(BatchCode, other.BatchCode, StringComparison.Ordinal) &&
        OrderIds.SequenceEqual(other.OrderIds);

    public override int GetHashCode()
    {
        var hash = new HashCode();
        hash.Add(BatchCode, StringComparer.Ordinal);
        foreach (long id in OrderIds) hash.Add(id);
        return hash.ToHashCode();
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.RecordEquality;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RecordEquality;

public sealed class CSJ02Lab01Tests
{
    [Fact]
    public void OrderBatch_ComparesOrderIdsByValueAndMatchesHashCode()
    {
        var a = new OrderBatch("B1", [101L, 102L]);
        var b = new OrderBatch("B1", [101L, 102L]);
        Assert.Equal(a, b);
        Assert.Equal(a.GetHashCode(), b.GetHashCode());
        Assert.Single(new HashSet<OrderBatch> { a, b });
    }
}""",
            initial_tests="""using System.Collections.Generic;
using ShopCore.Api.Features.Orders.RecordEquality;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RecordEquality;

public sealed class CSJ02Lab01InitialTests
{
    [Fact]
    public void RecordUsesReferenceEqualityForNestedList()
    {
        var a = new OrderBatch("B1", [101L, 102L]);
        var b = new OrderBatch("B1", [101L, 102L]);
        Assert.NotEqual(a, b);
        Assert.Equal(2, new HashSet<OrderBatch> { a, b }.Count);
    }
}""",
            investigate_steps=[
                "در `OrderBatch` فقط `public bool Equals(OrderBatch? other)` را با مقایسهٔ تک‌تک عناصر پیاده کن (بدون بازنویسی `GetHashCode()`) و روی `CSJ02Lab01Tests` ببین چرا `HashSet` هنوز هر دو نمونه را درج می‌کند.",
                "نوع `List<long>` قابل‌تغییر را با آرایهٔ تغییرناپذیر `ImmutableArray<long>` عوض کن و ببین پس از اضافه کردن یک عضو به لیست ورودی بیرونی، چگونه مقدار هش شیء درون `HashSet` در نسخهٔ لیست خراب می‌شود.",
            ],
            modify_task=(
                "در همان `OrderBatch.cs` برابری ساختاری `Equals(OrderBatch? other)` و `GetHashCode()` مبتنی بر `SequenceEqual` و `HashCode` را بنویس تا `CSJ02Lab01Tests` با `HashSet.Count == 1` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/TagBundle/CouponTagBundle.cs` و تست `tests/ShopCore.Tests/Features/Orders/TagBundle/CouponTagBundleTests.cs` | "
                "در `ShopCore` رکورد `CouponTagBundle(string Campaign, IReadOnlyList<string> Tags)` را با `Equals` و `GetHashCode` هم‌تراز بساز و با `dotnet test tests/ShopCore.Tests --filter CouponTagBundleTests` قرارگیری درست در `HashSet` و `Dictionary` را تست کن."
            ),
        ),
        make_lab(
            "CSJ02-LAB-02",
            "جست‌وجو پس از تغییر ویژگی کلید درون `OrderCacheService`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/CacheKeyMutation/OrderCacheService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderCacheService.ReproduceLookup` وقتی کلید `k` با کد `\"ORD-1\"` وارد `map` شده و بعد `k.Code = \"ORD-2\";` تغییر می‌کند، مقدار `FoundAfterMutate` و `Count` چند است؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.CacheKeyMutation;

public sealed class OrderCacheKey
{
    public string Code { get; set; } = "";
    public override bool Equals(object? obj) => obj is OrderCacheKey other && Code == other.Code;
    public override int GetHashCode() => Code.GetHashCode(StringComparison.Ordinal);
}

public static class OrderCacheService
{
    public static (bool FoundAfterMutate, int Count) ReproduceLookup()
    {
        var map = new Dictionary<OrderCacheKey, decimal>();
        var k = new OrderCacheKey { Code = "ORD-1" };
        map[k] = 500m;
        k.Code = "ORD-2";
        return (map.ContainsKey(k), map.Count);
    }
}""",
            "`FoundAfterMutate == false` و `Count == 1` برمی‌گردد؛ زیرا مدخل زیر سطل هشِ قدیم (`ORD-1`) مدفون شده و هیچ جست‌وجویی نه با کلید قدیم و نه با جدید پیدایش نمی‌کند.",
            "",
            """using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.CacheKeyMutation;

public readonly record struct OrderCacheKey(string Code);

public static class OrderCacheService
{
    public static Dictionary<OrderCacheKey, decimal> UpdateKey(
        Dictionary<OrderCacheKey, decimal> cache,
        OrderCacheKey oldKey,
        OrderCacheKey newKey)
    {
        if (cache.Remove(oldKey, out decimal value))
            cache[newKey] = value;
        return cache;
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.CacheKeyMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CacheKeyMutation;

public sealed class CSJ02Lab02Tests
{
    [Fact]
    public void ImmutableKeyUpdateRehashesCleanlyWithoutOrphanEntries()
    {
        var cache = new Dictionary<OrderCacheKey, decimal> { [new("ORD-1")] = 500m };
        OrderCacheService.UpdateKey(cache, new("ORD-1"), new("ORD-2"));
        Assert.False(cache.ContainsKey(new("ORD-1")));
        Assert.Single(cache);
        Assert.Equal(500m, cache[new("ORD-2")]);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.CacheKeyMutation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CacheKeyMutation;

public sealed class CSJ02Lab02InitialTests
{
    [Fact]
    public void MutatingKeyPropertyInsideDictionaryOrphansEntry()
    {
        var (found, count) = OrderCacheService.ReproduceLookup();
        Assert.False(found);
        Assert.Equal(1, count);
    }
}""",
            investigate_steps=[
                "در `OrderCacheService.ReproduceLookup()` پس از خط `k.Code = \"ORD-2\";` هم `map.ContainsKey(new OrderCacheKey { Code = \"ORD-1\" })` و هم با `\"ORD-2\"` را تست و نتیجهٔ هر دو را مشاهده کن.",
                "در `OrderCacheKey` موقتاً یکی از دو متد `GetHashCode` یا `Equals` را کامنت کن و ببین چطور بدون قرارداد هم‌تراز حتی دو شیء برابر هم در `Dictionary` پیدا نمی‌شوند.",
            ],
            modify_task=(
                "در همان `OrderCacheService.cs` کلید `OrderCacheKey` را به `readonly record struct OrderCacheKey(string Code)` تغییرناپذیر تبدیل کن و متد `UpdateKey` را با `Remove` و درج کلید جدید بنویس تا `CSJ02Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/RateKey/UserRateKeyService.cs` و تست `tests/ShopCore.Tests/Features/Orders/RateKey/UserRateKeyServiceTests.cs` | "
                "در `ShopCore` کلید `readonly record struct UserRateKey(int TenantId, string RouteKey)` و سرویس جابه‌جایی بدون یتیم‌شدن کلید را بساز و با `dotnet test tests/ShopCore.Tests --filter UserRateKeyServiceTests` تأیید کن."
            ),
            failure_mode="در کلیدهای با برخورد هش بالا، هزینهٔ جست‌وجوی `Dictionary` از `O(1)` به `O(n)` تنزل پیدا می‌کند.",
            tradeoff="`readonly record struct` تغییرناپذیر برای کلید کش سبک امنیت کامل می‌دهد، در حالی که Entityهای دارای `Id` باید `class` باقی بمانند.",
        ),
    ],
    "CSJ03": [
        make_lab(
            "CSJ03-LAB-01",
            "ساخت گزارش متنی سفارش‌ها در حلقهٔ `ReceiptReportBuilder`",
            "MicroLab",
            "PerformanceBenchmark",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/StringAlloc/ReceiptReportBuilder.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از گرم‌کردن JIT برای سنجش دقیق حافظه استفاده می‌شود)",
            "در `ReceiptReportBuilder.BuildReport(600)` با اتصال `result += ...` درون حلقه، آیا حافظهٔ تخصیص‌یافته زیر `40_000` بایت می‌ماند یا به چند صد کیلوبایت می‌رسد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.StringAlloc;

public static class ReceiptReportBuilder
{
    public static (string Report, long AllocatedBytes) BuildReport(int count)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string result = "";
        for (int i = 0; i < count; i++)
            result += $"ORD-{i}|";
        return (result, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "به دلیل تغییرناپذیر بودن `string`، هر `+=` کل رشتهٔ قبلی را از نو کپی می‌کند و برای ۶۰۰ تکرار صدها کیلوبایت زبالهٔ میانی (`AllocatedBytes > 500_000`) تولید می‌شود.",
            "",
            """using System;
using System.Text;

namespace ShopCore.Api.Features.Orders.StringAlloc;

public static class ReceiptReportBuilder
{
    public static (string Report, long AllocatedBytes) BuildReport(int count)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        var sb = new StringBuilder(capacity: Math.Max(16, count * 10));
        for (int i = 0; i < count; i++)
            sb.Append("ORD-").Append(i).Append('|');
        string result = sb.ToString();
        return (result, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using ShopCore.Api.Features.Orders.StringAlloc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StringAlloc;

public sealed class CSJ03Lab01Tests
{
    [Fact]
    public void StringBuilderWithInitialCapacityEliminatesQuadraticAllocation()
    {
        _ = ReceiptReportBuilder.BuildReport(5);
        var (report, allocated) = ReceiptReportBuilder.BuildReport(600);

        Assert.StartsWith("ORD-0|ORD-1|", report);
        Assert.EndsWith("ORD-599|", report);
        Assert.True(allocated < 40_000, $"Expected low allocation (<40KB), got {allocated}");
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.StringAlloc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StringAlloc;

public sealed class CSJ03Lab01InitialTests
{
    [Fact]
    public void StringConcatenationInLoopProducesHugeQuadraticAllocation()
    {
        _ = ReceiptReportBuilder.BuildReport(5);
        var (_, allocated) = ReceiptReportBuilder.BuildReport(600);
        Assert.True(allocated > 500_000, $"Expected quadratic heap allocation >500KB, got {allocated}");
    }
}""",
            investigate_steps=[
                "تعداد تکرار را در تست اولیه موقتاً از `600` به `1200` دو برابر کن و عدد `AllocatedBytes` را ثبت کن تا ببینی حافظه به‌جای ۲ برابر، حدود ۴ برابر رشد می‌کند (`O(n^2)`).",
                "کلاس `StringBuilder` را در کد موقتاً بدون تعیین `capacity` (یعنی `new StringBuilder()`) تست کن و با مقداردهی `capacity: Math.Max(16, count * 10)` مقایسه کن تا اثر رشد آرایهٔ داخلی را ببینی.",
            ],
            modify_task=(
                "در همان `ReceiptReportBuilder.BuildReport` حلقهٔ `+=` را با `new StringBuilder(capacity: Math.Max(16, count * 10))` جایگزین کن تا تخصیص به زیر ۴۰ کیلوبایت برسد و `CSJ03Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CsvExport/InvoiceCsvExporter.cs` و تست `tests/ShopCore.Tests/Features/Orders/CsvExport/InvoiceCsvExporterTests.cs` | "
                "در `ShopCore` سازندهٔ CSV برای ۵۰۰ سطر فاکتور با `StringBuilder` ظرفیت‌گذاری‌شده بنویس و با `dotnet test tests/ShopCore.Tests --filter InvoiceCsvExporterTests` آستانهٔ مصرف زیر `40_000` بایت را تأیید کن."
            ),
        ),
        make_lab(
            "CSJ03-LAB-02",
            "تطبیق کد کوپن زیر فرهنگ‌های سیستم‌عامل در `CouponCodeMatcher`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/TurkishCulture/CouponCodeMatcher.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CouponCodeMatcher.IsFileCoupon(\"FILE\")` وقتی `CultureInfo.CurrentCulture` روی `\"tr-TR\"` باشد، خروجی `code.ToLower(CultureInfo.CurrentCulture) == \"file\"` چیست (`true` یا `false`)؟",
            """using System.Globalization;

namespace ShopCore.Api.Features.Orders.TurkishCulture;

public static class CouponCodeMatcher
{
    public static bool IsFileCoupon(string code)
    {
        return code.Trim().ToLower(CultureInfo.CurrentCulture) == "file";
    }
}""",
            "تحت فرهنگ `tr-TR` حرف بزرگ `I` به حرف کوچکِ بدون نقطه (`dotless i`) تبدیل می‌شود؛ پس مقایسه با `\"file\"` شکست خورده و خروجی نادرست `false` برمی‌گردد.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.TurkishCulture;

public static class CouponCodeMatcher
{
    public static bool IsFileCoupon(string code)
        => string.Equals(code.Trim(), "file", StringComparison.OrdinalIgnoreCase);
}""",
            """using System.Globalization;
using ShopCore.Api.Features.Orders.TurkishCulture;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TurkishCulture;

public sealed class CSJ03Lab02Tests
{
    [Fact]
    public void OrdinalIgnoreCaseSurvivesTurkishCultureWithoutAllocatingString()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("tr-TR");
            Assert.True(CouponCodeMatcher.IsFileCoupon(" FILE "));
            Assert.False(CouponCodeMatcher.IsFileCoupon("OTHER"));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}""",
            initial_tests="""using System.Globalization;
using ShopCore.Api.Features.Orders.TurkishCulture;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TurkishCulture;

public sealed class CSJ03Lab02InitialTests
{
    [Fact]
    public void ToLowerCurrentCultureBreaksTurkishIComparison()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("tr-TR");
            Assert.False(CouponCodeMatcher.IsFileCoupon("FILE"));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}""",
            investigate_steps=[
                "در کد اولیه `ToLower(CultureInfo.CurrentCulture)` را به `ToLowerInvariant()` تغییر بده؛ چرا با وجود پاس‌شدن `\"tr-TR\"` هنوز یک `string` تازه روی Heap ساخته می‌شود، در حالی که `StringComparison.OrdinalIgnoreCase` صفر بایت تخصیص می‌دهد؟",
                "رشتهٔ ورودی را موقتاً به `\"file\".ToUpper()` در فرهنگ `tr-TR` تغییر بده و با `string.Equals(..., StringComparison.OrdinalIgnoreCase)` نتیجه و مصرف حافظه را مقایسه کن.",
            ],
            modify_task=(
                "در همان `CouponCodeMatcher.IsFileCoupon` فراخوانی `ToLower(CultureInfo.CurrentCulture)` را حذف و با `string.Equals(code.Trim(), \"file\", StringComparison.OrdinalIgnoreCase)` جایگزین کن تا `CSJ03Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/HeaderMatch/ApiHeaderMatcher.cs` و تست `tests/ShopCore.Tests/Features/Orders/HeaderMatch/ApiHeaderMatcherTests.cs` | "
                "در `ShopCore` متد `ApiHeaderMatcher.IsBearerPrefix(string header)` را با `StartsWith(\"Bearer \", StringComparison.OrdinalIgnoreCase)` بنویس و با `dotnet test tests/ShopCore.Tests --filter ApiHeaderMatcherTests` تحت `tr-TR` تأیید کن."
            ),
        ),
        make_lab(
            "CSJ03-LAB-03",
            "نرمال‌سازی کد کوپن دریافتی از کلاینت در `CouponPayloadGuard`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/NrtBoundary/CouponPayloadGuard.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CouponPayloadGuard.NormalizeCode` باوجود عملگر `!` روی `payload.CouponCode!`، اگر یک Payload از JSON با مقدار `null` وارد شود هنگام `.Trim()` چه اتفاقی می‌افتد؟",
            """namespace ShopCore.Api.Features.Orders.NrtBoundary;

public sealed record CouponPayload(string? CouponCode);

public static class CouponPayloadGuard
{
    public static string NormalizeCode(CouponPayload payload)
    {
        return payload.CouponCode!.Trim().ToUpperInvariant();
    }
}""",
            "عملگر `!` فقط هشدار کامپایلر را ساکت می‌کند و در زمان اجرا با ورودی `CouponCode = null` بلافاصله `NullReferenceException` پرتاب می‌شود.",
            "",
            """namespace ShopCore.Api.Features.Orders.NrtBoundary;

public sealed record CouponPayload(string? CouponCode);

public static class CouponPayloadGuard
{
    public static string? NormalizeCode(CouponPayload? payload)
        => string.IsNullOrWhiteSpace(payload?.CouponCode)
            ? null
            : payload.CouponCode.Trim().ToUpperInvariant();
}""",
            """using ShopCore.Api.Features.Orders.NrtBoundary;
using Xunit;

namespace ShopCore.Tests.Features.Orders.NrtBoundary;

public sealed class CSJ03Lab03Tests
{
    [Fact]
    public void ExplicitNullPatternGuardHandlesMissingPayloadAndNullCode()
    {
        Assert.Equal("SAVE10", CouponPayloadGuard.NormalizeCode(new CouponPayload(" save10 ")));
        Assert.Null(CouponPayloadGuard.NormalizeCode(new CouponPayload(null)));
        Assert.Null(CouponPayloadGuard.NormalizeCode(new CouponPayload("   ")));
        Assert.Null(CouponPayloadGuard.NormalizeCode(null));
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.NrtBoundary;
using Xunit;

namespace ShopCore.Tests.Features.Orders.NrtBoundary;

public sealed class CSJ03Lab03InitialTests
{
    [Fact]
    public void NullForgivingOperatorMasksWarningAndThrowsAtRuntime()
    {
        var payload = new CouponPayload(null);
        Assert.Throws<NullReferenceException>(() => CouponPayloadGuard.NormalizeCode(payload));
    }
}""",
            investigate_steps=[
                "از `payload.CouponCode!` فقط علامت `!` را پاک کن و پروژه را بیلد بگیر؛ چه هشدار/خطای کامپایل (`CS8602`) بلافاصله ظاهر می‌شود؟",
                "موقتاً دستور `JsonSerializer.Deserialize<CouponPayload>(\"{}\")` را با مقدار غایب بنویس و ببین عملگر `!` چطور بدون هیچ چک زمان اجرا در `.Trim()` سقوط می‌کند.",
            ],
            modify_task=(
                "در همان `CouponPayloadGuard.cs` عملگر `!` را بردار، پارامتر و خروجی را `CouponPayload?` / `string?` کرده و با شرط `!string.IsNullOrWhiteSpace(payload?.CouponCode)` گارد واقعی بنویس تا `CSJ03Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/EmailSanitizer/CustomerEmailSanitizer.cs` و تست `tests/ShopCore.Tests/Features/Orders/EmailSanitizer/CustomerEmailSanitizerTests.cs` | "
                "در `ShopCore` متد `TryNormalize(string? rawEmail, out string normalized)` را بدون هیچ `!` بنویس و با `dotnet test tests/ShopCore.Tests --filter CustomerEmailSanitizerTests` ورودی `null`، خالی و معتبر را سبز کن."
            ),
        ),
    ],
    "CSJ04": [
        make_lab(
            "CSJ04-LAB-01",
            "مقایسهٔ جمع مبالغ اعشاری فاکتور در `OrderInvoiceCalculator`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/MoneyPrecision/OrderInvoiceCalculator.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderInvoiceCalculator.DoesLineTotalEqualTarget()` نتیجهٔ مقایسهٔ `(0.1d + 0.2d) == 0.3d` در .NET برابر `true` است یا `false`؟",
            """namespace ShopCore.Api.Features.Orders.MoneyPrecision;

public static class OrderInvoiceCalculator
{
    public static bool DoesLineTotalEqualTarget() => (0.1d + 0.2d) == 0.3d;
}""",
            "خروجی `false` است، زیرا `0.1d` و `0.2d` در ممیز شناور دودویی (`IEEE-754`) نمایش دقیق ندارند و جمعشان `0.30000000000000004` می‌شود.",
            "",
            """namespace ShopCore.Api.Features.Orders.MoneyPrecision;

public static class OrderInvoiceCalculator
{
    public static bool DoesLineTotalEqualTarget() => (0.1m + 0.2m) == 0.3m;
}""",
            """using ShopCore.Api.Features.Orders.MoneyPrecision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MoneyPrecision;

public sealed class CSJ04Lab01Tests
{
    [Fact]
    public void DecimalArithmeticPreservesExactBase10Equality()
    {
        Assert.True(OrderInvoiceCalculator.DoesLineTotalEqualTarget());
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.MoneyPrecision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.MoneyPrecision;

public sealed class CSJ04Lab01InitialTests
{
    [Fact]
    public void DoubleBinaryAdditionDriftsFromBase10Target()
    {
        Assert.False(OrderInvoiceCalculator.DoesLineTotalEqualTarget());
    }
}""",
            investigate_steps=[
                "در کد اولیه خروجی `(0.1d + 0.2d).ToString(\"G17\")` را با `(0.1m + 0.2m).ToString()` در Assert یا Console چاپ و مقایسه کن تا رقم سرریز `...00000004` را ببینی.",
                "در متد مبلغی مثل `decimal a = 1.005m;` تابع `Math.Round(a, 2)` (پیش‌فرض Banker's Rounding) و `Math.Round(a, 2, MidpointRounding.AwayFromZero)` را تست و خروجی دقیق هر دو را مقایسه کن.",
            ],
            modify_task=(
                "در همان `OrderInvoiceCalculator.DoesLineTotalEqualTarget()` اعداد را از نوع `decimal` (`0.1m + 0.2m == 0.3m`) بنویس تا `CSJ04Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/InvoiceSplit/InvoiceSplitEvaluator.cs` و تست `tests/ShopCore.Tests/Features/Orders/InvoiceSplit/InvoiceSplitEvaluatorTests.cs` | "
                "در `ShopCore` متد `MatchesTotal(decimal[] installments, decimal invoiceTotal)` را با `decimal` بساز و با `dotnet test tests/ShopCore.Tests --filter InvoiceSplitEvaluatorTests` برابری `0.1m + 0.2m + 0.7m == 1.0m` را سبز کن."
            ),
        ),
        make_lab(
            "CSJ04-LAB-02",
            "پارس رشتهٔ مبلغ API زیر فرهنگ سرورهای مختلف در `OrderPriceParser`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/InvariantParsing/OrderPriceParser.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPriceParser.ParseApiPrice(\"19.95\")` وقتی `CultureInfo.CurrentCulture` سرور روی `\"fr-FR\"` تنظیم شده باشد، آیا عدد `19.95m` برمی‌گردد یا خطای `FormatException` رخ می‌دهد؟",
            """using System.Globalization;

namespace ShopCore.Api.Features.Orders.InvariantParsing;

public static class OrderPriceParser
{
    public static decimal ParseApiPrice(string raw)
        => decimal.Parse(raw, CultureInfo.CurrentCulture);
}""",
            "در فرهنگ `fr-FR` جداکنندهٔ اعشار ویرگول (`,`) است نه نقطه (`.`)؛ پس `decimal.Parse(\"19.95\", CurrentCulture)` با `FormatException` شکست می‌خورد.",
            "",
            """using System.Globalization;

namespace ShopCore.Api.Features.Orders.InvariantParsing;

public static class OrderPriceParser
{
    public static bool TryParseApiPrice(string? raw, out decimal price)
        => decimal.TryParse(raw, NumberStyles.Number, CultureInfo.InvariantCulture, out price);

    public static decimal ParseApiPrice(string raw)
        => decimal.Parse(raw, NumberStyles.Number, CultureInfo.InvariantCulture);
}""",
            """using System.Globalization;
using ShopCore.Api.Features.Orders.InvariantParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.InvariantParsing;

public sealed class CSJ04Lab02Tests
{
    [Fact]
    public void InvariantCultureParsesDotDecimalUnderFrenchLocale()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("fr-FR");
            Assert.Equal(19.95m, OrderPriceParser.ParseApiPrice("19.95"));
            Assert.True(OrderPriceParser.TryParseApiPrice("19.95", out decimal parsed));
            Assert.Equal(19.95m, parsed);
            Assert.False(OrderPriceParser.TryParseApiPrice("bad", out _));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}""",
            initial_tests="""using System;
using System.Globalization;
using ShopCore.Api.Features.Orders.InvariantParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.InvariantParsing;

public sealed class CSJ04Lab02InitialTests
{
    [Fact]
    public void CurrentCultureThrowsFormatExceptionOnJsonDecimalUnderFrenchLocale()
    {
        var prev = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("fr-FR");
            Assert.Throws<FormatException>(() => OrderPriceParser.ParseApiPrice("19.95"));
        }
        finally
        {
            CultureInfo.CurrentCulture = prev;
        }
    }
}""",
            investigate_steps=[
                "در کد اولیه فرهنگ `\"fr-FR\"` را در تست موقتاً به `\"de-DE\"` و ورودی را به `\"1.500\"` تغییر بده؛ ببین سیستم چگونه بدون هیچ خطایی `1.5` را به اشتباه `1500` پارس می‌کند!",
                "حالا ورودی `\"(19.95)\"` یا `\"19,95\"` را با `NumberStyles.AllowDecimalPoint | NumberStyles.AllowLeadingSign` در `InvariantCulture` امتحان کن تا مرز رد ورودی نادرست را ببینی.",
            ],
            modify_task=(
                "در همان `OrderPriceParser` متد `ParseApiPrice` را به `CultureInfo.InvariantCulture` منتقل کن و `TryParseApiPrice` را اضافه کن تا تست `CSJ04Lab02Tests` زیر فرهنگ `fr-FR` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/UtcParser/IsoDateTimeOffsetParser.cs` و تست `tests/ShopCore.Tests/Features/Orders/UtcParser/IsoDateTimeOffsetParserTests.cs` | "
                "در `ShopCore` متد `TryParseUtc(string? raw, out DateTimeOffset utc)` را با `DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal` و `InvariantCulture` بساز و با `dotnet test tests/ShopCore.Tests --filter IsoDateTimeOffsetParserTests` زیر `fr-FR` تست کن."
            ),
        ),
        make_lab(
            "CSJ04-LAB-03",
            "کنترل ساعت انقضای سبد خرید در تست `CartExpiryService`",
            "MicroLab",
            "TechniqueVsWithout",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/TimeTesting/CartExpiryService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ نکته: نام پکیج NuGet برابر `Microsoft.Extensions.TimeProvider.Testing` اما `namespace` داخل کد تست `Microsoft.Extensions.Time.Testing` است)",
            "در `CartExpiryService.IsExpired` به جای دریافت زمان تست‌پذیر، مستقیماً `DateTimeOffset.UtcNow` خوانده می‌شود؛ با سازندهٔ بدون پارامتر فعلی آیا می‌توان تاریخ سیستم را در تست بدون انتظار واقعی ساعت به جلو برد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.TimeTesting;

public sealed class CartExpiryService
{
    public bool IsExpired(DateTimeOffset expiresAtUtc)
        => DateTimeOffset.UtcNow >= expiresAtUtc;
}""",
            "به دلیل وابستگی مستقیم به ساعت سخت‌افزاری `DateTimeOffset.UtcNow`، هیچ راهی برای پیش‌بردن قطعی زمان در تست واحد بدون `Task.Delay` واقعی وجود ندارد.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.TimeTesting;

public sealed class CartExpiryService(TimeProvider timeProvider)
{
    public bool IsExpired(DateTimeOffset expiresAtUtc)
        => timeProvider.GetUtcNow() >= expiresAtUtc;
}""",
            """using System;
using Microsoft.Extensions.Time.Testing;
using ShopCore.Api.Features.Orders.TimeTesting;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TimeTesting;

public sealed class CSJ04Lab03Tests
{
    [Fact]
    public void FakeTimeProviderAdvancesClockDeterministicallyWithoutSleep()
    {
        var fakeClock = new FakeTimeProvider(new DateTimeOffset(2026, 7, 1, 10, 0, 0, TimeSpan.Zero));
        var svc = new CartExpiryService(fakeClock);
        var expiresAt = fakeClock.GetUtcNow().AddMinutes(30);

        Assert.False(svc.IsExpired(expiresAt));
        fakeClock.Advance(TimeSpan.FromMinutes(30));
        Assert.True(svc.IsExpired(expiresAt));
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.TimeTesting;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TimeTesting;

public sealed class CSJ04Lab03InitialTests
{
    [Fact]
    public void StaticUtcNowCannotBeControlledOrFastForwardedInTests()
    {
        var svc = new CartExpiryService();
        var futureExpiry = DateTimeOffset.UtcNow.AddMinutes(30);
        Assert.False(svc.IsExpired(futureExpiry));
        Assert.Empty(typeof(CartExpiryService).GetConstructors().SelectMany(c => c.GetParameters()));
    }
}""",
            investigate_steps=[
                "در تست اولیه تاریخ `expiresAt` را موقتاً به گذشته (`AddSeconds(-1)`) و به زمان لب مرز (`AddMilliseconds(1)`) تغییر بده تا ناپایداری (`Flakiness`) وابستگی به ساعت واقعی `DateTimeOffset.UtcNow` را در اجرا ببینی.",
                "اگر سازندهٔ `(TimeProvider timeProvider)` اضافه شود اما یک مصرف‌کننده هنوز `DateTime.Now` بخواند، با `fakeClock.Advance(...)` چه چیزی تکان نمی‌خورد؟ آزمایش کن.",
            ],
            modify_task=(
                "در همان `CartExpiryService.cs`، سازندهٔ اولیه `(TimeProvider timeProvider)` را اضافه کن و `timeProvider.GetUtcNow()` را جایگزین `DateTimeOffset.UtcNow` کن تا `CSJ04Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/TokenCooldown/TokenCooldownChecker.cs` و تست `tests/ShopCore.Tests/Features/Orders/TokenCooldown/TokenCooldownCheckerTests.cs` | "
                "در `ShopCore` سرویس `TokenCooldownChecker(TimeProvider time)` برای بررسی گذشت ۲ دقیقه بساز و با `dotnet test tests/ShopCore.Tests --filter TokenCooldownCheckerTests` و `FakeTimeProvider.Advance(...)` برای `1:59` و `2:00` سبز کن."
            ),
        ),
        make_lab(
            "CSJ04-LAB-04",
            "تبدیل زمان محلی اشتراک در `SubscriptionScheduleConverter`",
            "CrisisLab",
            "BugAndFix",
            16,
            4,
            "src/ShopCore.Api/Features/Orders/DstSchedule/SubscriptionScheduleConverter.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `SubscriptionScheduleConverter.ConvertNewYorkWallClockToUtc` وقتی آفست ثابت `TimeSpan.FromHours(-5)` اعمال می‌شود، ساعت `09:00` صبح ۱۵ جولای (تابستان نیویورک) به چند UTC تبدیل می‌شود (`14` یا `13`)؟",
            """using System;

namespace ShopCore.Api.Features.Orders.DstSchedule;

public static class SubscriptionScheduleConverter
{
    public static DateTime ConvertNewYorkWallClockToUtc(DateTime wallClockLocal)
        => new DateTimeOffset(wallClockLocal, TimeSpan.FromHours(-5)).UtcDateTime;
}""",
            "در ۱۵ جولای نیویورک در DST (`UTC-4`) قرار دارد، اما با آفست ثابت `-5` خروجی ساعت `14` UTC برمی‌گردد (۱ ساعت اشتباه نسبت به `13` UTC واقعی).",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.DstSchedule;

public static class SubscriptionScheduleConverter
{
    private static readonly TimeZoneInfo NewYorkZone = TimeZoneInfo.FindSystemTimeZoneById("America/New_York");

    public static DateTime ConvertNewYorkWallClockToUtc(DateTime wallClockLocal)
        => TimeZoneInfo.ConvertTimeToUtc(
            DateTime.SpecifyKind(wallClockLocal, DateTimeKind.Unspecified),
            NewYorkZone);
}""",
            """using System;
using ShopCore.Api.Features.Orders.DstSchedule;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DstSchedule;

public sealed class CSJ04Lab04Tests
{
    [Fact]
    public void TimeZoneInfoHonorsDstShiftBetweenJanuaryAndJuly()
    {
        var winterUtc = SubscriptionScheduleConverter.ConvertNewYorkWallClockToUtc(new DateTime(2026, 1, 15, 9, 0, 0));
        var summerUtc = SubscriptionScheduleConverter.ConvertNewYorkWallClockToUtc(new DateTime(2026, 7, 15, 9, 0, 0));
        Assert.Equal(14, winterUtc.Hour);
        Assert.Equal(13, summerUtc.Hour);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.DstSchedule;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DstSchedule;

public sealed class CSJ04Lab04InitialTests
{
    [Fact]
    public void FixedOffsetDriftsByOneHourDuringSummerDst()
    {
        var summerUtc = SubscriptionScheduleConverter.ConvertNewYorkWallClockToUtc(new DateTime(2026, 7, 15, 9, 0, 0));
        Assert.Equal(14, summerUtc.Hour);
    }
}""",
            investigate_steps=[
                "در تست اولیه دو تاریخ ۱۵ ژانویه و ۱۵ جولای را هر دو به `ConvertNewYorkWallClockToUtc` بفرست؛ چرا در کد اولیه هر دو یک آفست `-5` می‌گیرند در حالی که تابستان `-4` است؟",
                "ساعت نامعتبر `new DateTime(2026, 3, 8, 2, 30, 0)` (جهش بهاری نیویورک) را به `TimeZoneInfo.FindSystemTimeZoneById(\"America/New_York\").IsInvalidTime(...)` بده و ببین بدون گارد چرا `ConvertTimeToUtc` استثنا می‌دهد.",
            ],
            modify_task=(
                "در همان `SubscriptionScheduleConverter` تبدیل را با `TimeZoneInfo.ConvertTimeToUtc` روی منطقهٔ `\"America/New_York\"` و `DateTimeKind.Unspecified` پیاده‌سازی کن تا `CSJ04Lab04Tests` هر دو فصل را درست محاسبه کند."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/BillingSchedule/BillingScheduleCalculator.cs` و تست `tests/ShopCore.Tests/Features/Orders/BillingSchedule/BillingScheduleCalculatorTests.cs` | "
                "در `ShopCore` متد `NextMonthlyBillingUtc(DateTime localWallClock, string ianaZoneId)` را با گارد `IsInvalidTime` بساز و با `dotnet test tests/ShopCore.Tests --filter BillingScheduleCalculatorTests` ساعت زمستانی و روز جهش بهار را سبز کن."
            ),
            failure_mode="دادن ساعت نامعتبر زمان جهش بهار یا مبهمِ بازگشت پاییز بدون کنترل `IsInvalidTime`/`IsAmbiguousTime` باعث `ArgumentException` می‌شود.",
            tradeoff="استفاده از شناسه‌های استاندارد IANA (`America/New_York`, `Asia/Tehran`) در .NET 10 به طور یکپارچه روی ویندوز و لینوکس کار می‌کند.",
        ),
    ],
    "CSJ05": [
        make_lab(
            "CSJ05-LAB-02",
            "رفتار نسخه‌برداری نرخ مالیات میان اسمبلی‌ها در `TaxPolicyRegistry`",
            "MicroLab",
            "ComparisonXY",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/ConstVersioning/TaxPolicyRegistry.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ از `typeof(...).GetField(...)` فقط برای خواندن ویژگی متادیتای کامپایلری فیلد استفاده شده است)",
            "در `TaxPolicyRegistry` فیلد `DefaultVatPercent` با `const int` تعریف شده است؛ اگر اسمبلی مصرف‌کننده با مقدار فعلی (`9`) کامپایل شود و بعد فقط این کتابخانه با مقدار `10` دوباره بیلد گردد، اسمبلی مصرف‌کننده چه عددی (`9` یا `10`) می‌بیند؟",
            """namespace ShopCore.Api.Features.Orders.ConstVersioning;

public static class TaxPolicyRegistry
{
    public const int DefaultVatPercent = 9;
}""",
            "`const` در زمان کامپایل مستقیماً درون IL اسمبلی‌های مصرف‌کننده کپی می‌شود (`IsLiteral == true`, `IsInitOnly == false`)؛ بنابراین اگر این کتابخانه جداگانه آپدیت شود کلاینت‌ها همچنان عدد قدیم را می‌بینند.",
            "",
            """namespace ShopCore.Api.Features.Orders.ConstVersioning;

public static class TaxPolicyRegistry
{
    public static readonly int DefaultVatPercent = 9;
}""",
            """using System.Reflection;
using ShopCore.Api.Features.Orders.ConstVersioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ConstVersioning;

public sealed class CSJ05Lab02Tests
{
    [Fact]
    public void StaticReadonlyIsInitOnlyAndResolvedAtRuntimeAcrossAssemblies()
    {
        FieldInfo field = typeof(TaxPolicyRegistry).GetField(nameof(TaxPolicyRegistry.DefaultVatPercent))!;
        Assert.False(field.IsLiteral);
        Assert.True(field.IsInitOnly);
        Assert.Equal(9, TaxPolicyRegistry.DefaultVatPercent);
    }
}""",
            initial_tests="""using System.Reflection;
using ShopCore.Api.Features.Orders.ConstVersioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ConstVersioning;

public sealed class CSJ05Lab02InitialTests
{
    [Fact]
    public void ConstFieldIsBakedAsLiteralInMetadata()
    {
        FieldInfo field = typeof(TaxPolicyRegistry).GetField(nameof(TaxPolicyRegistry.DefaultVatPercent))!;
        Assert.True(field.IsLiteral);
        Assert.False(field.IsInitOnly);
        Assert.Equal(9, TaxPolicyRegistry.DefaultVatPercent);
    }
}""",
            investigate_steps=[
                "در کد اولیه `DefaultVatPercent` را به `const decimal DefaultVatPercent = 9m;` تغییر بده و `CSJ05Lab02InitialTests` را بزن؛ ببین چرا `const decimal` با خطای تفاوت `IsLiteral`/`IsInitOnly` روبه‌رو می‌شود (`decimal` ذاتاً attribute کامپایلری است نه primitive literal).",
                "وقتی فیلد را `static readonly int` کردی، در تست خطی بنویس که بخواهد `TaxPolicyRegistry.DefaultVatPercent = 10;` مقدار را عوض کند تا خطای کامپایل محافظتی آن را مستقیم ببینی.",
            ],
            modify_task=(
                "در همان `TaxPolicyRegistry` فیلد `DefaultVatPercent` را از `const` به `static readonly` تغییر بده تا `IsInitOnly == true` و `IsLiteral == false` شده و `CSJ05Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PolicyLimits/OrderPolicyLimits.cs` و تست `tests/ShopCore.Tests/Features/Orders/PolicyLimits/OrderPolicyLimitsTests.cs` | "
                "در `ShopCore` کلاس `OrderPolicyLimits` را با دو فیلد `MaxRetryCount` (`static readonly`) و `HoursPerDay = 24` (`const`) بساز و با `dotnet test tests/ShopCore.Tests --filter OrderPolicyLimitsTests` ویژگی `IsLiteral`/`IsInitOnly` هر دو را سبز کن."
            ),
        ),
        make_lab(
            "CSJ05-LAB-03",
            "بارگذاری و بازیابی خطای مقداردهی اولیه در `CheckoutPolicyLoader`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/StaticCtorPoison/CheckoutPolicyLoader.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CheckoutPolicyLoader` اگر `LoadDefault()` درون فیلد `static readonly` استثنا بیندازد و با `try/catch` گرفته شود، آیا فراخوانی دوم `IsReady()` دوباره می‌تواند کار کند یا برای همیشه خطا می‌دهد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.StaticCtorPoison;

public static class CheckoutPolicyLoader
{
    private static readonly bool _ready = LoadDefault();

    public static bool IsReady() => _ready;

    private static bool LoadDefault()
        => throw new InvalidOperationException("ENV missing");
}""",
            "سازندهٔ استاتیک در اولین خطا کل کلاس را برای تمام عمر فرآیند (`Process`) مسموم می‌کند و در فراخوانی دوم حتی بدون رسیدن به `LoadDefault()` باز هم `TypeInitializationException` پرتاب می‌شود.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.StaticCtorPoison;

public static class CheckoutPolicyLoader
{
    public static bool TryLoad(Func<string?> envReader, out string merchantCode)
    {
        string? raw = envReader();
        if (string.IsNullOrWhiteSpace(raw))
        {
            merchantCode = "";
            return false;
        }
        merchantCode = raw.Trim();
        return true;
    }

    public static string LoadOrThrow(Func<string?> envReader)
        => TryLoad(envReader, out var code)
            ? code
            : throw new InvalidOperationException("MerchantCode missing");
}""",
            """using System;
using ShopCore.Api.Features.Orders.StaticCtorPoison;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticCtorPoison;

public sealed class CSJ05Lab03Tests
{
    [Fact]
    public void ExplicitLoaderRecoversCleanlyAfterFailedAttempt()
    {
        Assert.Throws<InvalidOperationException>(() => CheckoutPolicyLoader.LoadOrThrow(() => null));
        string loaded = CheckoutPolicyLoader.LoadOrThrow(() => "SHOP-01");
        Assert.Equal("SHOP-01", loaded);
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.StaticCtorPoison;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticCtorPoison;

public sealed class CSJ05Lab03InitialTests
{
    [Fact]
    public void StaticConstructorFailurePermanentlyPoisonsTypeAcrossAllFutureCalls()
    {
        Assert.Throws<TypeInitializationException>(() => CheckoutPolicyLoader.IsReady());
        Assert.Throws<TypeInitializationException>(() => CheckoutPolicyLoader.IsReady());
    }
}""",
            investigate_steps=[
                "در تست اولیه یک شمارندهٔ `int calls = 0;` داخل `LoadDefault()` بگذار و دو بار پشت‌سرهم `IsReady()` را درون `try/catch` صدا بزن؛ ببین چرا `calls` روی `1` ثابت می‌ماند و CLR حتی بار دوم متد را اجرا نمی‌کند.",
                "در کد اولیه فیلد `_ready` را با `static CheckoutPolicyLoader() { _ready = LoadDefault(); }` جایگزین کن تا ببینی فیلدهای `static readonly` هم دقیقاً درون سازندهٔ استاتیک پنهان یعنی `.cctor` در CLR اجرا می‌شوند.",
            ],
            modify_task=(
                "در همان `CheckoutPolicyLoader` فیلد استاتیک خطازا را حذف و متد صریح `LoadOrThrow(Func<string?> envReader)` (`Func<string?>` یعنی تابعی بدون ورودی که یک `string?` برمی‌گرداند، مثل `() => \"SHOP-01\"`) و `TryLoad` را پیاده کن تا در فراخوانی دوم بلافاصله بازیابی شده و `CSJ05Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WebhookSecret/WebhookSecretLoader.cs` و تست `tests/ShopCore.Tests/Features/Orders/WebhookSecret/WebhookSecretLoaderTests.cs` | "
                "در `ShopCore` لودر `WebhookSecretLoader` را با تزریق `Func<string?>` بساز و با `dotnet test tests/ShopCore.Tests --filter WebhookSecretLoaderTests` خطای نبود کلید و بازیابی در فراخوانی بعدی را سبز کن."
            ),
            failure_mode="در صورت وقوع خطا در سازندهٔ استاتیک یک کلاس پایه‌ای، هیچ کد `catch`کننده‌ای نمی‌تواند دوباره آن نوع را در پروسهٔ فعلی مقداردهی کند.",
            tradeoff="انتقال مقداردهی خطاپذیر از `.cctor` به متد/کارخانهٔ صریح قابلیت تست‌پذیری و بازیابی را با هزینهٔ اندک یک فراخوانی صریح فراهم می‌کند.",
        ),
        make_lab(
            "CSJ05-LAB-01",
            "حفظ یکپارچگی فهرست ارزهای مجاز در `CurrencyRegistry`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/ImmutableSet/CurrencyRegistry.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CurrencyRegistry` باوجود `public static readonly List<string> AllowedCurrencies`، اگر کدی `AllowedCurrencies.Clear()` را اجرا کند، آیا لیست کل برنامه خالی می‌شود؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.ImmutableSet;

public static class CurrencyRegistry
{
    public static readonly List<string> AllowedCurrencies = ["IRR", "USD"];

    public static bool IsSupported(string currency)
        => AllowedCurrencies.Contains(currency);
}""",
            "`readonly` فقط مانع انتساب دوباره به متغیر `AllowedCurrencies` می‌شود؛ بنابراین `AllowedCurrencies.Clear()` بدون خطا کل لیست را پاک می‌کند (`Count == 0`)!",
            "",
            """using System;
using System.Collections.Frozen;

namespace ShopCore.Api.Features.Orders.ImmutableSet;

public static class CurrencyRegistry
{
    public static readonly FrozenSet<string> AllowedCurrencies =
        new[] { "IRR", "USD" }.ToFrozenSet(StringComparer.OrdinalIgnoreCase);

    public static bool IsSupported(string currency)
        => AllowedCurrencies.Contains(currency);
}""",
            """using System.Collections.Frozen;
using ShopCore.Api.Features.Orders.ImmutableSet;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ImmutableSet;

public sealed class CSJ05Lab01Tests
{
    [Fact]
    public void FrozenSetPreventsMutationAndSupportsOrdinalIgnoreCaseLookup()
    {
        Assert.IsAssignableFrom<FrozenSet<string>>(CurrencyRegistry.AllowedCurrencies);
        Assert.True(CurrencyRegistry.IsSupported("usd"));
        Assert.False(CurrencyRegistry.IsSupported("EUR"));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.ImmutableSet;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ImmutableSet;

public sealed class CSJ05Lab01InitialTests
{
    [Fact]
    public void ReadonlyListFieldAllowsExternalClearAndWipesRegistry()
    {
        try
        {
            CurrencyRegistry.AllowedCurrencies.Clear();
            Assert.Empty(CurrencyRegistry.AllowedCurrencies);
            Assert.False(CurrencyRegistry.IsSupported("IRR"));
        }
        finally
        {
            CurrencyRegistry.AllowedCurrencies.AddRange(["IRR", "USD"]);
        }
    }
}""",
            investigate_steps=[
                "در تست اولیه `CurrencyRegistry.IsSupported(\"usd\")` را با حروف کوچک صدا بزن تا علاوه بر ضعف تغییرپذیری `.Clear()`، حساسیت به حروف کوچک در `List<string>.Contains` را هم مشاهده کنی.",
                "در کد اولیه نوع را موقتاً با `AllowedCurrencies.AsReadOnly()` تست کن و بعد لیست منبع اصلی را `.Clear()` بزن تا ببینی `AsReadOnly()` فقط نمای زنده است نه نسخهٔ مستقل.",
            ],
            modify_task=(
                "در همان `CurrencyRegistry` نوع `AllowedCurrencies` را به `FrozenSet<string>` با `StringComparer.OrdinalIgnoreCase` تغییر بده تا هرگونه تغییر بیرونی ناممکن شده و `CSJ05Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentMethods/PaymentMethodRegistry.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentMethods/PaymentMethodRegistryTests.cs` | "
                "در `ShopCore` رجیستری `PaymentMethodRegistry` را با `FrozenSet<string>` برای `[\"Card\", \"Wallet\", \"Transfer\"]` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentMethodRegistryTests` بی‌حساسیتی به حروف و تغییرناپذیری را سبز کن."
            ),
        ),
        make_lab(
            "CSJ05-LAB-04",
            "مدل تنظیمات درگاه پرداخت در `OrderCheckoutPolicy`",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            4,
            "src/ShopCore.Api/Features/Orders/RequiredInitPolicy/OrderCheckoutPolicy.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ نکته: `RequiredMemberAttribute` متادیتایی است که کامپایلر پس از افزودن `required` می‌سازد)",
            "در `OrderCheckoutPolicy` با مقدار پیش‌فرض خالی، آیا `new OrderCheckoutPolicy()` بدون مقداردهی `MerchantCode` و `MaxAmount` اجازهٔ ساخت نمونهٔ ناقص می‌دهد؟",
            """namespace ShopCore.Api.Features.Orders.RequiredInitPolicy;

public sealed class OrderCheckoutPolicy
{
    public string MerchantCode { get; set; } = "";
    public decimal MaxAmount { get; set; }
}""",
            "فراخوانی `new OrderCheckoutPolicy()` بدون هیچ هشدار کامپایلری یک پیکربندی ناقص با `MerchantCode == \"\"` و `MaxAmount == 0` می‌سازد و قابل تغییر دوباره از بیرون نیز هست (`set`).",
            "",
            """namespace ShopCore.Api.Features.Orders.RequiredInitPolicy;

public sealed class OrderCheckoutPolicy
{
    public required string MerchantCode { get; init; }
    public required decimal MaxAmount { get; init; }
}""",
            """using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.RequiredInitPolicy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RequiredInitPolicy;

public sealed class CSJ05Lab04Tests
{
    [Fact]
    public void RequiredMembersAreEnforcedAtCompileTimeAndInitOnly()
    {
        Assert.True(typeof(OrderCheckoutPolicy).IsDefined(typeof(RequiredMemberAttribute), inherit: false));
        var policy = new OrderCheckoutPolicy { MerchantCode = "SHOP-01", MaxAmount = 5000m };
        Assert.Equal("SHOP-01", policy.MerchantCode);
        Assert.Equal(5000m, policy.MaxAmount);
    }
}""",
            initial_tests="""using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.RequiredInitPolicy;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RequiredInitPolicy;

public sealed class CSJ05Lab04InitialTests
{
    [Fact]
    public void ParameterlessCreationWithoutRequiredAllowsEmptyPolicyObject()
    {
        Assert.False(typeof(OrderCheckoutPolicy).IsDefined(typeof(RequiredMemberAttribute), inherit: false));
        var incomplete = new OrderCheckoutPolicy();
        Assert.Equal("", incomplete.MerchantCode);
        Assert.Equal(0m, incomplete.MaxAmount);
    }
}""",
            investigate_steps=[
                "با تغییر دادن پراپرتی‌ها به `required` و `init`، آزمایش کن اگر خطی بنویسی `new OrderCheckoutPolicy()` کامپایلر با چه خطایی (`CS9035`) جلوی ساخت ناقص را می‌گیرد.",
                "آزمایش کن بعد از بسته شدن بلوک Object Initializer، چرا `policy.MaxAmount = 1;` با خطای `CS8852` (فقط در هنگام ساخت `init`) رد می‌شود.",
            ],
            modify_task=(
                "در همان `OrderCheckoutPolicy` هر دو پراپرتی را به `required ... { get; init; }` تبدیل کن تا هم مقداردهی اجباری در کامپایل و هم تغییرناپذیری پس از ساخت برقرار شود و `CSJ05Lab04Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/GatewayOptions/PaymentGatewayOptions.cs` و تست `tests/ShopCore.Tests/Features/Orders/GatewayOptions/PaymentGatewayOptionsTests.cs` | "
                "در `ShopCore` مدل `PaymentGatewayOptions` را با `required string ApiKey { get; init; }` و `required Uri Endpoint { get; init; }` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentGatewayOptionsTests` وجود `RequiredMemberAttribute` را سبز کن."
            ),
        ),
    ],
}
