"""PRIMM-compliant PracticalLabs for csharp-core P4 capstone (CSJ25..CSJ26)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_CSJ25_26: dict[str, list[dict]] = {
    "CSJ25": [
        make_lab(
            "CSJ25-LAB-01",
            "محاسبهٔ تخفیف پلکانی سفارش و تست مرزی با `OrderTierDiscountCalculator`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/DiscountTdd/OrderTierDiscountCalculator.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderTierDiscountCalculator.CalculateDiscount` با کد فعلی اگر مبلغ `subtotal` برابر `1000m` (`isVip = false`) یا برابر `0m` (`isVip = true`) ارسال شود، چه خروجی‌هایی برمی‌گردد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.DiscountTdd;

public static class OrderTierDiscountCalculator
{
    public static decimal CalculateDiscount(decimal subtotal, bool isVip)
    {
        decimal discount = 0m;
        if (subtotal > 1000m)
            discount += subtotal * 0.10m;
        if (isVip)
            discount += 50m;
        return discount;
    }
}""",
            "شرط `subtotal > 1000m` مرز دقیق `1000m` را شامل نمی‌شود و `0m` برمی‌گرداند؛ علاوه بر آن برای سفارش با مبلغ `0m` و `isVip = true` تخفیف `50m` بیشتر از کل مبلغ سفارش اعمال می‌شود!",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.DiscountTdd;

public static class OrderTierDiscountCalculator
{
    public static decimal CalculateDiscount(decimal subtotal, bool isVip)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(subtotal);
        if (subtotal == 0m)
            return 0m;

        decimal discount = 0m;
        if (subtotal >= 1000m)
            discount += subtotal * 0.10m;
        if (isVip)
            discount += 50m;

        return Math.Min(discount, subtotal);
    }
}""",
            """using System;
using ShopCore.Api.Features.Orders.DiscountTdd;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DiscountTdd;

public sealed class CSJ25Lab01Tests
{
    [Theory]
    [InlineData(0.0, false, 0.0)]
    [InlineData(0.0, true, 0.0)]
    [InlineData(999.99, false, 0.0)]
    [InlineData(1000.0, false, 100.0)]
    [InlineData(1000.0, true, 150.0)]
    [InlineData(30.0, true, 30.0)]
    public void TierAndVipDiscountsRespectExactBoundariesAndSubtotalCap(
        double rawSubtotal,
        bool isVip,
        double rawExpected)
    {
        decimal actual = OrderTierDiscountCalculator.CalculateDiscount((decimal)rawSubtotal, isVip);
        Assert.Equal((decimal)rawExpected, actual);
    }

    [Fact]
    public void NegativeSubtotalThrowsArgumentOutOfRange()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => OrderTierDiscountCalculator.CalculateDiscount(-1m, false));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.DiscountTdd;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DiscountTdd;

public sealed class CSJ25Lab01InitialTests
{
    [Fact]
    public void OffByOneThresholdAndUncappedVipBonusShowInitialContractDefects()
    {
        Assert.Equal(0m, OrderTierDiscountCalculator.CalculateDiscount(1000m, false));
        Assert.Equal(50m, OrderTierDiscountCalculator.CalculateDiscount(0m, true));
    }
}""",
            investigate_steps=[
                "در `CSJ25Lab01InitialTests` یک فراخوانی با ورودی `-50m` و یک فراخوانی با `subtotal = 30m` و `isVip = true` اضافه و با `dotnet test tests/ShopCore.Tests --filter CSJ25Lab01InitialTests` اجرا کن تا ببینی بدون نگهبان منفی و سقف `subtotal` چگونه تخفیف نامعتبر منفی‌کنندهٔ فاکتور برمی‌گردد.",
                "مقادیر مرزی `999.99m`، `1000m` و `1000.01m` را روی شرط `subtotal > 1000m` در برابر `subtotal >= 1000m` امتحان کن تا دقیقاً اثر خطای مرزی یکی‌کمتر (Off-by-one) را روی سطح تخفیف ببینی.",
            ],
            modify_task=(
                "در همان `OrderTierDiscountCalculator.CalculateDiscount` نگهبان `ArgumentOutOfRangeException.ThrowIfNegative(subtotal)`، شرط `subtotal >= 1000m` و سقف `Math.Min(discount, subtotal)` را اضافه کن تا تست‌های `[Theory]` و `[Fact]` در `CSJ25Lab01Tests` سبز شوند."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Shipping/ShippingFeeTierCalculator.cs` و تست `tests/ShopCore.Tests/Features/Shipping/ShippingFeeTierCalculatorTests.cs` | "
                "در `ShopCore` ماشین‌حساب هزینهٔ ارسال رایگان برای سبدهای `>= 500m` و خطا برای ورودی منفی را ابتدا به سبک TDD (Red -> Green -> Refactor) با `[Theory]`/`[InlineData]` بنویس و با `dotnet test tests/ShopCore.Tests --filter ShippingFeeTierCalculatorTests` اجرا کن."
            ),
        ),
        make_lab(
            "CSJ25-LAB-02",
            "ایزوله‌سازی وضعیت `Fake` بین نمونه‌های `OrderReceiptBook`",
            "MicroLab",
            "BugAndFix",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/FakeIsolation/OrderReceiptBook.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderReceiptBook` لیست `_entries` به شکل `static` تعریف شده است؛ اگر دو نمونهٔ جداگانه ساخته شوند و در اولی یک رسید با `Save` ثبت شود، لیست `Entries` در نمونهٔ دوم خالی است (`0`) یا دارای `1` عضو خواهد بود؟",
            """namespace ShopCore.Api.Features.Orders.FakeIsolation;

public interface IOrderReceiptBook
{
    IReadOnlyList<(long OrderId, decimal Amount)> Entries { get; }
    void Save(long orderId, decimal amount);
}

public sealed class OrderReceiptBook : IOrderReceiptBook
{
    private static readonly List<(long OrderId, decimal Amount)> _entries = [];
    public IReadOnlyList<(long OrderId, decimal Amount)> Entries => _entries;
    public void Save(long orderId, decimal amount) => _entries.Add((orderId, amount));
}""",
            "فیلد `static` در تمام نمونه‌های کلاس و همهٔ کلاس‌های تست مشترک است؛ در نتیجه ثبت داده در یک تست به تست موازی بعدی نشت کرده و تست را ناپایدار می‌کند.",
            "",
            """namespace ShopCore.Api.Features.Orders.FakeIsolation;

public interface IOrderReceiptBook
{
    IReadOnlyList<(long OrderId, decimal Amount)> Entries { get; }
    void Save(long orderId, decimal amount);
}

public sealed class OrderReceiptBook : IOrderReceiptBook
{
    private readonly List<(long OrderId, decimal Amount)> _entries = [];
    public IReadOnlyList<(long OrderId, decimal Amount)> Entries => _entries;
    public void Save(long orderId, decimal amount) => _entries.Add((orderId, amount));
}""",
            """using ShopCore.Api.Features.Orders.FakeIsolation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FakeIsolation;

public sealed class CSJ25Lab02Tests
{
    [Fact]
    public void InstanceScopedFakeDoesNotLeakAcrossIndependentTests()
    {
        var storeA = new OrderReceiptBook();
        var storeB = new OrderReceiptBook();

        storeA.Save(101, 250m);

        Assert.Single(storeA.Entries);
        Assert.Empty(storeB.Entries);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.FakeIsolation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.FakeIsolation;

public sealed class CSJ25Lab02InitialTests
{
    [Fact]
    public void StaticBackingFieldLeaksEntriesBetweenSeparateStoreInstances()
    {
        var storeA = new OrderReceiptBook();
        var storeB = new OrderReceiptBook();

        storeA.Save(101, 250m);

        Assert.Equal(storeA.Entries.Count, storeB.Entries.Count);
        Assert.NotEmpty(storeB.Entries);
    }
}""",
            investigate_steps=[
                "در تست اولیه `storeA.Save(101, 250m)` را در یک متد `[Fact]` بنویس و در `[Fact]` دوم فقط `storeB.Entries.Count` را با `Assert.Empty` چک کن تا نشت بین دو تستِ مستقل xUnit را مستقیم ببینی.",
                "در `OrderReceiptBook` یک متد `Clear()` هم بگذار و در کلاس تست موازی آزمایش کن چرا پاک‌سازی دستی به‌جای instance-scoped بودن فیلد زیر بار موازی‌سازی xUnit باز هم خطای Race می‌سازد.",
            ],
            modify_task=(
                "در همان `OrderReceiptBook` کلیدواژهٔ `static` را از `_entries` بردار تا هر نمونه یا تست `State` مجزای خود را داشته باشد و `CSJ25Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponRedemption/InMemoryCouponRedemptionFake.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponRedemption/InMemoryCouponRedemptionFakeTests.cs` | "
                "در `ShopCore` کلاس `InMemoryCouponRedemptionFake` را به‌صورت instance-scoped با `TryRedeemOnce(string code)` بساز و با `dotnet test tests/ShopCore.Tests --filter InMemoryCouponRedemptionFakeTests` ایزوله‌بودن دو تست موازی را سبز کن."
            ),
        ),
        make_lab(
            "CSJ25-LAB-03",
            "ترتیب اعتبارسنجی و فراخوانی درگاه در `OrderCheckoutCoordinator`",
            "MicroLab",
            "BugAndFix",
            14,
            3,
            "src/ShopCore.Api/Features/Orders/GatewayMocking/OrderCheckoutCoordinator.cs",
            [1],
            "فقط `.NET SDK`، پکیج‌های `Moq`، `NSubstitute` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderCheckoutCoordinator.TryCompleteCheckout` ترتیب اجرا چگونه است؟ اگر `amount = 0m` ارسال شود، آیا متد `gateway.Charge` فراخوانی می‌شود یا پیش از تماس رد می‌گردد؟",
            """namespace ShopCore.Api.Features.Orders.GatewayMocking;

public interface IExternalChargeClient
{
    bool Charge(long orderId, decimal amount);
}

public interface IOrderReceiptStore
{
    void Save(long orderId, decimal amount);
}

public sealed class OrderCheckoutCoordinator(IExternalChargeClient gateway, IOrderReceiptStore receipts)
{
    public bool TryCompleteCheckout(long orderId, decimal amount)
    {
        if (!gateway.Charge(orderId, amount)) return false;
        if (orderId <= 0 || amount <= 0m) return false;
        receipts.Save(orderId, amount);
        return true;
    }
}""",
            "چون اعتبارسنجی `amount <= 0m` بعد از `gateway.Charge` آمده، ورودی نامعتبر هم به درگاه پرداخت بیرونی درخواست شبکه می‌فرستد!",
            "",
            """namespace ShopCore.Api.Features.Orders.GatewayMocking;

public interface IExternalChargeClient
{
    bool Charge(long orderId, decimal amount);
}

public interface IOrderReceiptStore
{
    void Save(long orderId, decimal amount);
}

public sealed class OrderCheckoutCoordinator(IExternalChargeClient gateway, IOrderReceiptStore receipts)
{
    public bool TryCompleteCheckout(long orderId, decimal amount)
    {
        if (orderId <= 0 || amount <= 0m) return false;
        if (!gateway.Charge(orderId, amount)) return false;
        receipts.Save(orderId, amount);
        return true;
    }
}""",
            """using Moq;
using NSubstitute;
using ShopCore.Api.Features.Orders.GatewayMocking;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GatewayMocking;

public sealed class FakeReceiptStore : IOrderReceiptStore
{
    private readonly List<(long OrderId, decimal Amount)> _entries = [];
    public IReadOnlyList<(long OrderId, decimal Amount)> Entries => _entries;
    public void Save(long orderId, decimal amount) => _entries.Add((orderId, amount));
}

public sealed class CSJ25Lab03Tests
{
    [Fact]
    public void InvalidAmountNeverCallsGateway_VerifiedWithMoq()
    {
        var moqClient = new Mock<IExternalChargeClient>();
        var fakeStore = new FakeReceiptStore();
        var sut = new OrderCheckoutCoordinator(moqClient.Object, fakeStore);

        bool ok = sut.TryCompleteCheckout(101, 0m);

        Assert.False(ok);
        Assert.Empty(fakeStore.Entries);
        moqClient.Verify(g => g.Charge(It.IsAny<long>(), It.IsAny<decimal>()), Times.Never);
    }

    [Fact]
    public void SuccessfulChargePersistsReceiptInFake_VerifiedWithNSubstitute()
    {
        var nsubClient = Substitute.For<IExternalChargeClient>();
        nsubClient.Charge(202, 450m).Returns(true);
        var fakeStore = new FakeReceiptStore();
        var sut = new OrderCheckoutCoordinator(nsubClient, fakeStore);

        bool ok = sut.TryCompleteCheckout(202, 450m);

        Assert.True(ok);
        Assert.Single(fakeStore.Entries, e => e.OrderId == 202 && e.Amount == 450m);
        nsubClient.Received(1).Charge(202, 450m);
    }
}""",
            initial_tests="""using Moq;
using ShopCore.Api.Features.Orders.GatewayMocking;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GatewayMocking;

public sealed class NoopReceiptStore : IOrderReceiptStore
{
    public void Save(long orderId, decimal amount) { }
}

public sealed class CSJ25Lab03InitialTests
{
    [Fact]
    public void ValidationAfterGatewayCallHitsExternalGatewayWithZeroAmount()
    {
        var moqClient = new Mock<IExternalChargeClient>();
        var sut = new OrderCheckoutCoordinator(moqClient.Object, new NoopReceiptStore());

        bool ok = sut.TryCompleteCheckout(101, 0m);

        Assert.False(ok);
        moqClient.Verify(g => g.Charge(101, 0m), Times.Once);
    }
}""",
            investigate_steps=[
                "در تست اولیه `moqClient.Setup(g => g.Charge(It.IsAny<long>(), It.IsAny<decimal>())).Returns(true);` را موقتاً بگذار و مبلغ `0m` بفرست تا ببینی علاوه بر تماس اشتباه با درگاه، یک سفارش نامعتبر در `receipts.Save` نیز ثبت می‌شود.",
                "در `FakeReceiptStore` یک متد اضافه مثل `Clear()` بگذار و بررسی کن چرا در تستِ `Save` از State Verification (`Fake`) و فقط در مرزِ خروجی `IExternalChargeClient` از Mock/NSubstitute (`Verify`/`Received`) استفاده کردیم.",
            ],
            modify_task=(
                "در همان `OrderCheckoutCoordinator.TryCompleteCheckout`، گارد `if (orderId <= 0 || amount <= 0m) return false;` را پیش از فراخوانی `gateway.Charge` منتقل کن تا با `0m` هیچ تماسی با درگاه گرفته نشود و `CSJ25Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/RefundCoordinator/OrderRefundCoordinator.cs` و تست `tests/ShopCore.Tests/Features/Orders/RefundCoordinator/OrderRefundCoordinatorTests.cs` | "
                "در `ShopCore` سرویس `OrderRefundCoordinator(IPaymentRefundGateway gateway, IRefundAuditFake audit)` را بساز و با `dotnet test tests/ShopCore.Tests --filter OrderRefundCoordinatorTests` مطمئن شو مبلغ غیرمثبت هرگز درگاه را صدا نمی‌زند."
            ),
            failure_mode="فراخوانی سرویس بیرونی یا تغییر وضعیت دیتابیس پیش از اجرای اعتبارسنجی ورودی، و شکننده‌شدن تست‌ها به‌خاطر Mock کردن کلاس‌های کمکی داخلی.",
            tradeoff="ترکیب `Fake` برای وضعیت درونی (`State Verification`) و `Mock`/`NSubstitute` فقط روی مرزهای I/O بیرونی، تست‌ها را هم سریع و هم مقاوم نگه می‌دارد.",
        ),
    ],
    "CSJ26": [
        make_lab(
            "CSJ26-LAB-01",
            "یافتن دو قلم مکمل در `OrderPairFinder` (`TwoSum` تک‌پاسه)",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/TwoSumLookup/OrderPairFinder.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPairFinder.TryFindTwoSum` کل آرایه پیش از حلقه درون دیکشنری `seen` ریخته می‌شود؛ برای آرایهٔ `[3, 7]` و `target = 6` متد چه خروجی (`first` و `second`) برمی‌گرداند؟",
            """namespace ShopCore.Api.Features.Orders.TwoSumLookup;

public static class OrderPairFinder
{
    public static bool TryFindTwoSum(int[] amounts, int target, out int first, out int second)
    {
        var seen = new Dictionary<int, int>();
        for (int i = 0; i < amounts.Length; i++)
            seen[amounts[i]] = i;

        for (int i = 0; i < amounts.Length; i++)
        {
            int need = target - amounts[i];
            if (seen.TryGetValue(need, out int matchIndex))
            {
                first = i;
                second = matchIndex;
                return true;
            }
        }

        first = -1;
        second = -1;
        return false;
    }
}""",
            "وقتی تمام اعضا قبل از جست‌وجو در دیکشنری ثبت شوند و شرط `matchIndex != i` هم نباشد، عنصر `3` در خانهٔ `0` با خودش جفت می‌شود و خروجی غلط `(0, 0)` برمی‌گردد!",
            "",
            """namespace ShopCore.Api.Features.Orders.TwoSumLookup;

public static class OrderPairFinder
{
    public static bool TryFindTwoSum(int[] amounts, int target, out int first, out int second)
    {
        ArgumentNullException.ThrowIfNull(amounts);
        var seen = new Dictionary<int, int>();
        for (int i = 0; i < amounts.Length; i++)
        {
            int need = target - amounts[i];
            if (seen.TryGetValue(need, out first))
            {
                second = i;
                return true;
            }
            seen.TryAdd(amounts[i], i);
        }

        first = -1;
        second = -1;
        return false;
    }
}""",
            """using ShopCore.Api.Features.Orders.TwoSumLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TwoSumLookup;

public sealed class CSJ26Lab01Tests
{
    [Fact]
    public void SinglePassLookupHandlesDuplicatesWithoutSelfPairing()
    {
        Assert.False(OrderPairFinder.TryFindTwoSum([3, 7], 6, out _, out _));

        Assert.True(OrderPairFinder.TryFindTwoSum([3, 3, 7], 6, out int a, out int b));
        Assert.Equal((0, 1), (a, b));
        Assert.False(OrderPairFinder.TryFindTwoSum([5], 10, out _, out _));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.TwoSumLookup;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TwoSumLookup;

public sealed class CSJ26Lab01InitialTests
{
    [Fact]
    public void PrePopulatedDictionaryPairsElementWithItselfOnHalfTarget()
    {
        bool found = OrderPairFinder.TryFindTwoSum([3, 7], 6, out int a, out int b);
        Assert.True(found);
        Assert.Equal((0, 0), (a, b));
    }
}""",
            investigate_steps=[
                "در تست اولیه آرایهٔ `[3, 3, 7]` و `target = 6` را بده و ببین در حلقهٔ پیش‌پرکنندهٔ کد اولیه چه اندیس‌هایی (`(0, 1)` یا `(1, 1)`) برمی‌گردد (`seen[3] = 1` روی اندیس `0` بازنویسی شده!).",
                "در کد اولیه پیش از حلقه شرط `if (amounts == null)` نیست؛ با ارسال `null` در تست خطای پیش‌شرط را پیش و پس از افزودن گارد مقایسه کن.",
            ],
            modify_task=(
                "در همان `OrderPairFinder.TryFindTwoSum` پیش‌پرکردن دیکشنری را حذف کن، پیش از `seen.TryAdd(amounts[i], i)` دنبال `target - amounts[i]` بگرد و گارد `ArgumentNullException.ThrowIfNull(amounts)` را بیفزا تا `CSJ26Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponMatch/CouponComplementFinder.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponMatch/CouponComplementFinderTests.cs` | "
                "در `ShopCore` متد `TryFindComplementPair(int[] couponValues, int orderTotal, out int i, out int j)` را در زمان `O(n)` بساز و با `dotnet test tests/ShopCore.Tests --filter CouponComplementFinderTests` حالات `[20, 20]` و آرایهٔ خالی را سبز کن."
            ),
        ),
        make_lab(
            "CSJ26-LAB-02",
            "تطبیق براکت‌های باز و بسته با پشته در `BracketBalanceChecker`",
            "MicroLab",
            "BugAndFix",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/BracketStack/BracketBalanceChecker.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `BracketBalanceChecker.IsBalanced` حلقهٔ `foreach` پرانتزهای بسته را چک می‌کند؛ اگر ورودی `\"((\"` (بدون پرانتز بسته) باشد، خط `return true;` در پایان متد چه خروجی برمی‌گرداند؟",
            """namespace ShopCore.Api.Features.Orders.BracketStack;

public static class BracketBalanceChecker
{
    public static bool IsBalanced(string expression)
    {
        var stack = new Stack<char>();
        foreach (char ch in expression)
        {
            if (ch is '(' or '[' or '{')
            {
                stack.Push(ch);
            }
            else if (ch is ')' or ']' or '}')
            {
                if (stack.Count == 0) return false;
                char open = stack.Pop();
                if ((open, ch) is not (('(', ')') or ('[', ']') or ('{', '}'))) return false;
            }
        }
        return true;
    }
}""",
            "فراموش‌کردن بررسی `stack.Count == 0` در انتهای متد باعث می‌شود عبارت‌های بازمانده مثل `\"((\"` یا `\"({}\"` به‌اشتباه `true` برگردانند!",
            "",
            """namespace ShopCore.Api.Features.Orders.BracketStack;

public static class BracketBalanceChecker
{
    public static bool IsBalanced(string expression)
    {
        ArgumentNullException.ThrowIfNull(expression);
        var stack = new Stack<char>();
        foreach (char ch in expression)
        {
            if (ch is '(' or '[' or '{')
            {
                stack.Push(ch);
            }
            else if (ch is ')' or ']' or '}')
            {
                if (stack.Count == 0) return false;
                char open = stack.Pop();
                if ((open, ch) is not (('(', ')') or ('[', ']') or ('{', '}'))) return false;
            }
        }
        return stack.Count == 0;
    }
}""",
            """using ShopCore.Api.Features.Orders.BracketStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BracketStack;

public sealed class CSJ26Lab02Tests
{
    [Theory]
    [InlineData("({[]})", true)]
    [InlineData("((", false)]
    [InlineData("([)]", false)]
    [InlineData(")", false)]
    [InlineData("", true)]
    public void StackBalanceRejectsUnclosedOrMismatchedBrackets(string expr, bool expected)
    {
        Assert.Equal(expected, BracketBalanceChecker.IsBalanced(expr));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.BracketStack;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BracketStack;

public sealed class CSJ26Lab02InitialTests
{
    [Fact]
    public void MissingEmptyStackCheckWronglyAcceptsUnclosedOpeningBrackets()
    {
        Assert.True(BracketBalanceChecker.IsBalanced("(("));
    }
}""",
            investigate_steps=[
                "در تست اولیه با تغییر ورودی به `\"([)]\"` بررسی کن کدام خط از کد (`(open, ch) is not ...`) جلوی تداخل ترتیب را می‌گیرد، اما با `\"((()\"` از آنجا عبور می‌کند.",
                "در کد اولیه شرط `if (stack.Count == 0) return false;` را موقتاً بردار و ورودی `\")\"` را بده تا `InvalidOperationException: Stack empty` را مستقیم ببینی.",
            ],
            modify_task=(
                "در همان `BracketBalanceChecker.IsBalanced` خط بازگشت نهایی را از `return true;` به `return stack.Count == 0;` تغییر بده و `ArgumentNullException.ThrowIfNull(expression)` را اضافه کن تا `CSJ26Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/FormulaValidator/DiscountFormulaValidator.cs` و تست `tests/ShopCore.Tests/Features/Orders/FormulaValidator/DiscountFormulaValidatorTests.cs` | "
                "در `ShopCore` متد `AreQuotesAndParensBalanced(string formula)` را با `Stack<char>` (همراه با نادیده‌گرفتن داخل کوتیشن دوتایی `\"...\"`) بساز و با `dotnet test tests/ShopCore.Tests --filter DiscountFormulaValidatorTests` سبز کن."
            ),
        ),
        make_lab(
            "CSJ26-LAB-03",
            "خروج سفارش‌های فوری بر اساس درجهٔ اولویت در `UrgentOrderDispatcher`",
            "MicroLab",
            "ComparisonXY",
            14,
            3,
            "src/ShopCore.Api/Features/Orders/PriorityDispatch/UrgentOrderDispatcher.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `UrgentOrderDispatcher.DrainTopUrgent` صف با `Queue<string>` ساخته شده است؛ با ورودی `[(\"ORD-Low\", 5), (\"ORD-Vip\", 1), (\"ORD-Med\", 2)]` و `take = 2` خروجی شامل کدام کدهای سفارش می‌شود؟",
            """namespace ShopCore.Api.Features.Orders.PriorityDispatch;

public static class UrgentOrderDispatcher
{
    public static List<string> DrainTopUrgent(IEnumerable<(string Code, int Priority)> items, int take)
    {
        var queue = new Queue<string>();
        foreach (var (code, _) in items)
            queue.Enqueue(code);

        var result = new List<string>(take);
        while (result.Count < take && queue.TryDequeue(out string? next))
            result.Add(next);
        return result;
    }
}""",
            "صف معمولی `Queue<T>` فقط ترتیب ورود (`FIFO`) را نگه می‌دارد و به `Priority` توجهی ندارد (`ORD-Low` پیش از `ORD-Vip` خارج می‌شود)!",
            "",
            """namespace ShopCore.Api.Features.Orders.PriorityDispatch;

public static class UrgentOrderDispatcher
{
    public static List<string> DrainTopUrgent(IEnumerable<(string Code, int Priority)> items, int take)
    {
        ArgumentNullException.ThrowIfNull(items);
        if (take <= 0) return [];

        var pq = new PriorityQueue<string, int>();
        foreach (var (code, priority) in items)
            pq.Enqueue(code, priority);

        var result = new List<string>(take);
        while (result.Count < take && pq.TryDequeue(out string? next, out _))
            result.Add(next);
        return result;
    }
}""",
            """using ShopCore.Api.Features.Orders.PriorityDispatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PriorityDispatch;

public sealed class CSJ26Lab03Tests
{
    [Fact]
    public void PriorityQueueDrainsLowestNumericPriorityFirstInMinHeapOrder()
    {
        var topTwo = UrgentOrderDispatcher.DrainTopUrgent(
            [("ORD-Low", 5), ("ORD-Vip", 1), ("ORD-Med", 2)],
            2);

        Assert.Equal(["ORD-Vip", "ORD-Med"], topTwo);
        Assert.Empty(UrgentOrderDispatcher.DrainTopUrgent([("A", 1)], 0));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.PriorityDispatch;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PriorityDispatch;

public sealed class CSJ26Lab03InitialTests
{
    [Fact]
    public void FifoQueueIgnoresNumericPriorityAndReturnsArrivalOrder()
    {
        var topTwo = UrgentOrderDispatcher.DrainTopUrgent(
            [("ORD-Low", 5), ("ORD-Vip", 1), ("ORD-Med", 2)],
            2);

        Assert.Equal(["ORD-Low", "ORD-Vip"], topTwo);
    }
}""",
            investigate_steps=[
                "در کد اولیه ترتیب ورودی لیست را به صورت صعودی بر حسب اولویت (`VIP=1` بعد `Med=2`) بده؛ چرا `Queue<string>` فقط زمانی درست کار می‌کند که داده از قبل مرتب باشد؟",
                "اگر در ساخت `PriorityQueue<string, int>` بخواهی بیشترین عدد اولویت (مثلاً `10` قبل از `1`) اول خارج شود، یک `Comparer<int>.Create((a, b) => b.CompareTo(a))` را روی یک تست نمونه امتحان کن.",
            ],
            modify_task=(
                "در همان `UrgentOrderDispatcher.DrainTopUrgent` صف FIFO را به `PriorityQueue<string, int>` تبدیل کن و حالت `take <= 0` را ایمن کن تا `CSJ26Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/HighValueQueue/HighValueOrderDispatcher.cs` و تست `tests/ShopCore.Tests/Features/Orders/HighValueQueue/HighValueOrderDispatcherTests.cs` | "
                "در `ShopCore` متد `DrainHighestAmounts` را با `PriorityQueue<string, decimal>` و Comparer نزولی بساز و با `dotnet test tests/ShopCore.Tests --filter HighValueOrderDispatcherTests` سبز کن."
            ),
        ),
        make_lab(
            "CSJ26-LAB-04",
            "افزودن ممیزی محاسبهٔ تخفیف بدون تغییر کد اصلی در `AuditDiscountDecorator`",
            "MicroLab",
            "TechniqueVsWithout",
            15,
            4,
            "src/ShopCore.Api/Features/Orders/PricingDecorator/AuditDiscountDecorator.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `DiscountCalculatorBuilder.BuildVipWithAudit` کلاس `VipDiscountCalculator` بدون لایهٔ پوششی برگردانده شده است؛ پس از فراخوانی `Compute` با مبلغ `200m` لیست `auditLog` چند عضو دارد (`0` یا `2`)؟",
            """namespace ShopCore.Api.Features.Orders.PricingDecorator;

public interface IDiscountCalculator
{
    decimal Compute(decimal amount);
}

public sealed class VipDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.80m;
}

public sealed class StandardDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.95m;
}

public static class DiscountCalculatorBuilder
{
    public static IDiscountCalculator BuildVipWithAudit(List<string> auditLog)
        => new VipDiscountCalculator();
}""",
            "چون `VipDiscountCalculator` با یک `Decorator` پوشانده نشده است، هیچ ردپای ممیزی در `auditLog` ثبت نمی‌شود؛ اگر هم ثبت لاگ را مستقیماً در خود `VipDiscountCalculator` بگذاری، اصل `SRP` شکسته می‌شود و باید در تمام ماشین‌حساب‌ها تکرارش کنی.",
            "",
            """namespace ShopCore.Api.Features.Orders.PricingDecorator;

public interface IDiscountCalculator
{
    decimal Compute(decimal amount);
}

public sealed class VipDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.80m;
}

public sealed class StandardDiscountCalculator : IDiscountCalculator
{
    public decimal Compute(decimal amount) => amount * 0.95m;
}

public sealed class AuditDiscountDecorator(IDiscountCalculator inner, List<string> auditLog, string tag) : IDiscountCalculator
{
    public decimal Compute(decimal amount)
    {
        auditLog.Add($"Begin:{tag}");
        decimal total = inner.Compute(amount);
        auditLog.Add($"End:{tag}={total:0.##}");
        return total;
    }
}

public static class DiscountCalculatorBuilder
{
    public static IDiscountCalculator BuildVipWithAudit(List<string> auditLog)
        => new AuditDiscountDecorator(new VipDiscountCalculator(), auditLog, "VIP");
}""",
            """using ShopCore.Api.Features.Orders.PricingDecorator;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PricingDecorator;

public sealed class CSJ26Lab04Tests
{
    [Fact]
    public void DecoratorLogsBeforeAndAfterWithoutModifyingInnerStrategy()
    {
        var audit = new List<string>();
        IDiscountCalculator calc = DiscountCalculatorBuilder.BuildVipWithAudit(audit);

        decimal total = calc.Compute(200m);

        Assert.Equal(160m, total);
        Assert.Equal(["Begin:VIP", "End:VIP=160"], audit);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.PricingDecorator;
using Xunit;

namespace ShopCore.Tests.Features.Orders.PricingDecorator;

public sealed class CSJ26Lab04InitialTests
{
    [Fact]
    public void UnwrappedCalculatorProducesZeroAuditTrail()
    {
        var audit = new List<string>();
        IDiscountCalculator calc = DiscountCalculatorBuilder.BuildVipWithAudit(audit);

        decimal total = calc.Compute(200m);

        Assert.Equal(160m, total);
        Assert.Empty(audit);
    }
}""",
            investigate_steps=[
                "در کد اولیه فرض کن علاوه بر `VipDiscountCalculator` و `StandardDiscountCalculator`، سه نوع تخفیف جدید هم با ثبت لاگ بخواهیم؛ اگر با زیرکلاس ارث‌بری (`class AuditedVip : VipDiscountCalculator`) پیاده کنی چند کلاس تکراری باید بسازی؟ یک زیرکلاس نمونه آزمایش کن.",
                "در کد اولیه `StandardDiscountCalculator` هم قرار دارد؛ وقتی دکوراتور را فقط وابسته به اینترفیس `IDiscountCalculator` بسازی، روی هر پیاده‌سازی بدون تغییر هیچ خطی از آن‌ها سوار می‌شود.",
            ],
            modify_task=(
                "در همان فایل `AuditDiscountDecorator.cs` کلاس `AuditDiscountDecorator(IDiscountCalculator inner, List<string> auditLog, string tag) : IDiscountCalculator` را بساز و در `DiscountCalculatorBuilder.BuildVipWithAudit` آن را روی `VipDiscountCalculator` بپیچ تا `CSJ26Lab04Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/FloorDecorator/FloorPriceDiscountDecorator.cs` و تست `tests/ShopCore.Tests/Features/Orders/FloorDecorator/FloorPriceDiscountDecoratorTests.cs` | "
                "در `ShopCore` دکوراتور `FloorPriceDiscountDecorator(IDiscountCalculator inner, decimal minFloor)` را بساز و با `dotnet test tests/ShopCore.Tests --filter FloorPriceDiscountDecoratorTests` ترکیب روی `AuditDiscountDecorator` را سبز کن."
            ),
        ),
        make_lab(
            "CSJ26-LAB-05",
            "مسیر دستور تخفیف سفارش در `MediatR` و `OrderPricingMediator`",
            "CrisisLab",
            "ComparisonXY",
            26,
            5,
            "src/ShopCore.Api/Features/Orders/Patterns/OrderPricingMediator.cs",
            [1],
            "فقط `.NET SDK`، پکیج‌های `MediatR` (`12.*`)، `Microsoft.Extensions.DependencyInjection` و `xunit` (بدون Docker و دیتابیس)",
            "در `CalculateOrderTotalHandler.Handle` شرط `request.Tier == \"VIP\"` به حروف بزرگ و کوچک حساس است؛ اگر دستور `CalculateOrderTotalCommand` با مقدار `\"vip\"` و مبلغ `200m` ارسال شود خروجی چند است (`160m` یا `190m`)؟",
            """using MediatR;

namespace ShopCore.Api.Features.Orders.Patterns;

public sealed record CalculateOrderTotalCommand(string Tier, decimal Amount) : IRequest<decimal>;

public sealed class CalculateOrderTotalHandler : IRequestHandler<CalculateOrderTotalCommand, decimal>
{
    public Task<decimal> Handle(CalculateOrderTotalCommand request, CancellationToken cancellationToken)
    {
        decimal total = request.Tier == "VIP" ? request.Amount * 0.80m : request.Amount * 0.95m;
        return Task.FromResult(total);
    }
}""",
            "شرط مستقیم `request.Tier == \"VIP\"` هم حساس به حروف بزرگ/کوچک است (`\"vip\"` تخفیف معمولی `0.95m` می‌گیرد -> `190m`) و هم منطق انتخاب استراتژی را درون هندلر قفل کرده و قابل توسعه نیست.",
            "",
            """using MediatR;

namespace ShopCore.Api.Features.Orders.Patterns;

public interface IPricingRule
{
    decimal Compute(decimal amount);
}

public sealed class VipPricingRule : IPricingRule
{
    public decimal Compute(decimal amount) => amount * 0.80m;
}

public sealed class StandardPricingRule : IPricingRule
{
    public decimal Compute(decimal amount) => amount * 0.95m;
}

public sealed class DiscountCalculatorFactory
{
    public IPricingRule Create(string tier)
        => string.Equals(tier, "VIP", StringComparison.OrdinalIgnoreCase)
            ? new VipPricingRule()
            : new StandardPricingRule();
}

public sealed record CalculateOrderTotalCommand(string Tier, decimal Amount) : IRequest<decimal>;

public sealed class CalculateOrderTotalHandler(DiscountCalculatorFactory factory) : IRequestHandler<CalculateOrderTotalCommand, decimal>
{
    public Task<decimal> Handle(CalculateOrderTotalCommand request, CancellationToken cancellationToken)
        => Task.FromResult(factory.Create(request.Tier).Compute(request.Amount));
}""",
            """using MediatR;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ26Lab05Tests
{
    [Fact]
    public async Task MediatorDispatchesFactoryStrategyCaseInsensitively()
    {
        var services = new ServiceCollection();
        services.AddSingleton<DiscountCalculatorFactory>();
        services.AddMediatR(cfg => cfg.RegisterServicesFromAssemblyContaining<CalculateOrderTotalHandler>());

        await using var sp = services.BuildServiceProvider();
        var mediator = sp.GetRequiredService<IMediator>();

        decimal vipLower = await mediator.Send(new CalculateOrderTotalCommand("vip", 200m));
        decimal stdTotal = await mediator.Send(new CalculateOrderTotalCommand("Std", 100m));

        Assert.Equal(160m, vipLower);
        Assert.Equal(95m, stdTotal);
    }
}""",
            initial_tests="""using MediatR;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ26Lab05InitialTests
{
    [Fact]
    public async Task HardcodedCaseSensitiveHandlerMissesLowercaseVipTier()
    {
        var services = new ServiceCollection();
        services.AddMediatR(cfg => cfg.RegisterServicesFromAssemblyContaining<CalculateOrderTotalHandler>());

        await using var sp = services.BuildServiceProvider();
        var mediator = sp.GetRequiredService<IMediator>();

        decimal result = await mediator.Send(new CalculateOrderTotalCommand("vip", 200m));

        Assert.Equal(190m, result);
    }
}""",
            investigate_steps=[
                "در تست اولیه مبلغ و Tier را تغییر بده و ببین با نبودن ثبت یک وابستگیِ سازنده در `ServiceCollection`، هنگام فراخوانی `mediator.Send(...)` چه استثنای `InvalidOperationException` از سمت DI رخ می‌دهد.",
                "در کنار تست `IMediator` یک متد استاتیک مستقیمِ دوخطی برای همان فرمول بنویس و تعداد کلاس‌ها و تزریق‌های `MediatR` را با آن بشمار تا مرز واقعی نیاز به CQRS/Pipeline را لمس کنی.",
            ],
            modify_task=(
                "در همان `OrderPricingMediator.cs` کلاس `DiscountCalculatorFactory` و استراتژی‌های `VipPricingRule`/`StandardPricingRule` را با `StringComparison.OrdinalIgnoreCase` بساز و به سازندهٔ `CalculateOrderTotalHandler` تزریق کن تا `CSJ26Lab05Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/MediatorBehavior/OrderAmountValidationBehavior.cs` و تست `tests/ShopCore.Tests/Features/Orders/MediatorBehavior/OrderAmountValidationBehaviorTests.cs` | "
                "در `ShopCore` یک `IPipelineBehavior<CalculateOrderTotalCommand, decimal>` برای رد مبلغ منفی با `ArgumentOutOfRangeException` بساز و با `dotnet test tests/ShopCore.Tests --filter OrderAmountValidationBehaviorTests` روی `IMediator` سبز کن."
            ),
            failure_mode="تزریق `MediatR` برای فراخوانی‌های ساده بدون نیاز به Behavior مشترک، یا ثبت نکردن وابستگی‌های Handler در DI.",
            tradeoff="استفاده از `Factory` در کنار `MediatR` هندلر را از جزئیات ساخت استراتژی جدا کرده و قابلیت افزودن Behavior سراسری را بدون دست‌زدن به کد دامنه می‌دهد.",
        ),
    ],
}
