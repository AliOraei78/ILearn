"""Upgraded single-concept PRIMM labs for CSJ19..CSJ24 (Phase 3..4)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_CSJ19_24: dict[str, list[dict]] = {
    "CSJ19": [
        make_lab(
            "CSJ19-LAB-01",
            "آزادسازی منبع `using` درون متد ناهمگام `OrderPayloadLoader`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/AsyncElision/OrderPayloadLoader.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPayloadLoader.LoadPayloadAsync` بلوک `using (res)` مستقیماً `return res.ReadAsync();` را بدون `await` برمی‌گرداند؛ چه خطایی درون `ReadAsync()` پس از `Task.Delay(15)` رخ می‌دهد؟",
            """using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncElision;

public sealed class TrackableStreamResource : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task<string> ReadAsync()
    {
        await Task.Delay(15);
        ObjectDisposedException.ThrowIf(Disposed, this);
        return "ORDER-PAYLOAD";
    }

    public void Dispose() => Disposed = true;
}

public static class OrderPayloadLoader
{
    public static Task<string> LoadPayloadAsync(TrackableStreamResource res)
    {
        using (res)
        {
            return res.ReadAsync();
        }
    }
}""",
            "بدون `async`/`await`، دستور `using` همان لحظهٔ برگشتِ `Task` ناتمام اجرا می‌شود و منبع پیش از اتمام `Task.Delay(15)` بسته شده و `ObjectDisposedException` پرتاب می‌شود.",
            "",
            """using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncElision;

public sealed class TrackableStreamResource : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task<string> ReadAsync()
    {
        await Task.Delay(15);
        ObjectDisposedException.ThrowIf(Disposed, this);
        return "ORDER-PAYLOAD";
    }

    public void Dispose() => Disposed = true;
}

public static class OrderPayloadLoader
{
    public static async Task<string> LoadPayloadAsync(TrackableStreamResource res)
    {
        using (res)
        {
            return await res.ReadAsync();
        }
    }
}""",
            """using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncElision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncElision;

public sealed class CSJ19Lab01Tests
{
    [Fact]
    public async Task AwaitingInsideUsingKeepsResourceOpenUntilReadCompletes()
    {
        var res = new TrackableStreamResource();
        string payload = await OrderPayloadLoader.LoadPayloadAsync(res);

        Assert.Equal("ORDER-PAYLOAD", payload);
        Assert.True(res.Disposed);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncElision;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncElision;

public sealed class CSJ19Lab01InitialTests
{
    [Fact]
    public async Task ElidingAwaitInsideUsingDisposesResourcePrematurely()
    {
        var res = new TrackableStreamResource();
        await Assert.ThrowsAsync<ObjectDisposedException>(() => OrderPayloadLoader.LoadPayloadAsync(res));
        Assert.True(res.Disposed);
    }
}""",
            investigate_steps=[
                "در کد اولیه به‌جای بلوک `using` یک `try { return res.ReadAsync(); } catch { ... }` بگذار و `CSJ19Lab01InitialTests` را بزن تا ببینی حتی `catch` هم بدون `await` استثنای ناهمگام را نمی‌گیرد.",
                "در مقابل، خط `using` را موقتاً بردار و ببین تنها زمانی که هیچ `using`، `try/catch` یا `AsyncLocal` دور فراخوانی آخر نباشد می‌توان `async`/`await` را حذف کرد.",
            ],
            modify_task=(
                "در همان `OrderPayloadLoader.LoadPayloadAsync` امضا را `async Task<string>` کن و از `return await res.ReadAsync();` داخل `using` استفاده کن تا `CSJ19Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ReceiptRead/PaymentReceiptReader.cs` و تست `tests/ShopCore.Tests/Features/Orders/ReceiptRead/PaymentReceiptReaderTests.cs` | "
                "در `ShopCore` سرویس `ReadSafelyAsync(TrackableStreamResource res)` را با `using` و `await` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentReceiptReaderTests` بازماندن منبع تا اتمام خواندن را سبز کن."
            ),
        ),
        make_lab(
            "CSJ19-LAB-02",
            "مسیر خواندن از کش و I/O ناهمگام در `OrderStatusService`",
            "CrisisLab",
            "ComparisonXY",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/TrueAsync/OrderStatusService.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderStatusService.FetchStatusAsync` با `cacheHit = true` کد فعلی کل کار را درون `Task.Run` اجرا می‌کند؛ آیا `Task` برگشتی بلافاصله به شکل همگام تکمیل شده است یا روی ThreadPool صف می‌بندد؟",
            """using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.TrueAsync;

public static class OrderStatusService
{
    public static Task<string> FetchStatusAsync(bool cacheHit, CancellationToken ct)
        => Task.Run(() =>
        {
            Thread.Sleep(15);
            return cacheHit ? "CACHED-FAST-PATH" : "IO-COMPLETED";
        }, ct);
}""",
            "`Task.Run` همیشه کار را به ThreadPool می‌سپارد و تردِ دیگری را با `Thread.Sleep` قفل می‌کند؛ بنابراین حتی در `cacheHit == true` هم `IsCompletedSuccessfully` در لحظهٔ بازگشت `false` است.",
            "",
            """using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.TrueAsync;

public static class OrderStatusService
{
    public static async Task<string> FetchStatusAsync(bool cacheHit, CancellationToken ct)
    {
        if (cacheHit)
            return "CACHED-FAST-PATH";

        await Task.Delay(10, ct);
        return "IO-COMPLETED";
    }
}""",
            """using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.TrueAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TrueAsync;

public sealed class CSJ19Lab02Tests
{
    [Fact]
    public async Task TrueAsyncCompletesSynchronouslyOnCacheHitAndYieldsThreadOnIo()
    {
        Task<string> fastTask = OrderStatusService.FetchStatusAsync(cacheHit: true, CancellationToken.None);
        Assert.True(fastTask.IsCompletedSuccessfully);
        Assert.Equal("CACHED-FAST-PATH", await fastTask);

        string ioRes = await OrderStatusService.FetchStatusAsync(cacheHit: false, CancellationToken.None);
        Assert.Equal("IO-COMPLETED", ioRes);
    }
}""",
            initial_tests="""using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.TrueAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.TrueAsync;

public sealed class CSJ19Lab02InitialTests
{
    [Fact]
    public async Task PseudoAsyncTaskRunFailsSyncFastPathAndBlocksWorkerThread()
    {
        Task<string> fastTask = OrderStatusService.FetchStatusAsync(cacheHit: true, CancellationToken.None);
        Assert.False(fastTask.IsCompletedSuccessfully);
        Assert.Equal("CACHED-FAST-PATH", await fastTask);
    }
}""",
            investigate_steps=[
                "در کد اولیه با استفاده از `Environment.CurrentManagedThreadId` پیش و پس از `Task.Run` چاپ بگیر تا ببینی `Task.Run(() => Thread.Sleep(...))` کار را به یک تردِ دیگر از ThreadPool می‌اندازد و آن ترد را معطل می‌کند.",
                "در تست اولیه مقدار `Thread.Sleep(15)` را با `await Task.Delay(15, ct)` روی `Task.Run(async () => ...)` مقایسه کن و ببین برای شاخهٔ `cacheHit == true` چرا هرگونه `Task.Run` اضافه است.",
            ],
            modify_task=(
                "در همان `OrderStatusService.FetchStatusAsync`، `Task.Run` را حذف کرده و مسیر `cacheHit` را با `return` مستقیم (`Fast-Path`) و مسیر I/O را با `await Task.Delay` پیاده کن تا `CSJ19Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PriceCache/ProductPriceLookup.cs` و تست `tests/ShopCore.Tests/Features/Orders/PriceCache/ProductPriceLookupTests.cs` | "
                "در `ShopCore` سرویس `LookupAsync(bool fromMemoryCache, CancellationToken ct)` را بدون `Task.Run` بساز و با `dotnet test tests/ShopCore.Tests --filter ProductPriceLookupTests` تکمیل همگام (`IsCompletedSuccessfully`) روی Cache Hit را سبز کن."
            ),
            failure_mode="ایجاد `Pseudo-Async` روی درایورهای همگام در ترافیک بالا باعث اتمام سریع ThreadPool می‌شود.",
            tradeoff="`async` واقعی در Cache Hit حتی ماشین وضعیت را معلق نمی‌کند و سرعت خط لولهٔ وب را حفظ می‌کند.",
        ),
    ],
    "CSJ20": [
        make_lab(
            "CSJ20-LAB-02",
            "انتظار همگام در برابر ناهمگام در `OrderBatchSummaryClient`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/SyncOverAsync/OrderBatchSummaryClient.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderBatchSummaryClient.FetchSummary` عبارت `FetchRemoteAsync().GetAwaiter().GetResult()` در ریشه صدا زده می‌شود؛ آیا متد برای `await` کردنِ فراخواننده `Task<string>` برمی‌گرداند یا ترد جاری را همگام بلوکه می‌کند؟",
            """using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SyncOverAsync;

public static class OrderBatchSummaryClient
{
    public static string FetchSummary(CancellationToken ct = default)
        => FetchRemoteAsync(ct).GetAwaiter().GetResult();

    private static async Task<string> FetchRemoteAsync(CancellationToken ct)
    {
        await Task.Delay(15, ct);
        return "SUMMARY-READY";
    }
}""",
            "`GetAwaiter().GetResult()` (یا `.Result`/`.Wait()`) ترد فراخواننده را تا تکمیل کار قفل نگه می‌دارد که در ترافیک بالا منجر به `Thread Pool Starvation` و در محیط‌های دارای `SynchronizationContext` منجر به Deadlock می‌شود.",
            "",
            """using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SyncOverAsync;

public static class OrderBatchSummaryClient
{
    public static async Task<string> FetchSummaryAsync(CancellationToken ct = default)
        => await FetchRemoteAsync(ct).ConfigureAwait(false);

    private static async Task<string> FetchRemoteAsync(CancellationToken ct)
    {
        await Task.Delay(15, ct).ConfigureAwait(false);
        return "SUMMARY-READY";
    }
}""",
            """using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.SyncOverAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SyncOverAsync;

public sealed class CSJ20Lab02Tests
{
    [Fact]
    public async Task AsyncAllTheWayReturnsTaskAndSupportsCancellation()
    {
        Task<string> pending = OrderBatchSummaryClient.FetchSummaryAsync();
        Assert.False(pending.IsCompleted);
        string result = await pending;
        Assert.Equal("SUMMARY-READY", result);
    }
}""",
            initial_tests="""using System.Reflection;
using ShopCore.Api.Features.Orders.SyncOverAsync;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SyncOverAsync;

public sealed class CSJ20Lab02InitialTests
{
    [Fact]
    public void SyncOverAsyncBlocksCallerSynchronouslyReturningStringInsteadOfTask()
    {
        MethodInfo? fetchSync = typeof(OrderBatchSummaryClient).GetMethod("FetchSummary");
        Assert.NotNull(fetchSync);
        Assert.Equal(typeof(string), fetchSync!.ReturnType);
        Assert.Equal("SUMMARY-READY", OrderBatchSummaryClient.FetchSummary());
    }
}""",
            investigate_steps=[
                "در کد اولیه به جای `.GetAwaiter().GetResult()` از `.Result` استفاده کن و در حالت پرتاب یک استثنا داخل `FetchRemoteAsync` ببین تفاوت در پوشاندن خطا درون `AggregateException` چیست.",
                "یک متد تستی با ۱۰ فراخوانی هم‌زمان `FetchSummary()` روی `ThreadPool` بساز و ببین مسدود کردن ترد با `.Wait()` یا `.GetResult()` چگونه باعث تأخیر صف تردها می‌شود.",
            ],
            modify_task=(
                "در همان `OrderBatchSummaryClient` متد همگام `FetchSummary` را حذف و به `FetchSummaryAsync(CancellationToken ct = default)` با `async Task<string>` و `ConfigureAwait(false)` تبدیل کن تا `CSJ20Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponClient/CouponLookupClient.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponClient/CouponLookupClientTests.cs` | "
                "در `ShopCore` متد تمام-Async به نام `GetDiscountRateAsync(string code, CancellationToken ct)` بساز و با `dotnet test tests/ShopCore.Tests --filter CouponLookupClientTests` نبود هیچ فراخوانی همگام و لغوپذیری آن را سبز کن."
            ),
        ),
        make_lab(
            "CSJ20-LAB-01",
            "انتشار خطا از متد ناهمگامِ `OrderSyncNotifier`",
            "MicroLab",
            "BugAndFix",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/AsyncVoid/OrderSyncNotifier.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderSyncNotifier.SendNotification()` وقتی خطای `InvalidOperationException` پس از `await Task.Yield()` رخ می‌دهد، آیا بلوک `try/catch` بیرون از فراخوانی متد می‌تواند استثنا را بگیرد؟",
            """using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncVoid;

public static class OrderSyncNotifier
{
    public static async void SendNotification(Action<Exception> onUnhandled)
    {
        await Task.Yield();
        try
        {
            throw new InvalidOperationException("Gateway failure");
        }
        catch (Exception ex)
        {
            onUnhandled(ex);
        }
    }
}""",
            "`SendNotification` هیچ `Task`ای برنمی‌گرداند (`async void`)؛ بنابراین فراخواننده نمی‌تواند `await` کند، خطا از `try/catch` بیرون می‌گریزد و در محیط واقعی کل پروسه را نابود می‌کند.",
            "",
            """using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncVoid;

public static class OrderSyncNotifier
{
    public static async Task SendNotificationAsync()
    {
        await Task.Yield();
        throw new InvalidOperationException("Gateway failure");
    }
}""",
            """using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncVoid;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncVoid;

public sealed class CSJ20Lab01Tests
{
    [Fact]
    public async Task AsyncTaskPropagatesExceptionDirectlyToCallerAwaitTryCatch()
    {
        bool caughtByCaller = false;
        try
        {
            await OrderSyncNotifier.SendNotificationAsync();
        }
        catch (InvalidOperationException)
        {
            caughtByCaller = true;
        }

        Assert.True(caughtByCaller);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncVoid;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncVoid;

public sealed class CSJ20Lab01InitialTests
{
    [Fact]
    public async Task AsyncVoidReturnsImmediatelyBeforeExceptionCannotBeAwaitedByCaller()
    {
        var tcs = new TaskCompletionSource<Exception>();
        bool caughtSync = false;
        try
        {
            OrderSyncNotifier.SendNotification(ex => tcs.TrySetResult(ex));
        }
        catch
        {
            caughtSync = true;
        }

        Assert.False(caughtSync);
        Exception escaped = await tcs.Task;
        Assert.IsType<InvalidOperationException>(escaped);
    }
}""",
            investigate_steps=[
                "در تست اولیه خط `catch` بیرون از `SendNotification(...)` را ببین و مقدار `caughtSync` را چاپ کن؛ چرا کنترل همان لحظهٔ رسیدن به `await Task.Yield()` به خط بعدی پریده و استثنا اصلاً به `try/catch` نمی‌رسد؟",
                "در کد اولیه `throw new InvalidOperationException(...)` را قبل از `await Task.Yield()` قرار بده و دوباره تست را بزن؛ در این حالت استثنا روی `SynchronizationContext` یا ترد صدا زننده به شکل غیرقابل پیش‌بینی رفتار می‌کند.",
            ],
            modify_task=(
                "در همان `OrderSyncNotifier` امضا را به `public static async Task SendNotificationAsync()` تغییر بده و استثنا را مستقیم تا فراخواننده منتشر کن تا `CSJ20Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WebhookJob/WebhookDispatchJob.cs` و تست `tests/ShopCore.Tests/Features/Orders/WebhookJob/WebhookDispatchJobTests.cs` | "
                "در `ShopCore` متد `EmitAsync()` را با خروجی `Task` بساز و با `dotnet test tests/ShopCore.Tests --filter WebhookDispatchJobTests` دریافت خطا با `await Assert.ThrowsAsync<...>` را سبز کن."
            ),
        ),
        make_lab(
            "CSJ20-LAB-03",
            "دریافت خطاهای چند تسک هم‌زمان در `ParallelBatchCollector`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/WhenAllErrors/ParallelBatchCollector.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `ParallelBatchCollector.RunAndCollectErrorsAsync` دو عملیات خطاهای `\"E1\"` و `\"E2\"` می‌دهند؛ هنگام `await Task.WhenAll(...)` درون `catch (Exception ex)` چند پیام خطا جمع می‌شود (`1` یا `2`)؟",
            """using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenAllErrors;

public static class ParallelBatchCollector
{
    public static async Task<IReadOnlyList<string>> RunAndCollectErrorsAsync(params Func<Task>[] operations)
    {
        try
        {
            await Task.WhenAll(operations.Select(op => op()));
            return [];
        }
        catch (Exception ex)
        {
            return [ex.Message];
        }
    }
}""",
            "عملگر `await` روی `Task.WhenAll` به‌طور خودکار `AggregateException` را باز می‌کند و فقط اولین استثنا (`[\"E1\"]`) را تحویل `catch` می‌دهد؛ خطای `\"E2\"` گم می‌شود.",
            "",
            """using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenAllErrors;

public static class ParallelBatchCollector
{
    public static async Task<IReadOnlyList<string>> RunAndCollectErrorsAsync(params Func<Task>[] operations)
    {
        Task whenAll = Task.WhenAll(operations.Select(op => op()));
        try
        {
            await whenAll;
            return [];
        }
        catch
        {
            return whenAll.Exception?.InnerExceptions.Select(e => e.Message).ToArray() ?? [];
        }
    }
}""",
            """using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenAllErrors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenAllErrors;

public sealed class CSJ20Lab03Tests
{
    [Fact]
    public async Task ReadingWhenAllExceptionPreservesEveryInnerExceptionMessage()
    {
        var errors = await ParallelBatchCollector.RunAndCollectErrorsAsync(
            () => Task.FromException(new InvalidOperationException("E1")),
            () => Task.FromException(new TimeoutException("E2")));

        Assert.Equal(2, errors.Count);
        Assert.Contains("E1", errors);
        Assert.Contains("E2", errors);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenAllErrors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenAllErrors;

public sealed class CSJ20Lab03InitialTests
{
    [Fact]
    public async Task PlainAwaitWhenAllCatchLosesSecondFailure()
    {
        var errors = await ParallelBatchCollector.RunAndCollectErrorsAsync(
            () => Task.FromException(new InvalidOperationException("E1")),
            () => Task.FromException(new TimeoutException("E2")));

        Assert.Single(errors);
        Assert.Equal("E1", errors[0]);
    }
}""",
            investigate_steps=[
                "در تست اولیه ترتیب دو عملیات خطادار را برعکس کن (`E2` اول و `E1` دوم)؛ ببین خروجی تک‌عنصری `errors` به کدام تغییر می‌کند و چطور دومی همچنان نادیده گرفته می‌شود.",
                "در کد اولیه پیش از `await` خروجی `Task.WhenAll(...)` را درون `var t = Task.WhenAll(...)` نگه دار و بدون دسترسی به `Exception` ببین در زمان ورود به `catch` خود `t.IsFaulted` و `t.Exception.InnerExceptions.Count` چه عددی دارند.",
            ],
            modify_task=(
                "در همان `ParallelBatchCollector.RunAndCollectErrorsAsync` شیء `Task whenAll = Task.WhenAll(...)` را نگه دار و در `catch` تمام `whenAll.Exception?.InnerExceptions` را برگردان تا `CSJ20Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentVerifier/ParallelPaymentVerifier.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentVerifier/ParallelPaymentVerifierTests.cs` | "
                "در `ShopCore` سرویس `VerifyAllAsync(Func<Task>[] checks)` را طوری بساز که تمام خطاهای هم‌زمان حفظ شوند و با `dotnet test tests/ShopCore.Tests --filter ParallelPaymentVerifierTests` با ۳ تسک هم‌زمان سبز شود."
            ),
        ),
        make_lab(
            "CSJ20-LAB-04",
            "ترتیب دریافت نتایج چند تسک در `CompletionOrderProcessor`",
            "MicroLab",
            "ComparisonXY",
            10,
            4,
            "src/ShopCore.Api/Features/Orders/WhenEachStream/CompletionOrderProcessor.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `CompletionOrderProcessor.CollectAsync` دو تسک (اولی با تاخیر ۱۵ میلی‌ثانیه و دومی آماده) به `Task.WhenAll(tasks)` داده شده‌اند؛ خروجی در چه ترتیبی (`[1, 2]` یا `[2, 1]`) برمی‌گردد؟",
            """using System.Collections.Generic;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenEachStream;

public static class CompletionOrderProcessor
{
    public static async Task<IReadOnlyList<int>> CollectAsync(params Task<int>[] tasks)
    {
        int[] results = await Task.WhenAll(tasks);
        return results;
    }
}""",
            "`Task.WhenAll` نتایج را به ترتیب ورودی آرایه برمی‌گرداند (پس `[slow, fast]` منتظر تسک کندتر می‌ماند و `[2, 1]` می‌دهد) نه به ترتیب زودتر تمام شدن.",
            "",
            """using System.Collections.Generic;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.WhenEachStream;

public static class CompletionOrderProcessor
{
    public static async Task<IReadOnlyList<int>> CollectAsync(params Task<int>[] tasks)
    {
        var order = new List<int>(tasks.Length);
        await foreach (Task<int> completed in Task.WhenEach(tasks))
            order.Add(await completed);
        return order;
    }
}""",
            """using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenEachStream;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenEachStream;

public sealed class CSJ20Lab04Tests
{
    [Fact]
    public async Task TaskWhenEachStreamsResultsInExactCompletionOrder()
    {
        var slow = Task.Run(async () => { await Task.Delay(35); return 2; });
        var fast = Task.FromResult(1);

        var order = await CompletionOrderProcessor.CollectAsync(slow, fast);
        Assert.Equal([1, 2], order);
    }
}""",
            initial_tests="""using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.WhenEachStream;
using Xunit;

namespace ShopCore.Tests.Features.Orders.WhenEachStream;

public sealed class CSJ20Lab04InitialTests
{
    [Fact]
    public async Task TaskWhenAllWaitsAndPreservesInputOrderInsteadOfCompletionOrder()
    {
        var slow = Task.Run(async () => { await Task.Delay(35); return 2; });
        var fast = Task.FromResult(1);

        var order = await CompletionOrderProcessor.CollectAsync(slow, fast);
        Assert.Equal([2, 1], order);
    }
}""",
            investigate_steps=[
                "در تست اولیه با تغییر زمان تأخیرِ تسک اول (`slow`) از `35ms` به `200ms` ببین چرا کل خروجیِ `Task.WhenAll` حتی برای نتیجهٔ آمادهٔ `1` مجبور است کل ۲۰۰ میلی‌ثانیه صبر کند.",
                "یک `TaskCompletionSource` یا تسک با خطا کنار `fast` قرار بده و بررسی کن با `await foreach (var t in Task.WhenEach(tasks))` چطور می‌توان پیش از تمام شدن تسکِ کندتر، خطا یا اولین پاسخ آماده را فوری مصرف کرد.",
            ],
            modify_task=(
                "در همان `CompletionOrderProcessor.CollectAsync` به‌جای `Task.WhenAll` از `await foreach (var completed in Task.WhenEach(tasks))` استفاده کن تا اولین تسک آماده سریع‌تر ثبت شده و `CSJ20Lab04Tests` با `[1, 2]` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/QuoteStream/FastestQuoteStream.cs` و تست `tests/ShopCore.Tests/Features/Orders/QuoteStream/FastestQuoteStreamTests.cs` | "
                "در `ShopCore` متد `CollectQuotesAsync` را با `Task.WhenEach` بساز و با `dotnet test tests/ShopCore.Tests --filter FastestQuoteStreamTests` ثبت نتایج به ترتیب تکمیل را سبز کن."
            ),
        ),
    ],
    "CSJ21": [
        make_lab(
            "CSJ21-LAB-01",
            "تفکیک منبع لغو عملیات ناهمگام در `TimeoutOperationRunner`",
            "MicroLab",
            "TechniqueVsWithout",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/LinkedCancellation/TimeoutOperationRunner.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `TimeoutOperationRunner.RunAsync` با وجود ساخته شدن هر دو `callerCt` و `timeoutCts`، شاخهٔ `catch` خروجی `CallerAborted` را از `ServerTimeout` تفکیک نمی‌کند؛ نتیجه برای لغو کلاینت و تایم‌اوت سرور چه برمی‌گرداند؟",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.LinkedCancellation;

public enum CancelOrigin { Completed, AbortedOrTimedOut, CallerAborted, ServerTimeout }

public static class TimeoutOperationRunner
{
    public static async Task<CancelOrigin> RunAsync(
        Func<CancellationToken, Task> work,
        TimeSpan timeout,
        CancellationToken callerCt)
    {
        var timeoutCts = new CancellationTokenSource(timeout);
        var linkedCts = CancellationTokenSource.CreateLinkedTokenSource(callerCt, timeoutCts.Token);
        try
        {
            await work(linkedCts.Token);
            return CancelOrigin.Completed;
        }
        catch (OperationCanceledException)
        {
            return CancelOrigin.AbortedOrTimedOut;
        }
    }
}""",
            "بدون شاخه‌های `when` علت لغو (`CallerAborted` در برابر `ServerTimeout`) نامشخص می‌ماند و بدون `using` هر `CancellationTokenSource` تایمر خود را تا پایان مدت نگه می‌دارد.",
            "",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.LinkedCancellation;

public enum CancelOrigin { Completed, AbortedOrTimedOut, CallerAborted, ServerTimeout }

public static class TimeoutOperationRunner
{
    public static async Task<CancelOrigin> RunAsync(
        Func<CancellationToken, Task> work,
        TimeSpan timeout,
        CancellationToken callerCt)
    {
        using var timeoutCts = new CancellationTokenSource(timeout);
        using var linkedCts = CancellationTokenSource.CreateLinkedTokenSource(callerCt, timeoutCts.Token);
        try
        {
            await work(linkedCts.Token);
            return CancelOrigin.Completed;
        }
        catch (OperationCanceledException) when (callerCt.IsCancellationRequested)
        {
            return CancelOrigin.CallerAborted;
        }
        catch (OperationCanceledException) when (timeoutCts.IsCancellationRequested)
        {
            return CancelOrigin.ServerTimeout;
        }
    }
}""",
            """using System;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.LinkedCancellation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LinkedCancellation;

public sealed class CSJ21Lab01Tests
{
    [Fact]
    public async Task LinkedTokenWithUsingSeparatesCallerAbortAndServerTimeout()
    {
        using var caller = new CancellationTokenSource();
        var serverTimeout = await TimeoutOperationRunner.RunAsync(
            ct => Task.Delay(TimeSpan.FromSeconds(5), ct),
            TimeSpan.FromMilliseconds(20),
            caller.Token);
        Assert.Equal(CancelOrigin.ServerTimeout, serverTimeout);

        await caller.CancelAsync();
        var callerAborted = await TimeoutOperationRunner.RunAsync(
            ct => Task.Delay(TimeSpan.FromSeconds(5), ct),
            TimeSpan.FromSeconds(5),
            caller.Token);
        Assert.Equal(CancelOrigin.CallerAborted, callerAborted);
    }
}""",
            initial_tests="""using System;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.LinkedCancellation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LinkedCancellation;

public sealed class CSJ21Lab01InitialTests
{
    [Fact]
    public async Task GenericCatchLumpsCallerAbortAndServerTimeoutTogether()
    {
        using var caller = new CancellationTokenSource();
        var serverTimeout = await TimeoutOperationRunner.RunAsync(
            ct => Task.Delay(TimeSpan.FromSeconds(5), ct),
            TimeSpan.FromMilliseconds(20),
            caller.Token);
        Assert.Equal(CancelOrigin.AbortedOrTimedOut, serverTimeout);
    }
}""",
            investigate_steps=[
                "در تست اولیه خط `await caller.CancelAsync();` را به قبل از `RunAsync` بیاور و ببین کد اولیه بدون چک `when (callerCt.IsCancellationRequested)` باز همان `AbortedOrTimedOut` مبهم را می‌دهد و قابل تفکیک در متریک/لاگ نیست.",
                "در کد اولیه یک `timeout = TimeSpan.FromMinutes(10)` بگذار اما `work` را سریع (`Task.CompletedTask`) اجرا کن؛ بدون `using` روی `timeoutCts` و `linkedCts`, تایمر ۱۰ دقیقه‌ای تا انقضا در جدول تایمرهای CLR زنده می‌ماند.",
            ],
            modify_task=(
                "در همان `TimeoutOperationRunner.RunAsync` بلوک `using var` روی هر دو `CancellationTokenSource` بگذار و با فیلترهای `when (callerCt.IsCancellationRequested)` و `when (timeoutCts.IsCancellationRequested)` علت واقعی را برگردان تا `CSJ21Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentProbe/BoundedPaymentProbe.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentProbe/BoundedPaymentProbeTests.cs` | "
                "در `ShopCore` متد `ProbeAsync` را با `CreateLinkedTokenSource` + `using` بساز و با `dotnet test tests/ShopCore.Tests --filter BoundedPaymentProbeTests` تفکیک `CallerAborted` و `ServerTimeout` را سبز کن."
            ),
        ),
        make_lab(
            "CSJ21-LAB-02",
            "پایداری مرحلهٔ پایانی ثبت پرداخت در `PaymentCommitService`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/CommitSafety/PaymentCommitService.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `PaymentCommitService.ChargeThenCommitAsync` پس از کسر موفقیت‌آمیز کارت بانکی، فراخواننده توکن `requestAborted` را لغو می‌کند در حالی که `persistFinalState(requestAborted)` اجرا می‌شود؛ آیا ذخیرهٔ نهایی با موفقیت ثبت می‌شود یا لغو می‌گردد؟",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.CommitSafety;

public static class PaymentCommitService
{
    public static async Task<bool> ChargeThenCommitAsync(
        Func<CancellationToken, Task> persistFinalState,
        CancellationToken requestAborted)
    {
        requestAborted.ThrowIfCancellationRequested();
        await persistFinalState(requestAborted);
        return true;
    }
}""",
            "وقتی `requestAborted` وسط مرحلهٔ نهایی لغو شود، عملیات `persistFinalState(requestAborted)` با `OperationCanceledException` قطع می‌شود درحالی‌که پول کسر شده است.",
            "",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.CommitSafety;

public static class PaymentCommitService
{
    public static async Task<bool> ChargeThenCommitAsync(
        Func<CancellationToken, Task> persistFinalState,
        CancellationToken requestAborted)
    {
        requestAborted.ThrowIfCancellationRequested();
        await persistFinalState(CancellationToken.None);
        return true;
    }
}""",
            """using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.CommitSafety;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CommitSafety;

public sealed class CSJ21Lab02Tests
{
    [Fact]
    public async Task FinalCommitIgnoresCallerDisconnectAfterChargePointOfNoReturn()
    {
        using var callerCts = new CancellationTokenSource();
        bool committed = await PaymentCommitService.ChargeThenCommitAsync(async ct =>
        {
            await callerCts.CancelAsync();
            await Task.Delay(5, ct);
        }, callerCts.Token);

        Assert.True(committed);
    }
}""",
            initial_tests="""using System;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.CommitSafety;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CommitSafety;

public sealed class CSJ21Lab02InitialTests
{
    [Fact]
    public async Task PassingRequestAbortedToFinalSaveCancelsPostPaymentCommit()
    {
        using var callerCts = new CancellationTokenSource();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            PaymentCommitService.ChargeThenCommitAsync(async ct =>
            {
                await callerCts.CancelAsync();
                await Task.Delay(5, ct);
            }, callerCts.Token));
    }
}""",
            investigate_steps=[
                "در تست اولیه خط `await callerCts.CancelAsync();` را قبل از صدا زدن `ChargeThenCommitAsync` بگذار و ببین `requestAborted.ThrowIfCancellationRequested()` در خط اول چگونه به درستی پیش از کسر پول جلوی اجرای غیرضروری را می‌گیرد.",
                "یک متد خواندنی فرضی `ReadOrdersAsync(CancellationToken ct)` با `Task.Delay(500, ct)` بساز و `callerCts.CancelAsync()` را میانهٔ آن صدا بزن تا ببینی لغو شدن روی عملیات `GET` بدون عارضهٔ مالی بلافاصله کار اضافهٔ سرور را قطع می‌کند.",
            ],
            modify_task=(
                "در همان `PaymentCommitService.ChargeThenCommitAsync` پس از نقطهٔ بررسی ابتدایی، به `persistFinalState` توکن `CancellationToken.None` بده تا قطع تب کلاینت ثبت را نشکند و `CSJ21Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/StockDeduct/OrderStockDeductor.cs` و تست `tests/ShopCore.Tests/Features/Orders/StockDeduct/OrderStockDeductorTests.cs` | "
                "در `ShopCore` سرویس `OrderStockDeductAsync(Func<CancellationToken, Task> commitLedger, CancellationToken clientCt)` را بساز و با `dotnet test tests/ShopCore.Tests --filter OrderStockDeductorTests` لغو پیش از شروع و مصونیت مرحلهٔ Commit را سبز کن."
            ),
            failure_mode="لغو نیمه‌کارهٔ تراکنش ذخیرهٔ رسید پس از پرداخت موفق بانکی موجب ناهماهنگی شدید مالی می‌شود.",
            tradeoff="`CancellationToken.None` (یا یک توکن تایم‌اوت اضطراری مجزا) فقط پس از عملیات غیرقابل بازگشت توصیه می‌شود.",
        ),
        make_lab(
            "CSJ21-LAB-03",
            "توقف جریان ناهمگام سفارش‌ها در `PaidOrderStreamService`",
            "MicroLab",
            "BugAndFix",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/AsyncStreamCancel/PaidOrderStreamService.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `PaidOrderStreamService.StreamPaidOrderIdsAsync` پارامتر `CancellationToken ct = default` بدون صفت متصل‌کننده نوشته شده است؛ اگر مصرف‌کننده هنگام پیمایش جریان توکن لغو خود را بفرستد، آیا متد از همان توکن باخبر و متوقف می‌شود؟",
            """using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncStreamCancel;

public sealed class AsyncAuditScope : IAsyncDisposable
{
    public bool AsyncDisposed { get; private set; }
    public ValueTask DisposeAsync()
    {
        AsyncDisposed = true;
        return ValueTask.CompletedTask;
    }
}

public static class PaidOrderStreamService
{
    public static async IAsyncEnumerable<long> StreamPaidOrderIdsAsync(
        IReadOnlyList<long> ids,
        CancellationToken ct = default)
    {
        await using var audit = new AsyncAuditScope();
        foreach (long id in ids)
        {
            ct.ThrowIfCancellationRequested();
            await Task.Yield();
            yield return id;
        }
    }
}""",
            "بدون `[EnumeratorCancellation]` توکن پاس‌شده درون `.WithCancellation(cts.Token)` به `ct` متصل نمی‌شود؛ پس جریان به جای لغو، تا انتهای آرایه ادامه پیدا می‌کند!",
            "",
            """using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncStreamCancel;

public sealed class AsyncAuditScope : IAsyncDisposable
{
    public bool AsyncDisposed { get; private set; }
    public ValueTask DisposeAsync()
    {
        AsyncDisposed = true;
        return ValueTask.CompletedTask;
    }
}

public static class PaidOrderStreamService
{
    public static async IAsyncEnumerable<long> StreamPaidOrderIdsAsync(
        IReadOnlyList<long> ids,
        [EnumeratorCancellation] CancellationToken ct = default)
    {
        await using var audit = new AsyncAuditScope();
        foreach (long id in ids)
        {
            ct.ThrowIfCancellationRequested();
            await Task.Yield();
            yield return id;
        }
    }
}""",
            """using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncStreamCancel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncStreamCancel;

public sealed class CSJ21Lab03Tests
{
    [Fact]
    public async Task EnumeratorCancellationConnectsWithCancellationTokenToAsyncStream()
    {
        using var cts = new CancellationTokenSource();
        var seen = new List<long>();

        await Assert.ThrowsAsync<OperationCanceledException>(async () =>
        {
            await foreach (long id in PaidOrderStreamService.StreamPaidOrderIdsAsync([10, 20, 30]).WithCancellation(cts.Token))
            {
                seen.Add(id);
                cts.Cancel();
            }
        });

        Assert.Single(seen);
    }
}""",
            initial_tests="""using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncStreamCancel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncStreamCancel;

public sealed class CSJ21Lab03InitialTests
{
    [Fact]
    public async Task MissingEnumeratorCancellationSilentlyIgnoresWithCancellation()
    {
        using var cts = new CancellationTokenSource();
        var seen = new List<long>();

        await foreach (long id in PaidOrderStreamService.StreamPaidOrderIdsAsync([10, 20, 30]).WithCancellation(cts.Token))
        {
            seen.Add(id);
            cts.Cancel();
        }

        Assert.Equal(3, seen.Count);
    }
}""",
            investigate_steps=[
                "در تست اولیه به جای `.WithCancellation(cts.Token)` توکن را مستقیم به متد `StreamPaidOrderIdsAsync([10, 20, 30], cts.Token)` بده و ببین چطور بدون `[EnumeratorCancellation]` فقط ارسال مستقیم کار می‌کند اما مصرف‌کنندهٔ `await foreach` هنگام `.WithCancellation(...)` شکست می‌خورد.",
                "در کد اولیه از کلاس `AsyncAuditScope` چک کن با اضافه کردن خط `Assert.True(audit.AsyncDisposed)` آیا هنگام وقوع `OperationCanceledException` نیز `await using` اجرا می‌شود؟",
            ],
            modify_task=(
                "در همان `PaidOrderStreamService.StreamPaidOrderIdsAsync` صفت `[EnumeratorCancellation]` را سر پارامتر `CancellationToken ct` قرار بده تا `.WithCancellation(cts.Token)` جریان را فوراً قطع کرده و `CSJ21Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/TrackingStream/ShipmentTrackingStream.cs` و تست `tests/ShopCore.Tests/Features/Orders/TrackingStream/ShipmentTrackingStreamTests.cs` | "
                "در `ShopCore` استریم `StreamEventsAsync` را با `[EnumeratorCancellation]` و `await using` بساز و با `dotnet test tests/ShopCore.Tests --filter ShipmentTrackingStreamTests` توقف آنی روی `.WithCancellation` را سبز کن."
            ),
        ),
    ],
    "CSJ22": [
        make_lab(
            "CSJ22-LAB-01",
            "عمر اتصالات سوکت و چرخش DNS در `PaymentHttpClientFactory`",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/SocketsDns/PaymentHttpClientFactory.cs",
            [0],
            "فقط `.NET SDK` (`System.Net.Http`) و `xunit` (بدون Docker و دیتابیس)",
            "در `PaymentHttpClientFactory.CreateHandler()` مقدار `PooledConnectionLifetime` برابر `Timeout.InfiniteTimeSpan` رها شده است؛ در یک سرویس‌گیرندهٔ ماندگار اگر آدرس IP سرویس بانک تغییر کند چه مشکلی پیش می‌آید؟",
            """using System;
using System.Net.Http;
using System.Threading;

namespace ShopCore.Api.Features.Orders.SocketsDns;

public static class PaymentHttpClientFactory
{
    public static SocketsHttpHandler CreateHandler() => new()
    {
        PooledConnectionLifetime = Timeout.InfiniteTimeSpan,
        MaxConnectionsPerServer = 64
    };
}""",
            "با `Timeout.InfiniteTimeSpan` اتصالات باز همیشگی می‌مانند و رکورد DNS جدید تا ریست سرور کشف نمی‌شود (`DNS Staleness`)؛ برعکس ساختن `using new HttpClient()` هم سوکت‌های `TIME_WAIT` را می‌سوزاند.",
            "",
            """using System;
using System.Net.Http;

namespace ShopCore.Api.Features.Orders.SocketsDns;

public static class PaymentHttpClientFactory
{
    public static SocketsHttpHandler CreateHandler() => new()
    {
        PooledConnectionLifetime = TimeSpan.FromMinutes(2),
        MaxConnectionsPerServer = 64
    };
}""",
            """using System;
using System.Net.Http;
using ShopCore.Api.Features.Orders.SocketsDns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SocketsDns;

public sealed class CSJ22Lab01Tests
{
    [Fact]
    public void PooledConnectionLifetimeRotatesConnectionsForFreshDns()
    {
        using SocketsHttpHandler handler = PaymentHttpClientFactory.CreateHandler();
        using var client = new HttpClient(handler, disposeHandler: false);

        Assert.InRange(handler.PooledConnectionLifetime, TimeSpan.FromSeconds(30), TimeSpan.FromMinutes(5));
        Assert.Equal(64, handler.MaxConnectionsPerServer);
    }
}""",
            initial_tests="""using System.Net.Http;
using System.Threading;
using ShopCore.Api.Features.Orders.SocketsDns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SocketsDns;

public sealed class CSJ22Lab01InitialTests
{
    [Fact]
    public void InfiniteConnectionLifetimePreventsDnsRotation()
    {
        using SocketsHttpHandler handler = PaymentHttpClientFactory.CreateHandler();
        Assert.Equal(Timeout.InfiniteTimeSpan, handler.PooledConnectionLifetime);
    }
}""",
            investigate_steps=[
                "در کد اولیه مقدار `MaxConnectionsPerServer` را ببین؛ وقتی عمر اتصال `Timeout.InfiniteTimeSpan` باشد اگر Load Balancer بانک پشت سرویس IP عوض کند، سوکت باز قدیمی همچنان به IP قبلی متصل می‌ماند.",
                "در تست مقایسه کن اگر برای یک `HttpClient` سراسری مقدار `PooledConnectionLifetime = TimeSpan.FromMinutes(2)` بگذاری، هنگام Dispose شدن `HttpClient(..., disposeHandler: false)` آیا خود `SocketsHttpHandler` زنده می‌ماند؟",
            ],
            modify_task=(
                "در همان `PaymentHttpClientFactory.CreateHandler` مقدار `PooledConnectionLifetime` را به `TimeSpan.FromMinutes(2)` تنظیم کن تا اتصالات برای بروزرسانی DNS بچرخند و `CSJ22Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/GatewaySockets/ShippingGatewayHandlerFactory.cs` و تست `tests/ShopCore.Tests/Features/Orders/GatewaySockets/ShippingGatewayHandlerFactoryTests.cs` | "
                "در `ShopCore` سازندهٔ `BuildClient(TimeSpan dnsLifetime)` را با `SocketsHttpHandler` بساز و با `dotnet test tests/ShopCore.Tests --filter ShippingGatewayHandlerFactoryTests` چرخش DNS و سقف اتصال را سبز کن."
            ),
        ),
        make_lab(
            "CSJ22-LAB-02",
            "محاسبهٔ وقفهٔ تلاش مجدد کلاینت‌ها در `PaymentRetryPolicy`",
            "MicroLab",
            "ComparisonXY",
            10,
            2,
            "src/ShopCore.Api/Features/Orders/RetryJitter/PaymentRetryPolicy.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `PaymentRetryPolicy.ComputeDelay` مقدار `nextUnitRandom` نادیده گرفته می‌شود؛ اگر دو کلاینت هم‌زمان خطا بخورند زمان تاخیرشان چه فرقی با هم دارد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.RetryJitter;

public static class PaymentRetryPolicy
{
    public static TimeSpan ComputeDelay(int attemptIndex, Func<double> nextUnitRandom)
        => TimeSpan.FromMilliseconds(100 * Math.Pow(2, attemptIndex));
}""",
            "بدون استفاده از `nextUnitRandom` هر دو کلاینت دقیقاً مقدار `200ms` می‌گیرند و سر ثانیهٔ مشترک به سرویس آسیب‌دیده هجوم (`Thundering Herd`) می‌آورند.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.RetryJitter;

public static class PaymentRetryPolicy
{
    public static TimeSpan ComputeDelay(int attemptIndex, Func<double> nextUnitRandom)
    {
        double baseMs = 100 * Math.Pow(2, attemptIndex);
        double jitterFactor = 0.75 + (nextUnitRandom() * 0.5);
        return TimeSpan.FromMilliseconds(baseMs * jitterFactor);
    }
}""",
            """using ShopCore.Api.Features.Orders.RetryJitter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RetryJitter;

public sealed class CSJ22Lab02Tests
{
    [Fact]
    public void BoundedJitterSpreadsRetriesAcrossDifferentRandomSeeds()
    {
        var dLow = PaymentRetryPolicy.ComputeDelay(1, () => 0.0);
        var dHigh = PaymentRetryPolicy.ComputeDelay(1, () => 1.0);

        Assert.NotEqual(dLow, dHigh);
        Assert.InRange(dLow.TotalMilliseconds, 140, 260);
        Assert.InRange(dHigh.TotalMilliseconds, 140, 260);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.RetryJitter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.RetryJitter;

public sealed class CSJ22Lab02InitialTests
{
    [Fact]
    public void DeterministicRetryProducesIdenticalTimestampAcrossAllClients()
    {
        var dLow = PaymentRetryPolicy.ComputeDelay(1, () => 0.0);
        var dHigh = PaymentRetryPolicy.ComputeDelay(1, () => 1.0);

        Assert.Equal(dLow, dHigh);
        Assert.Equal(200, dLow.TotalMilliseconds);
    }
}""",
            investigate_steps=[
                "در کد اولیه `attemptIndex` را از `1` تا `4` تغییر بده و ببین با `Math.Pow(2, attemptIndex)` بدون هیچ تصادفی‌سازی، صدها کلاینت دقیقاً سر یک میلی‌ثانیه (`200ms, 400ms, 800ms, 1600ms`) دوباره هجوم می‌آورند.",
                "در تست `CSJ22Lab02InitialTests` چک کن چرا ورودی `nextUnitRandom` اصلاً در فرمول خوانده نشده و چه اختلاف زمانی بین دو seed یکسان صفر (`() => 0.0`) و یک (`() => 1.0`) رخ می‌دهد.",
            ],
            modify_task=(
                "در همان `PaymentRetryPolicy.ComputeDelay` از خروجی `nextUnitRandom()` برای اعمال بازهٔ تصادفی `[0.75..1.25]` روی Backoff نمایی استفاده کن تا `CSJ22Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WebhookRetry/WebhookRetrySchedule.cs` و تست `tests/ShopCore.Tests/Features/Orders/WebhookRetry/WebhookRetryScheduleTests.cs` | "
                "در `ShopCore` متد `NextDelayMs(int attempt, Func<double> rng)` را با سقف ۳۰ ثانیه (`Math.Min`) و Jitter بساز و با `dotnet test tests/ShopCore.Tests --filter WebhookRetryScheduleTests` پراکندگی تأخیرها را سبز کن."
            ),
        ),
        make_lab(
            "CSJ22-LAB-03",
            "محدودکردن هم‌زمانی و عمر وابستگی در `OrderBatchWebhookDispatcher`",
            "CrisisLab",
            "BugAndFix",
            18,
            3,
            "src/ShopCore.Api/Features/Orders/BoundedParallel/OrderBatchWebhookDispatcher.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderBatchWebhookDispatcher.LaunchDetached(db)` با `using (db) { return Task.Run(db.SaveAuditAsync); }` بدون `await`؛ آیا پیش از تکمیل `SaveAuditAsync()` شیء `db` بسته می‌شود یا نه؟",
            """using System;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedParallel;

public sealed class ScopedContextStub : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task SaveAuditAsync()
    {
        await Task.Delay(25);
        ObjectDisposedException.ThrowIf(Disposed, this);
    }

    public void Dispose() => Disposed = true;
}

public static class OrderBatchWebhookDispatcher
{
    public static Task LaunchDetached(ScopedContextStub db)
    {
        using (db)
        {
            return Task.Run(db.SaveAuditAsync);
        }
    }
}""",
            "`using (db)` همان لحظهٔ شروع `Task.Run` اجرا و بسته می‌شود و در پس‌زمینه با `ObjectDisposedException` منفجر می‌شود.",
            "",
            """using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedParallel;

public sealed class ScopedContextStub : IDisposable
{
    public bool Disposed { get; private set; }

    public async Task SaveAuditAsync()
    {
        await Task.Delay(15);
        ObjectDisposedException.ThrowIf(Disposed, this);
    }

    public void Dispose() => Disposed = true;
}

public static class OrderBatchWebhookDispatcher
{
    public static async Task<int> DispatchBoundedAsync(
        IReadOnlyList<long> orderIds,
        int maxConcurrency,
        Func<long, CancellationToken, Task> work,
        CancellationToken ct)
    {
        int processed = 0;
        await Parallel.ForEachAsync(
            orderIds,
            new ParallelOptions { MaxDegreeOfParallelism = maxConcurrency, CancellationToken = ct },
            async (id, token) =>
            {
                await work(id, token);
                Interlocked.Increment(ref processed);
            });
        return processed;
    }
}""",
            """using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedParallel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedParallel;

public sealed class CSJ22Lab03Tests
{
    [Fact]
    public async Task ParallelForEachAsyncCapsConcurrentWorkBelowMaxDegreeOfParallelism()
    {
        int inFlight = 0, peak = 0;
        long[] ids = Enumerable.Range(1, 12).Select(x => (long)x).ToArray();
        int done = await OrderBatchWebhookDispatcher.DispatchBoundedAsync(ids, maxConcurrency: 3, async (_, ct) =>
        {
            int cur = Interlocked.Increment(ref inFlight);
            int snap;
            do
            {
                snap = peak;
                if (cur <= snap) break;
            } while (Interlocked.CompareExchange(ref peak, cur, snap) != snap);
            await Task.Delay(10, ct);
            Interlocked.Decrement(ref inFlight);
        }, CancellationToken.None);

        Assert.Equal(12, done);
        Assert.InRange(peak, 1, 3);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedParallel;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedParallel;

public sealed class CSJ22Lab03InitialTests
{
    [Fact]
    public async Task FireAndForgetInsideUsingScopeThrowsObjectDisposedInBackground()
    {
        var db = new ScopedContextStub();
        await Assert.ThrowsAsync<ObjectDisposedException>(() => OrderBatchWebhookDispatcher.LaunchDetached(db));
    }
}""",
            investigate_steps=[
                "در تست اولیه داخل `LaunchDetached` یک `await Task.Delay(5);` پیش از پایان `using (db)` نگذار و ببین چطور بلافاصله `ScopedContextStub` بسته شده است (`db.Disposed == true`) پیش از آنکه کار پس‌زمینه اصلاً شروع شود.",
                "فرض کن کار پس‌زمینه را داخل `Task.WhenAll(Enumerable.Range(1, 500).Select(...))` بدون سقف هم‌زمانی اجرا کنی؛ در مقایسه با تعیین `MaxDegreeOfParallelism = 3` چند اتصال هم‌زمان به DB باز می‌شود؟",
            ],
            modify_task=(
                "در همان `OrderBatchWebhookDispatcher` متد `DispatchBoundedAsync` را با `Parallel.ForEachAsync` و محدودیت `MaxDegreeOfParallelism` پیاده کن تا تمامی کارها درون محدودهٔ عمر خود کامل شوند و `CSJ22Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/EmailBatcher/InvoiceEmailBatcher.cs` و تست `tests/ShopCore.Tests/Features/Orders/EmailBatcher/InvoiceEmailBatcherTests.cs` | "
                "در `ShopCore` متد `SendBoundedAsync` را با `Parallel.ForEachAsync` و محدودیت `maxConcurrency` بساز و با `dotnet test tests/ShopCore.Tests --filter InvoiceEmailBatcherTests` اوج هم‌زمانی مجاز را سبز کن."
            ),
            failure_mode="اجرای نامحدود هم‌زمان می‌تواند سقف Connection Pool دیتابیس را تمام کند.",
            tradeoff="`Parallel.ForEachAsync` بومی از `.NET 6+` کنترل کامل هم‌زمانی ناهمگام و لغوپذیری را می‌دهد.",
        ),
    ],
    "CSJ23": [
        make_lab(
            "CSJ23-LAB-01",
            "افزایش شمارنده زیر بار ۴ نخ هم‌زمان در `StockAuditCounter`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/AtomicCounter/StockAuditCounter.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `StockAuditCounter.RunParallelBatch(500)` هر وظیفه مقدار `Count` را می‌خواند، لحظه‌ای درنگ می‌کند (`Thread.SpinWait(5)`) و `Count = snapshot + 1` می‌نویسد؛ آیا در پایان مقدار نهایی برابر `500` است یا تعدادی افزایش گم می‌شوند؟",
            """using System.Threading;

namespace ShopCore.Api.Features.Orders.AtomicCounter;

public sealed class StockAuditCounter
{
    public int Count;

    public void Increment()
    {
        int snapshot = Count;
        Thread.SpinWait(5);
        Thread.Yield();
        Count = snapshot + 1;
    }

    public int RunParallelBatch(int total = 500)
    {
        const int workers = 4;
        int perWorker = total / workers;
        using var gate = new ManualResetEventSlim(false);
        var threads = new Thread[workers];
        for (int w = 0; w < workers; w++)
        {
            threads[w] = new Thread(() =>
            {
                gate.Wait();
                for (int i = 0; i < perWorker; i++) Increment();
            });
            threads[w].Start();
        }
        gate.Set();
        foreach (var th in threads) th.Join();
        return Count;
    }
}""",
            "به دلیل غیراتمیک بودن خواندن-افزودن-نوشتن (`Read-Modify-Write`)، نخ‌های هم‌زمان مقدار یکسان می‌خوانند و روی هم می‌نویسند؛ بنابراین نتیجهٔ نهایی از `500` کمتر می‌شود.",
            "",
            """using System.Threading;

namespace ShopCore.Api.Features.Orders.AtomicCounter;

public sealed class StockAuditCounter
{
    private int _count;
    public int Count => Volatile.Read(ref _count);

    public void Increment() => Interlocked.Increment(ref _count);

    public int RunParallelBatch(int total = 500)
    {
        const int workers = 4;
        int perWorker = total / workers;
        using var gate = new ManualResetEventSlim(false);
        var threads = new Thread[workers];
        for (int w = 0; w < workers; w++)
        {
            threads[w] = new Thread(() =>
            {
                gate.Wait();
                for (int i = 0; i < perWorker; i++) Increment();
            });
            threads[w].Start();
        }
        gate.Set();
        foreach (var th in threads) th.Join();
        return Count;
    }
}""",
            """using ShopCore.Api.Features.Orders.AtomicCounter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AtomicCounter;

public sealed class CSJ23Lab01Tests
{
    [Fact]
    public void InterlockedIncrementPreservesExactTotalUnderParallelContention()
    {
        var counter = new StockAuditCounter();
        int finalCount = counter.RunParallelBatch(500);
        Assert.Equal(500, finalCount);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.AtomicCounter;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AtomicCounter;

public sealed class CSJ23Lab01InitialTests
{
    [Fact]
    public void NonAtomicReadModifyWriteLosesUpdatesUnderConcurrency()
    {
        var counter = new StockAuditCounter();
        int finalCount = counter.RunParallelBatch(500);
        Assert.True(finalCount < 500, $"Expected lost updates (<500), got {finalCount}");
    }
}""",
            investigate_steps=[
                "در کد اولیه متد `Increment()` را با `Count++;` جایگزین و تست `CSJ23Lab01InitialTests` را چند بار بزن تا ببینی حتی یک خطِ کوتاه `Count++` هم ۳ عملِ خواندن، جمع و نوشتن است و گاهی مقدار گم می‌کند.",
                "یک `private readonly object _sync = new();` موقت بگذار و با `lock (_sync) { Count++; }` ببین برای افزایش یک عدد `int` چقدر ساده‌تر و سریع‌تر است که به جای قفل مانیتور از `Interlocked` بدون قفل استفاده کنیم.",
            ],
            modify_task=(
                "در همان `StockAuditCounter` عملیات `Increment()` را با `Interlocked.Increment(ref _count)` و خواندن را با `Volatile.Read` جایگزین کن تا `CSJ23Lab01Tests` با عدد دقیق `500` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WaterMark/HighWaterMarkTracker.cs` و تست `tests/ShopCore.Tests/Features/Orders/WaterMark/HighWaterMarkTrackerTests.cs` | "
                "در `ShopCore` متد اتمیک `Record(int latencyMs)` را با `Interlocked.CompareExchange` بساز و با `dotnet test tests/ShopCore.Tests --filter HighWaterMarkTrackerTests` بیشینهٔ دقیق زیر نخ‌های موازی را سبز کن."
            ),
        ),
        make_lab(
            "CSJ23-LAB-02",
            "رزرو موجودی در بخش بحرانی ناهمگام `AsyncStockGate`",
            "MicroLab",
            "BugAndFix",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/AsyncSemaphore/AsyncStockGate.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `AsyncStockGate.TryReserveAsync` با موجودی اولیه `5` وقتی ۲۰ درخواست هم‌زمان وارد می‌شوند، بین چک `if (_availableStock < qty)` و کسر موجودی خط `await Task.Delay(25, ct)` وجود دارد و قفل ناهمگام نیست؛ موجودی نهایی چند می‌شود (`>= 0` یا منفی)؟",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncSemaphore;

public sealed class AsyncStockGate : IDisposable
{
    private int _availableStock;

    public AsyncStockGate(int initialStock) => _availableStock = initialStock;
    public int AvailableStock => Volatile.Read(ref _availableStock);

    public async Task<bool> TryReserveAsync(int qty, CancellationToken ct)
    {
        if (_availableStock < qty) return false;
        await Task.Delay(25, ct);
        Interlocked.Add(ref _availableStock, -qty);
        return true;
    }

    public void Dispose() { }
}""",
            "به دلیل نبود قفل ناهمگام بین خواندن و نوشتن با حضور `await`، هر ۲۰ درخواست پیش از اتمام `Task.Delay` از شرط `if` عبور کرده و `_availableStock` به زیر صفر (`Oversell`) سقوط می‌کند.",
            "",
            """using System;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.AsyncSemaphore;

public sealed class AsyncStockGate : IDisposable
{
    private readonly SemaphoreSlim _gate = new(1, 1);
    private int _availableStock;

    public AsyncStockGate(int initialStock) => _availableStock = initialStock;
    public int AvailableStock => Volatile.Read(ref _availableStock);

    public async Task<bool> TryReserveAsync(int qty, CancellationToken ct)
    {
        await _gate.WaitAsync(ct);
        try
        {
            if (_availableStock < qty) return false;
            await Task.Delay(25, ct);
            Interlocked.Add(ref _availableStock, -qty);
            return true;
        }
        finally
        {
            _gate.Release();
        }
    }

    public void Dispose() => _gate.Dispose();
}""",
            """using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncSemaphore;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncSemaphore;

public sealed class CSJ23Lab02Tests
{
    [Fact]
    public async Task SemaphoreSlimPreventsOversellingAcrossAsyncAwaitBoundary()
    {
        using var gate = new AsyncStockGate(initialStock: 5);
        int reserved = 0;
        await Parallel.ForEachAsync(Enumerable.Range(0, 20), async (_, ct) =>
        {
            if (await gate.TryReserveAsync(1, ct))
                Interlocked.Increment(ref reserved);
        });

        Assert.Equal(5, reserved);
        Assert.Equal(0, gate.AvailableStock);
    }
}""",
            initial_tests="""using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.AsyncSemaphore;
using Xunit;

namespace ShopCore.Tests.Features.Orders.AsyncSemaphore;

public sealed class CSJ23Lab02InitialTests
{
    [Fact]
    public async Task UnsynchronizedCheckThenAwaitOversellsStockBelowZero()
    {
        using var gate = new AsyncStockGate(initialStock: 5);
        await Task.WhenAll(Enumerable.Range(0, 20).Select(_ => gate.TryReserveAsync(1, CancellationToken.None)));
        Assert.True(gate.AvailableStock < 0, $"Expected oversell (<0), got {gate.AvailableStock}");
    }
}""",
            investigate_steps=[
                "در کد اولیه داخل متد `TryReserveAsync` دور بخش چک و `await Task.Delay(25, ct)` یک `lock (this) { ... }` بنویس و بیلد بگیر تا خطای کامپایل `CS1996` (ممنوعیت `await` درون `lock`) را مستقیم ببینی.",
                "در همان `TryReserveAsync` موقتاً فرض کن بین `if` و کسر، خطا پرتاب می‌شود: اگر آزادسازی قفل خارج از `finally` باشد درخواست‌های بعدی برای همیشه منتظر می‌مانند.",
            ],
            modify_task=(
                "در همان `AsyncStockGate` یک `SemaphoreSlim(1, 1)` اضافه کرده و `WaitAsync(ct)` و `finally { _gate.Release(); }` را پیاده کن تا موجودی دقیقاً `0` بماند و `CSJ23Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WalletLocker/WalletBalanceLocker.cs` و تست `tests/ShopCore.Tests/Features/Orders/WalletLocker/WalletBalanceLockerTests.cs` | "
                "در `ShopCore` سرویس `TryDebitAsync(decimal amount, CancellationToken ct)` را با `SemaphoreSlim(1, 1)` + `finally` بساز و با `dotnet test tests/ShopCore.Tests --filter WalletBalanceLockerTests` روی ۲۵ درخواست موازی سبز کن."
            ),
        ),
        make_lab(
            "CSJ23-LAB-03",
            "هجوم درخواست‌های هم‌زمان به کش غایب در `TariffSingleFlightCache`",
            "MicroLab",
            "TechniqueVsWithout",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/SingleFlight/TariffSingleFlightCache.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `TariffSingleFlightCache.GetOrLoadAsync`، متد `ConcurrentDictionary.GetOrAdd` هم‌زمان روی یک کلید غایب با ۱۵ درخواست موازی صدا زده می‌شود؛ کارخانه (`factory`) دقیقاً `1` بار اجرا می‌شود یا می‌تواند چندین بار اجرا شود؟",
            """using System;
using System.Collections.Concurrent;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SingleFlight;

public sealed class TariffSingleFlightCache
{
    private readonly ConcurrentDictionary<string, string> _cache = new();

    public async Task<string> GetOrLoadAsync(string key, Func<Task<string>> factory)
    {
        if (_cache.TryGetValue(key, out string? existing))
            return existing;

        string computed = await factory();
        return _cache.GetOrAdd(key, computed);
    }
}""",
            "چون تا پیش از اتمام `await factory()` کلید وارد کش نمی‌شود، همهٔ ۱۵ درخواست هم‌زمان `factory` را اجرا می‌کنند (`Cache Stampede`).",
            "",
            """using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.SingleFlight;

public sealed class TariffSingleFlightCache
{
    private readonly ConcurrentDictionary<string, Lazy<Task<string>>> _cache = new();

    public async Task<string> GetOrLoadAsync(string key, Func<Task<string>> factory)
    {
        var lazy = _cache.GetOrAdd(
            key,
            _ => new Lazy<Task<string>>(factory, LazyThreadSafetyMode.ExecutionAndPublication));
        try
        {
            return await lazy.Value;
        }
        catch
        {
            _cache.TryRemove(new KeyValuePair<string, Lazy<Task<string>>>(key, lazy));
            throw;
        }
    }
}""",
            """using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.SingleFlight;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SingleFlight;

public sealed class CSJ23Lab03Tests
{
    [Fact]
    public async Task LazyTaskCoalescesConcurrentMissesIntoSingleFactoryExecution()
    {
        var cache = new TariffSingleFlightCache();
        int executions = 0;

        string[] results = await Task.WhenAll(Enumerable.Range(0, 15).Select(_ =>
            cache.GetOrLoadAsync("tariff:v1", async () =>
            {
                Interlocked.Increment(ref executions);
                await Task.Delay(25);
                return "RATE-9%";
            })));

        Assert.Equal(1, executions);
        Assert.All(results, r => Assert.Equal("RATE-9%", r));
    }
}""",
            initial_tests="""using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.SingleFlight;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SingleFlight;

public sealed class CSJ23Lab03InitialTests
{
    [Fact]
    public async Task UncoalescedConcurrentMissesTriggerMultipleFactoryCalls()
    {
        var cache = new TariffSingleFlightCache();
        int executions = 0;

        await Task.WhenAll(Enumerable.Range(0, 10).Select(_ =>
            cache.GetOrLoadAsync("tariff:v1", async () =>
            {
                Interlocked.Increment(ref executions);
                await Task.Delay(25);
                return "RATE-9%";
            })));

        Assert.True(executions > 1, $"Expected Cache Stampede (>1 execution), got {executions}");
    }
}""",
            investigate_steps=[
                "در تست اولیه تعداد درخواست هم‌زمان را از `10` به `25` تغییر بده و مقدار `executions` را ببین تا افزایش هجوم ترافیکی را روی کارخانهٔ کش مشاهده کنی.",
                "موقتاً نوع کش را به `Lazy<Task<string>>` تغییر بده اما در شاخهٔ `catch` هیچ `TryRemove` نگذار و یک کارخانهٔ خطازا بفرست تا ببینی چرا خطای اول کش را برای تمام درخواست‌های بعدی مسموم نگه می‌دارد.",
            ],
            modify_task=(
                "در همان `TariffSingleFlightCache` دیکشنری را به `ConcurrentDictionary<string, Lazy<Task<string>>>` با `ExecutionAndPublication` و حذف در `catch` تبدیل کن تا `executions == 1` شده و `CSJ23Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ShippingSingleFlight/ShippingRateSingleFlight.cs` و تست `tests/ShopCore.Tests/Features/Orders/ShippingSingleFlight/ShippingRateSingleFlightTests.cs` | "
                "در `ShopCore` کش `GetRateAsync(string region, Func<Task<decimal>> loader)` را با `Lazy<Task<decimal>>` بساز و با `dotnet test tests/ShopCore.Tests --filter ShippingRateSingleFlightTests` اجرای تکی لودر و بازیابی پس از خطا را سبز کن."
            ),
        ),
        make_lab(
            "CSJ23-LAB-04",
            "ظرفیت صف تولیدکننده و مصرف‌کننده در `OrderChannelPipeline`",
            "CrisisLab",
            "ComparisonXY",
            16,
            4,
            "src/ShopCore.Api/Features/Orders/BoundedChannelQueue/OrderChannelPipeline.cs",
            [2],
            "فقط `.NET SDK` (`System.Threading.Channels`) و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderChannelPipeline.ProcessOrdersAsync` از `Channel.CreateUnbounded<int>()` استفاده شده است؛ اگر تولیدکننده بسیار سریع‌تر از مصرف‌کننده کار کند، آیا عمق صف در `MaxObservedDepth` به سقف `2` محدود می‌شود یا تمام ۸ سفارش در رم صف می‌کشند؟",
            """using System;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedChannelQueue;

public static class OrderChannelPipeline
{
    public static async Task<(int Count, int MaxObservedDepth)> ProcessOrdersAsync(int[] orders, int capacity)
    {
        var ch = Channel.CreateUnbounded<int>();
        foreach (int id in orders)
            await ch.Writer.WriteAsync(id);
        ch.Writer.Complete();

        int maxDepth = ch.Reader.Count;
        int count = 0;
        await foreach (int _ in ch.Reader.ReadAllAsync())
            count++;
        return (count, maxDepth);
    }
}""",
            "در `Channel.CreateUnbounded` هیچ Backpressure وجود ندارد و تمام ۸ آیتم بدون توقف در حافظه جمع می‌شوند (`MaxObservedDepth == 8`) که زیر فشار بالا به OOM می‌رسد.",
            "",
            """using System;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace ShopCore.Api.Features.Orders.BoundedChannelQueue;

public static class OrderChannelPipeline
{
    public static async Task<(int Count, int MaxObservedDepth)> ProcessOrdersAsync(int[] orders, int capacity)
    {
        var ch = Channel.CreateBounded<int>(new BoundedChannelOptions(capacity)
        {
            FullMode = BoundedChannelFullMode.Wait,
            SingleReader = true
        });

        int maxDepth = 0;
        var producer = Task.Run(async () =>
        {
            foreach (int id in orders)
            {
                await ch.Writer.WriteAsync(id);
                maxDepth = Math.Max(maxDepth, ch.Reader.Count);
            }
            ch.Writer.Complete();
        });

        int count = 0;
        await foreach (int _ in ch.Reader.ReadAllAsync())
        {
            await Task.Delay(5);
            count++;
        }

        await producer;
        return (count, maxDepth);
    }
}""",
            """using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedChannelQueue;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedChannelQueue;

public sealed class CSJ23Lab04Tests
{
    [Fact]
    public async Task BoundedChannelAppliesBackpressureAtConfiguredCapacity()
    {
        var (count, maxDepth) = await OrderChannelPipeline.ProcessOrdersAsync([1, 2, 3, 4, 5, 6, 7, 8], capacity: 2);
        Assert.Equal(8, count);
        Assert.InRange(maxDepth, 1, 2);
    }
}""",
            initial_tests="""using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.BoundedChannelQueue;
using Xunit;

namespace ShopCore.Tests.Features.Orders.BoundedChannelQueue;

public sealed class CSJ23Lab04InitialTests
{
    [Fact]
    public async Task UnboundedChannelQueuesAllItemsWithoutApplyingBackpressure()
    {
        var (count, maxDepth) = await OrderChannelPipeline.ProcessOrdersAsync([1, 2, 3, 4, 5, 6, 7, 8], capacity: 2);
        Assert.Equal(8, count);
        Assert.Equal(8, maxDepth);
    }
}""",
            investigate_steps=[
                "در کد اولیه خط `ch.Writer.Complete();` را موقتاً حذف کن و ببین چرا حلقهٔ `await foreach` مصرف‌کننده هیچ‌وقت تمام نمی‌شود (انتظار بی‌پایان).",
                "در تست `capacity = 2` نوع کانال را موقتاً به `Channel.CreateBounded<int>(new BoundedChannelOptions(2) { FullMode = BoundedChannelFullMode.DropOldest })` تغییر بده تا تفاوت انتظار (`Wait`) و ریزش پیام (`Drop`) را ببینی.",
            ],
            modify_task=(
                "در همان `OrderChannelPipeline.ProcessOrdersAsync` صف را با `Channel.CreateBounded<int>` همراه `BoundedChannelFullMode.Wait` و اجرای هم‌زمان تولیدکننده و مصرف‌کننده پیاده کن تا `MaxObservedDepth <= 2` شود و `CSJ23Lab04Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WebhookChannel/OrderWebhookChannel.cs` و تست `tests/ShopCore.Tests/Features/Orders/WebhookChannel/OrderWebhookChannelTests.cs` | "
                "در `ShopCore` پایپ‌لاین `OrderWebhookChannel` را با ظرفیت `3` و `ReadAllAsync` بساز و با `dotnet test tests/ShopCore.Tests --filter OrderWebhookChannelTests` حفظ سقف ظرفیت `3` و بسته‌شدن تمیز را سبز کن."
            ),
            failure_mode="صف `Unbounded` زیر ترافیک غیرقابل کنترل می‌تواند کل حافظهٔ کانتینر را مصرف کند.",
            tradeoff="`Channel.CreateBounded` بهترین ابزار بومی دات‌نت برای صف‌های درون‌حافظه‌ای با `Backpressure` است.",
        ),
    ],
    "CSJ24": [
        make_lab(
            "CSJ24-LAB-01",
            "فراخوانی تکراری روی `ValueTask<decimal>` در `ExchangeRateConsumer`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/ValueTaskContract/ExchangeRateConsumer.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ کلاس `ReusableRateValueTaskSource` شبیه‌ساز استخر بازیافتی `ManualResetValueTaskSourceCore` در Kestrel است؛ تمرکز تو فقط روی متد `ExchangeRateConsumer.DoubleRateAsync` است)",
            "در `ExchangeRateConsumer.DoubleRateAsync(rateTask)` روی یک `ValueTask<decimal>` متصل به `IValueTaskSource<decimal>` (بازیافتی) دو بار `await rateTask` نوشته شده است؛ در `await` دوم چه خطایی رخ می‌دهد؟",
            """using System;
using System.Threading.Tasks;
using System.Threading.Tasks.Sources;

namespace ShopCore.Api.Features.Orders.ValueTaskContract;

public sealed class ReusableRateValueTaskSource : IValueTaskSource<decimal>
{
    private ManualResetValueTaskSourceCore<decimal> _core;
    private bool _consumed;

    public ValueTask<decimal> CreateRateTask(decimal value)
    {
        _core.Reset();
        _consumed = false;
        _core.SetResult(value);
        return new ValueTask<decimal>(this, _core.Version);
    }

    public decimal GetResult(short token)
    {
        if (_consumed)
            throw new InvalidOperationException("Pool token version mismatch");
        _consumed = true;
        return _core.GetResult(token);
    }

    public ValueTaskSourceStatus GetStatus(short token) => _core.GetStatus(token);
    public void OnCompleted(Action<object?> continuation, object? state, short token, ValueTaskSourceOnCompletedFlags flags)
        => _core.OnCompleted(continuation, state, token, flags);
}

public static class ExchangeRateConsumer
{
    public static async Task<decimal> DoubleRateAsync(ValueTask<decimal> rateTask)
    {
        decimal first = await rateTask;
        decimal second = await rateTask;
        return first + second;
    }
}""",
            "`ValueTask` فقط یک‌بار قابل `await` شدن است؛ در `await` دوم نمونهٔ `IValueTaskSource` از قبل مصرف و منقضی شده و `InvalidOperationException` پرتاب می‌شود.",
            "",
            """using System;
using System.Threading.Tasks;
using System.Threading.Tasks.Sources;

namespace ShopCore.Api.Features.Orders.ValueTaskContract;

public sealed class ReusableRateValueTaskSource : IValueTaskSource<decimal>
{
    private ManualResetValueTaskSourceCore<decimal> _core;
    private bool _consumed;

    public ValueTask<decimal> CreateRateTask(decimal value)
    {
        _core.Reset();
        _consumed = false;
        _core.SetResult(value);
        return new ValueTask<decimal>(this, _core.Version);
    }

    public decimal GetResult(short token)
    {
        if (_consumed)
            throw new InvalidOperationException("Pool token version mismatch");
        _consumed = true;
        return _core.GetResult(token);
    }

    public ValueTaskSourceStatus GetStatus(short token) => _core.GetStatus(token);
    public void OnCompleted(Action<object?> continuation, object? state, short token, ValueTaskSourceOnCompletedFlags flags)
        => _core.OnCompleted(continuation, state, token, flags);
}

public static class ExchangeRateConsumer
{
    public static async Task<decimal> DoubleRateAsync(ValueTask<decimal> rateTask)
    {
        Task<decimal> safeTask = rateTask.AsTask();
        decimal first = await safeTask;
        decimal second = await safeTask;
        return first + second;
    }
}""",
            """using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.ValueTaskContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ValueTaskContract;

public sealed class CSJ24Lab01Tests
{
    [Fact]
    public async Task ConvertingValueTaskViaAsTaskAllowsSafeMultipleAwaits()
    {
        var source = new ReusableRateValueTaskSource();
        ValueTask<decimal> vt = source.CreateRateTask(1.5m);

        decimal doubled = await ExchangeRateConsumer.DoubleRateAsync(vt);
        Assert.Equal(3.0m, doubled);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.ValueTaskContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ValueTaskContract;

public sealed class CSJ24Lab01InitialTests
{
    [Fact]
    public async Task AwaitingValueTaskTwiceViolatesContractAndThrows()
    {
        var source = new ReusableRateValueTaskSource();
        ValueTask<decimal> vt = source.CreateRateTask(1.5m);

        await Assert.ThrowsAsync<InvalidOperationException>(() => ExchangeRateConsumer.DoubleRateAsync(vt));
    }
}""",
            investigate_steps=[
                "در تست اولیه به‌جای `source.CreateRateTask(1.5m)` مقدار `ValueTask.FromResult(1.5m)` بده و ببین چرا `ValueTask` ساخته‌شده با مقدار مستقیم حتی اگر دو بار await شود خطای استخر نمی‌دهد، اما به محض استفاده از `IValueTaskSource` سقوط می‌کند.",
                "در کد اولیه بعد از تبدیل با `.AsTask()` دوباره سراغ متغیر `rateTask` نرو؛ در تست چک کن اگر هم `.AsTask()` و هم `await rateTask` بنویسی باز همان خطای مصرف تکراری می‌افتد.",
            ],
            modify_task=(
                "در همان `ExchangeRateConsumer.DoubleRateAsync` با فراخوانی یک‌بارهٔ `rateTask.AsTask()` نتیجه را در `Task<decimal>` نگه‌دار و آن را مصرف کن تا `CSJ24Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CurrencyValueTask/CachedCurrencyRate.cs` و تست `tests/ShopCore.Tests/Features/Orders/CurrencyValueTask/CachedCurrencyRateTests.cs` | "
                "در `ShopCore` سرویس `SumPairAsync(ValueTask<decimal> a, ValueTask<decimal> b)` را با `.AsTask()` + `Task.WhenAll` بساز و با `dotnet test tests/ShopCore.Tests --filter CachedCurrencyRateTests` با دو `ReusableRateValueTaskSource` سبز کن."
            ),
        ),
        make_lab(
            "CSJ24-LAB-02",
            "پارس رشتهٔ هدر سفارش و تخصیص حافظه در `OrderHeaderSpanParser`",
            "MicroLab",
            "PerformanceBenchmark",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/SpanParsing/OrderHeaderSpanParser.cs",
            [1],
            "فقط `.NET SDK` (`System.Buffers`) و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از گرم‌کردن JIT استفاده می‌شود)",
            "در `OrderHeaderSpanParser.Parse(\"ORD:1054:PAID\")` متد `Split(':')` اجرا می‌شود؛ مقدار حافظهٔ تخصیص‌یافته صفر بایت است یا آرایه و رشته‌های جدید روی Heap می‌سازد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.SpanParsing;

public static class OrderHeaderSpanParser
{
    public static (bool Ok, int OrderNumber, bool IsPaid, long AllocatedBytes) Parse(string header)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string[] parts = header.Split(':');
        bool ok = parts.Length == 3 && parts[0] == "ORD" && int.TryParse(parts[1], out int orderNumber);
        orderNumber = parts.Length > 1 && int.TryParse(parts[1], out int parsed) ? parsed : 0;
        bool isPaid = ok && parts[2] == "PAID";
        return (ok, orderNumber, isPaid, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "`header.Split(':')` یک آرایهٔ `string[]` و ۳ رشتهٔ فرعی روی Heap می‌سازد (`AllocatedBytes > 0`).",
            "",
            """using System;
using System.Buffers;
using System.Globalization;

namespace ShopCore.Api.Features.Orders.SpanParsing;

public static class OrderHeaderSpanParser
{
    private static readonly SearchValues<char> DigitChars = SearchValues.Create("0123456789");

    public static (bool Ok, int OrderNumber, bool IsPaid, long AllocatedBytes) Parse(string header)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        ReadOnlySpan<char> line = header.AsSpan();
        int firstColon = line.IndexOf(':');
        if (firstColon <= 0 || !line[..firstColon].Equals("ORD", StringComparison.Ordinal))
            return (false, 0, false, GC.GetAllocatedBytesForCurrentThread() - before);

        ReadOnlySpan<char> rest = line[(firstColon + 1)..];
        int secondColon = rest.IndexOf(':');
        if (secondColon <= 0)
            return (false, 0, false, GC.GetAllocatedBytesForCurrentThread() - before);

        ReadOnlySpan<char> numberSpan = rest[..secondColon];
        if (numberSpan.ContainsAnyExcept(DigitChars) ||
            !int.TryParse(numberSpan, NumberStyles.None, CultureInfo.InvariantCulture, out int orderNumber))
            return (false, 0, false, GC.GetAllocatedBytesForCurrentThread() - before);

        bool isPaid = rest[(secondColon + 1)..].Equals("PAID", StringComparison.Ordinal);
        return (true, orderNumber, isPaid, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using ShopCore.Api.Features.Orders.SpanParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SpanParsing;

public sealed class CSJ24Lab02Tests
{
    [Fact]
    public void ReadOnlySpanAndSearchValuesParseWithZeroHeapAllocation()
    {
        _ = OrderHeaderSpanParser.Parse("ORD:1054:PAID");
        var (ok, num, paid, alloc) = OrderHeaderSpanParser.Parse("ORD:1054:PAID");

        Assert.True(ok);
        Assert.Equal(1054, num);
        Assert.True(paid);
        Assert.Equal(0, alloc);
        Assert.False(OrderHeaderSpanParser.Parse("BAD:12").Ok);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.SpanParsing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.SpanParsing;

public sealed class CSJ24Lab02InitialTests
{
    [Fact]
    public void StringSplitAllocatesArrayAndSubstringsOnEveryCall()
    {
        _ = OrderHeaderSpanParser.Parse("ORD:1054:PAID");
        var (ok, num, paid, alloc) = OrderHeaderSpanParser.Parse("ORD:1054:PAID");

        Assert.True(ok);
        Assert.Equal(1054, num);
        Assert.True(paid);
        Assert.True(alloc > 100, $"Expected >100 bytes Heap allocation from Split, got {alloc}");
    }
}""",
            investigate_steps=[
                "در تست اولیه یک کلاس با فیلد `private ReadOnlySpan<char> _slice;` یا یک متد `async` با پارامتر `ReadOnlySpan<char>` بنویس و بیلد بگیر تا محدودیت کامپایلری `ref struct` روی `Heap` و آن‌سوی `await` را مستقیم ببینی.",
                "در کد اولیه `header.Split(':')` را با `header.AsSpan()` مقایسه کن؛ چرا `header.Split` در هر بار صدا زدن هم آرایه و هم ۳ رشتهٔ مجزا روی Heap می‌سازد؟",
            ],
            modify_task=(
                "در همان `OrderHeaderSpanParser.Parse` پارس را با `ReadOnlySpan<char>`، `IndexOf(':')`، برش `Slice`/Range و `SearchValues<char>` بنویس تا تخصیص دقیقاً `0` بایت شود و `CSJ24Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/KeyValueSpan/KeyValueHeaderParser.cs` و تست `tests/ShopCore.Tests/Features/Orders/KeyValueSpan/KeyValueHeaderParserTests.cs` | "
                "در `ShopCore` متد `TryParsePair(ReadOnlySpan<char> line, out ReadOnlySpan<char> key, out ReadOnlySpan<char> value)` را بدون تخصیص رشته بساز و با `dotnet test tests/ShopCore.Tests --filter KeyValueHeaderParserTests` با صفر بایت تخصیص سبز کن."
            ),
        ),
        make_lab(
            "CSJ24-LAB-03",
            "ارزیابی الگوی توکن سفارش و مصرف حافظه در `OrderTokenRegex`",
            "MicroLab",
            "PerformanceBenchmark",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/GeneratedRegex/OrderTokenRegex.cs",
            [1],
            "فقط `.NET SDK` (`System.Text.RegularExpressions`) و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از گرم‌کردن JIT استفاده می‌شود)",
            "در `OrderTokenRegex.Validate(\"ORD:1054:PAID\")` درون متد `new Regex(...)` بدون تنظیم Timeout ساخته می‌شود؛ آیا در تکرار `50`تایی تخصیص حافظه ناچیز می‌ماند یا صدها کیلوبایت برای ساخت مکرر موتور Regex مصرف می‌شود؟",
            """using System;
using System.Text.RegularExpressions;

namespace ShopCore.Api.Features.Orders.GeneratedRegex;

public static partial class OrderTokenRegex
{
    public static (bool IsMatch, long AllocatedBytes) Validate(string input, int rounds = 1)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        bool match = false;
        for (int i = 0; i < rounds; i++)
            match = new Regex("^ORD:[0-9]+:(?:PAID|PENDING)$").IsMatch(input);
        return (match, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "ساخت مکرر `new Regex(...)` در هر اجرا موتور Regex را از نو می‌سازد (`~200 KB` در ۵۰ بار اجرا) و نبود `matchTimeout` خطر حملهٔ `ReDoS` دارد.",
            "",
            """using System;
using System.Text.RegularExpressions;

namespace ShopCore.Api.Features.Orders.GeneratedRegex;

public static partial class OrderTokenRegex
{
    [GeneratedRegex("^ORD:[0-9]+:(?:PAID|PENDING)$", RegexOptions.None, matchTimeoutMilliseconds: 50)]
    public static partial Regex ValidTokenPattern();

    public static (bool IsMatch, long AllocatedBytes) Validate(string input, int rounds = 1)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        bool match = false;
        Regex pattern = ValidTokenPattern();
        ReadOnlySpan<char> span = input.AsSpan();
        for (int i = 0; i < rounds; i++)
            match = pattern.IsMatch(span);
        return (match, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using System;
using ShopCore.Api.Features.Orders.GeneratedRegex;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GeneratedRegex;

public sealed class CSJ24Lab03Tests
{
    [Fact]
    public void GeneratedRegexMatchesWithTimeoutAndDramaticallyLowerAllocation()
    {
        _ = OrderTokenRegex.Validate("ORD:1054:PAID", 2);
        var (ok, alloc) = OrderTokenRegex.Validate("ORD:1054:PAID", 50);

        Assert.True(ok);
        Assert.True(alloc < 10_000, $"Expected <10KB with compiled GeneratedRegex, got {alloc}");
        Assert.Equal(TimeSpan.FromMilliseconds(50), OrderTokenRegex.ValidTokenPattern().MatchTimeout);
        Assert.False(OrderTokenRegex.Validate("BAD-FORMAT").IsMatch);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.GeneratedRegex;
using Xunit;

namespace ShopCore.Tests.Features.Orders.GeneratedRegex;

public sealed class CSJ24Lab03InitialTests
{
    [Fact]
    public void InlineNewRegexAllocatesRepeatedEngineState()
    {
        _ = OrderTokenRegex.Validate("ORD:1054:PAID", 1);
        var (ok, alloc) = OrderTokenRegex.Validate("ORD:1054:PAID", 50);

        Assert.True(ok);
        Assert.True(alloc >= 50_000, $"Expected >=50KB repeated Regex construction allocation, got {alloc}");
    }
}""",
            investigate_steps=[
                "در کد اولیه `new Regex(...)` را به یک فیلد `private static readonly Regex SharedRegex = new(..., TimeSpan.FromMilliseconds(50));` منتقل کن و تست را بزن تا تفاوت ساخت هر بار در برابر `[GeneratedRegex]` را ببینی.",
                "در تست اولیه یک Regex مستعد backtracking مثل `^(a+)+$` را روی `new string('a', 25) + \"!\"` یک بار بدون Timeout و بار دیگر با `TimeSpan.FromMilliseconds(50)` اجرا کن تا پرتاب `RegexMatchTimeoutException` ضد ReDoS را ببینی.",
            ],
            modify_task=(
                "در همان کلاس `partial` یک متد `[GeneratedRegex(\"^ORD:[0-9]+:(?:PAID|PENDING)$\", RegexOptions.None, matchTimeoutMilliseconds: 50)]` تعریف کن و از `pattern.IsMatch(input.AsSpan())` داخل `Validate` استفاده کن تا `CSJ24Lab03Tests` زیر ۱۰ کیلوبایت و با Timeout ۵۰ms سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/SkuPattern/SkuPatternGuard.cs` و تست `tests/ShopCore.Tests/Features/Orders/SkuPattern/SkuPatternGuardTests.cs` | "
                "در `ShopCore` اعتبارسنج `SkuPatternGuard` را با `[GeneratedRegex]` و تایم‌اوت ۵۰ms بساز و با `dotnet test tests/ShopCore.Tests --filter SkuPatternGuardTests` کاهش تخصیص و MatchTimeout را سبز کن."
            ),
        ),
        make_lab(
            "CSJ24-LAB-04",
            "نرمال‌سازی کانال و عضو الحاقی Span در `OrderChannelSyntax`",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            4,
            "src/ShopCore.Api/Features/Orders/CSharp14Syntax/OrderChannelSyntax.cs",
            [2],
            "فقط `.NET SDK` (.NET 10 / C# 14) و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderChannelSyntax` مقدار `NormalizedChannel` هیچ نرمال‌سازی روی ورودی انجام نمی‌دهد و `HasOrdPrefix(string value)` مجبور به پذیرش `string` است؛ برای یک متن با فاصلهٔ اضافه یا یک `ReadOnlySpan<char>` چه اتفاقی می‌افتد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.CSharp14Syntax;

public sealed class OrderChannelSyntax
{
    public string NormalizedChannel { get; set; } = "API";
}

public static class OrderSpanPrefixExtensions
{
    public static bool HasOrdPrefix(string value)
        => value.StartsWith("ORD:", StringComparison.Ordinal);
}""",
            "`NormalizedChannel` متن با فاصله و حروف کوچک را دست‌نخورده ذخیره می‌کند و `HasOrdPrefix` روی `ReadOnlySpan<char>` در دسترس نیست.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.CSharp14Syntax;

public sealed class OrderChannelSyntax
{
    public string NormalizedChannel
    {
        get;
        set => field = value.Trim().ToUpperInvariant();
    } = "API";
}

public static class OrderSpanPrefixExtensions
{
    extension(ReadOnlySpan<char> line)
    {
        public bool HasOrdPrefix => line.StartsWith("ORD:", StringComparison.Ordinal);
    }
}""",
            """using System;
using ShopCore.Api.Features.Orders.CSharp14Syntax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CSharp14Syntax;

public sealed class CSJ24Lab04Tests
{
    [Fact]
    public void FieldKeywordAndSpanExtensionPropertyWorkInCSharp14()
    {
        var syntax = new OrderChannelSyntax { NormalizedChannel = "  web-checkout  " };
        Assert.Equal("WEB-CHECKOUT", syntax.NormalizedChannel);
        Assert.True("ORD:901".AsSpan().HasOrdPrefix);
        Assert.False("PAY:901".AsSpan().HasOrdPrefix);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.CSharp14Syntax;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CSharp14Syntax;

public sealed class CSJ24Lab04InitialTests
{
    [Fact]
    public void AutoPropertyWithoutFieldSetterRetainsUntrimmedLowercaseValue()
    {
        var syntax = new OrderChannelSyntax { NormalizedChannel = "  web-checkout  " };
        Assert.Equal("  web-checkout  ", syntax.NormalizedChannel);
        Assert.True(OrderSpanPrefixExtensions.HasOrdPrefix("ORD:901"));
    }
}""",
            investigate_steps=[
                "در کد اولیه به جای `get; set;` یک setter با کلمهٔ `field` بنویس و نام متغیر محلی همنامِ مثلاً `string field = \"x\";` را کنارش امتحان کن تا اولویت کلیدواژهٔ زمینه‌ای `field` در C# 14 را ببینی.",
                "در کد اولیه متد `OrderSpanPrefixExtensions.HasOrdPrefix` را روی `\"ORD:901\".AsSpan()` صدا بزن و خطای کامپایل را ببین؛ سپس با تعریف کلاسیک `this ReadOnlySpan<char>` آزمایش کن چرا بدون بلوک `extension(ReadOnlySpan<char>)` نمی‌توان Property الحاقی روی Span نوشت.",
            ],
            modify_task=(
                "در همان فایل `OrderChannelSyntax.cs` setter ویژگی `NormalizedChannel` را با `field = value.Trim().ToUpperInvariant()` بنویس و `OrderSpanPrefixExtensions` را با بلوک C# 14 `extension(ReadOnlySpan<char> line)` پیاده کن تا `CSJ24Lab04Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CouponInput/CouponInputModel.cs` و تست `tests/ShopCore.Tests/Features/Orders/CouponInput/CouponInputModelTests.cs` | "
                "در `ShopCore` مدل `CouponInput` را با نرمال‌سازی `field` در `set` و یک Property الحاقی روی `ReadOnlySpan<char>` بساز و با `dotnet test tests/ShopCore.Tests --filter CouponInputModelTests` سبز کن."
            ),
        ),
    ],
}
