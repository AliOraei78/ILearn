"""Upgraded single-concept PRIMM labs for CSJ13..CSJ17 (Phase 3)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_CSJ13_17: dict[str, list[dict]] = {
    "CSJ13": [
        make_lab(
            "CSJ13-LAB-02",
            "ماندگاری شیء عضوِ رویداد پس از پایان مصرف در `OrderNotificationBus`",
            "CrisisLab",
            "BugAndFix",
            18,
            1,
            "src/ShopCore.Api/Features/Orders/StaticEventLeak/OrderNotificationBus.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس؛ `[MethodImpl(MethodImplOptions.NoInlining)]` مانع زنده ماندن متغیر محلی روی پشتهٔ متد تست و `GC.WaitForPendingFinalizers()` منتظر تمام شدن آزادسازی پس از جمع‌آوری می‌شود)",
            "در `OrderObserver` هنگام ساخته شدن روی رویداد ایستای `OrderNotificationBus.OrderAlert` عضویت (`+=`) ثبت می‌شود؛ اگر شیء `OrderObserver` بدون لغو عضویت از متد خارج شود و جمع‌آوری زباله (GC) اجرا گردد، آیا شیء از حافظه آزاد می‌شود؟",
            """using System;

namespace ShopCore.Api.Features.Orders.StaticEventLeak;

public static class OrderNotificationBus
{
    public static event Action<string>? OrderAlert;
    public static void Emit(string msg) => OrderAlert?.Invoke(msg);
    public static void Detach(Action<string> handler) => OrderAlert -= handler;
}

public sealed class OrderObserver
{
    public OrderObserver() => OrderNotificationBus.OrderAlert += OnAlert;
    private void OnAlert(string msg) { }
}""",
            "`WeakReference.IsAlive` همچنان `true` می‌ماند؛ زیرا فیلد ایستای `OrderAlert` یک `GC Root` است که مرجع `_target` داخل delegate را تا پایان عمر برنامه زنده نگه می‌دارد.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.StaticEventLeak;

public static class OrderNotificationBus
{
    public static event Action<string>? OrderAlert;
    public static void Emit(string msg) => OrderAlert?.Invoke(msg);
    public static void Detach(Action<string> handler) => OrderAlert -= handler;
}

public sealed class OrderObserver : IDisposable
{
    private bool _disposed;
    public OrderObserver() => OrderNotificationBus.OrderAlert += OnAlert;
    private void OnAlert(string msg) { }

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        OrderNotificationBus.Detach(OnAlert);
    }
}""",
            """using System;
using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.StaticEventLeak;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticEventLeak;

public sealed class CSJ13Lab02Tests
{
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference CreateAndDispose()
    {
        using var observer = new OrderObserver();
        return new WeakReference(observer);
    }

    [Fact]
    public void DisposingObserverDetachesStaticEventAndAllowsGcCollection()
    {
        var weakRef = CreateAndDispose();
        GC.Collect();
        GC.WaitForPendingFinalizers();
        GC.Collect();

        Assert.False(weakRef.IsAlive);
        OrderNotificationBus.Emit("ok");
    }
}""",
            initial_tests="""using System;
using System.Runtime.CompilerServices;
using ShopCore.Api.Features.Orders.StaticEventLeak;
using Xunit;

namespace ShopCore.Tests.Features.Orders.StaticEventLeak;

public sealed class CSJ13Lab02InitialTests
{
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference CreateWithoutUnsubscribe()
    {
        var observer = new OrderObserver();
        return new WeakReference(observer);
    }

    [Fact]
    public void StaticEventRootKeepsDetachedScopeObserverAliveAcrossGc()
    {
        var weakRef = CreateWithoutUnsubscribe();
        GC.Collect();
        GC.WaitForPendingFinalizers();
        GC.Collect();

        Assert.True(weakRef.IsAlive);
    }
}""",
            investigate_steps=[
                "در تست اولیه خط `OrderNotificationBus.OrderAlert += ...` را از سازندهٔ `OrderObserver` موقتاً بردار و تست را اجرا کن تا ببینی به محض نبود مرجع از فیلد `static`، چگونه `weakRef.IsAlive` فوراً `false` می‌شود.",
                "از `MethodImplOptions.NoInlining` صفت را موقتاً بردار تا ببینی در حالت Debug چرا متغیر محلی داخل متد صدا زننده می‌تواند عمر یک شیء را تا پایان تست نگه دارد.",
            ],
            modify_task=(
                "در همان `OrderObserver` قرارداد `IDisposable` را پیاده کن تا در `Dispose()` متد `OrderNotificationBus.Detach(OnAlert)` اجرا شده و پس از `using` شیء در تست `CSJ13Lab02Tests` آزاد (`IsAlive == false`) شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/StockAlerts/InventoryAlertListener.cs` و تست `tests/ShopCore.Tests/Features/Orders/StockAlerts/InventoryAlertListenerTests.cs` | "
                "در `ShopCore` ناظر `InventoryAlertListener : IDisposable` روی رویداد ایستای `StockSignalHub` بساز و با `dotnet test tests/ShopCore.Tests --filter InventoryAlertListenerTests` و `WeakReference` آزادشدن پس از `GC.Collect()` را سبز کن."
            ),
            failure_mode="فراموشی `-=` در سرویس‌های `Scoped` متصل به رویدادهای `Singleton`/`static` نشت تدریجی RAM و خطای OOM می‌سازد.",
            tradeoff="استفاده از `using` / `IDisposable` برای اشتراک‌های کوتاه‌عمر ساده‌ترین و قطعی‌ترین دفاع در برابر نشت رویداد است.",
        ),
        make_lab(
            "CSJ13-LAB-01",
            "سنجش تخصیص حافظه برای بافرهای ۱۰۰ کیلوبایتی در `ExportBufferLoader`",
            "MicroLab",
            "PerformanceBenchmark",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/LohPooling/ExportBufferLoader.cs",
            [0, 2],
            "فقط `.NET SDK` (`System.Buffers`) و `xunit` (بدون Docker و دیتابیس؛ `GC.GetAllocatedBytesForCurrentThread()` بایت‌های اختصاص‌یافته در نخ جاری را می‌شمارد)",
            "در `ExportBufferLoader.SumAllocations(rounds: 20, payloadSize: 100_000)` هر دور یک `new byte[payloadSize]` می‌سازد؛ آرایه‌های ۱۰۰ کیلوبایتی مستقیم کجا می‌روند و کل بایت تخصیص‌یافته زیر `4096` است یا بالای `2_000_000`؟",
            """using System;

namespace ShopCore.Api.Features.Orders.LohPooling;

public static class ExportBufferLoader
{
    public static (int Sum, long AllocatedBytes) SumAllocations(int rounds, int payloadSize = 100_000)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        int sum = 0;
        for (int i = 0; i < rounds; i++)
        {
            byte[] buf = new byte[payloadSize];
            buf[0] = 1;
            sum += buf[0];
        }
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "آرایهٔ بالای ۸۵٬۰۰۰ بایت مستقیم وارد `LOH` می‌شود؛ پس ۲۰ تکرار بیش از ۲ مگابایت روی `LOH` تخصیص می‌دهد و فشار GC و Fragmentation ایجاد می‌کند.",
            "",
            """using System;
using System.Buffers;

namespace ShopCore.Api.Features.Orders.LohPooling;

public static class ExportBufferLoader
{
    public static (int Sum, long AllocatedBytes) SumAllocations(int rounds, int payloadSize = 100_000)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        int sum = 0;
        for (int i = 0; i < rounds; i++)
        {
            byte[] rented = ArrayPool<byte>.Shared.Rent(payloadSize);
            try
            {
                Span<byte> slice = rented.AsSpan(0, payloadSize);
                slice[0] = 1;
                sum += slice[0];
            }
            finally
            {
                ArrayPool<byte>.Shared.Return(rented, clearArray: true);
            }
        }
        return (sum, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using ShopCore.Api.Features.Orders.LohPooling;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LohPooling;

public sealed class CSJ13Lab01Tests
{
    [Fact]
    public void ArrayPoolReusesBufferWithMinimalAllocationAfterWarmup()
    {
        _ = ExportBufferLoader.SumAllocations(2);
        var (sum, allocated) = ExportBufferLoader.SumAllocations(20);

        Assert.Equal(20, sum);
        Assert.True(allocated < 4096, $"Expected <4KB pooled overhead, got {allocated}");
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.LohPooling;
using Xunit;

namespace ShopCore.Tests.Features.Orders.LohPooling;

public sealed class CSJ13Lab01InitialTests
{
    [Fact]
    public void DirectLargeByteArrayAllocationsHitLohEveryIteration()
    {
        var (sum, allocated) = ExportBufferLoader.SumAllocations(20);
        Assert.Equal(20, sum);
        Assert.True(allocated >= 2_000_000, $"Expected >=2MB LOH allocation, got {allocated}");
    }
}""",
            investigate_steps=[
                "در کد اولیه عدد `payloadSize` را یک بار به `80_000` (زیر مرز ۸۵ کیلوبایت، نسل صفر `Gen0`) و بار دیگر به `100_000` (`LOH`) تغییر بده و ببین تخصیص آرایه در ۲۰ تکرار چگونه تغییر می‌کند (`GC.GetGeneration(buf)` را در هر دو حالت چک کن).",
                "در تست اولیه `rounds` را از `20` به `40` دو برابر کن و عدد `AllocatedBytes` را ببین؛ هر بار اجرای حلقه دقیقاً یک بافر جدید روی LOH تحمیل می‌کند.",
            ],
            modify_task=(
                "در همان `ExportBufferLoader.SumAllocations` تخصیص مستقیم آرایه را با `ArrayPool<byte>.Shared.Rent(payloadSize)`، برش `AsSpan(0, payloadSize)` و بازگردانی درون `finally` (همراه `clearArray: true`) جایگزین کن تا `CSJ13Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CsvChunk/CsvChunkEncoder.cs` و تست `tests/ShopCore.Tests/Features/Orders/CsvChunk/CsvChunkEncoderTests.cs` | "
                "در `ShopCore` سرویس `EncodeToPooledCount(ReadOnlySpan<byte> input)` را با `ArrayPool<byte>.Shared` بساز و با `dotnet test tests/ShopCore.Tests --filter CsvChunkEncoderTests` تکرار ۲۰ مرحله‌ای زیر `4096` بایت را سبز کن."
            ),
        ),
    ],
    "CSJ14": [
        make_lab(
            "CSJ14-LAB-01",
            "رفتار تکرار `Dispose()` و فراخوانی متد در `ReceiptWriter`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/DisposeIdempotency/ReceiptWriter.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `ReceiptWriter` اگر پس از یک‌بار `Dispose()`، متد `Dispose()` برای بار دوم صدا زده شود یا `WriteLine` فراخوانی گردد، کد فعلی چه واکنشی نشان می‌دهد؟",
            """using System;

namespace ShopCore.Api.Features.Orders.DisposeIdempotency;

public sealed class ReceiptWriter : IDisposable
{
    public int CleanupCount { get; private set; }
    public void WriteLine(string line) { }

    public void Dispose()
    {
        CleanupCount++;
        if (CleanupCount > 1)
            throw new InvalidOperationException("Double dispose failure");
    }
}""",
            "فراخوانی دوم `Dispose()` استثنای `InvalidOperationException` پرتاب می‌کند، در حالی که طبق قرارداد استاندارد `IDisposable` تکرار `Dispose()` باید بدون خطا (Idempotent) باشد و تنها عملیات پس از آن `ObjectDisposedException` بدهند.",
            "",
            """using System;

namespace ShopCore.Api.Features.Orders.DisposeIdempotency;

public sealed class ReceiptWriter : IDisposable
{
    private bool _disposed;
    public int CleanupCount { get; private set; }

    public void WriteLine(string line)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
    }

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        CleanupCount++;
    }
}""",
            """using System;
using ShopCore.Api.Features.Orders.DisposeIdempotency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposeIdempotency;

public sealed class CSJ14Lab01Tests
{
    [Fact]
    public void DisposeIsIdempotentAndPostDisposeCallThrowsObjectDisposed()
    {
        var writer = new ReceiptWriter();
        writer.WriteLine("ORD-1");
        writer.Dispose();
        writer.Dispose();

        Assert.Equal(1, writer.CleanupCount);
        Assert.Throws<ObjectDisposedException>(() => writer.WriteLine("ORD-2"));
    }
}""",
            initial_tests="""using System;
using ShopCore.Api.Features.Orders.DisposeIdempotency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposeIdempotency;

public sealed class CSJ14Lab01InitialTests
{
    [Fact]
    public void SecondDisposeThrowsUnexpectedInvalidOperation()
    {
        var writer = new ReceiptWriter();
        writer.Dispose();
        Assert.Throws<InvalidOperationException>(() => writer.Dispose());
    }
}""",
            investigate_steps=[
                "در کد اولیه فرض کن دو شیء `Stream` و `StreamWriter` به صورت تو در تو در بلوک `using` قرار دارند و خودکار هر دو `Dispose` می‌شوند؛ در تست `writer.Dispose()` را ۲ بار صدا بزن تا علت شکست با `InvalidOperationException` را ببینی.",
                "بعد از `writer.Dispose()` یک فراخوانی `writer.WriteLine(\"ORD-2\")` بگذار تا ببینی بدون گارد `_disposed` کد روی منبع آزادشده بدون هشدار اجرا می‌شود.",
            ],
            modify_task=(
                "در همان `ReceiptWriter` فیلد `_disposed` را اضافه کن تا `Dispose()` فقط در بار اول پاک‌سازی را انجام دهد و `WriteLine` بعد از بسته شدن `ObjectDisposedException` پرتاب کند، تا `CSJ14Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/AuditLog/AuditLogBuffer.cs` و تست `tests/ShopCore.Tests/Features/Orders/AuditLog/AuditLogBufferTests.cs` | "
                "در `ShopCore` کلاس `AuditLogBuffer : IDisposable` بساز و با `dotnet test tests/ShopCore.Tests --filter AuditLogBufferTests` تکرار بی‌خطای `Dispose` و پرتاب `ObjectDisposedException` در `Append` را سبز کن."
            ),
        ),
        make_lab(
            "CSJ14-LAB-02",
            "رفتار مسیر Finalizer و منابع مدیریت‌شده در `ManagedBufferHolder`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/DisposePattern/ManagedBufferHolder.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `ManagedBufferHolder` هنگام فراخوانی `SimulateGcFinalizerOnly()` (که مسیر فراخوانی نهایی‌کننده را با `Dispose(disposing: false)` شبیه‌سازی می‌کند)، آیا شاخهٔ فعلی به فیلد مدیریت‌شدهٔ `_managedBuffer` دست می‌زند؟",
            """using System;
using System.IO;

namespace ShopCore.Api.Features.Orders.DisposePattern;

public class ManagedBufferHolder : IDisposable
{
    private MemoryStream? _managedBuffer = new();
    public bool ManagedDisposed { get; private set; }
    public bool UnmanagedFreed { get; private set; }

    ~ManagedBufferHolder() => Dispose(disposing: false);

    public void Dispose() => Dispose(disposing: true);

    protected virtual void Dispose(bool disposing)
    {
        _managedBuffer?.Dispose();
        _managedBuffer = null;
        ManagedDisposed = true;
        UnmanagedFreed = true;
    }

    public void SimulateGcFinalizerOnly() => Dispose(disposing: false);
}""",
            "در شاخهٔ `disposing == false` هم به اشتباه `_managedBuffer.Dispose()` صدا زده می‌شود (`ManagedDisposed == true`) که در زمان اجرای واقعی `~Finalizer` ناامن است؛ علاوه بر این `GC.SuppressFinalize(this)` نیز جا افتاده است.",
            "",
            """using System;
using System.IO;

namespace ShopCore.Api.Features.Orders.DisposePattern;

public class ManagedBufferHolder : IDisposable
{
    private bool _disposed;
    private MemoryStream? _managedBuffer = new();
    public bool ManagedDisposed { get; private set; }
    public bool UnmanagedFreed { get; private set; }

    ~ManagedBufferHolder() => Dispose(disposing: false);

    public void Dispose()
    {
        Dispose(disposing: true);
        GC.SuppressFinalize(this);
    }

    protected virtual void Dispose(bool disposing)
    {
        if (_disposed) return;
        _disposed = true;
        if (disposing)
        {
            _managedBuffer?.Dispose();
            _managedBuffer = null;
            ManagedDisposed = true;
        }
        UnmanagedFreed = true;
    }

    public void SimulateGcFinalizerOnly() => Dispose(disposing: false);
}""",
            """using ShopCore.Api.Features.Orders.DisposePattern;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposePattern;

public sealed class CSJ14Lab02Tests
{
    [Fact]
    public void DisposeBoolTouchesManagedOnlyWhenDisposingIsTrue()
    {
        var finalizerOnly = new ManagedBufferHolder();
        finalizerOnly.SimulateGcFinalizerOnly();
        Assert.False(finalizerOnly.ManagedDisposed);
        Assert.True(finalizerOnly.UnmanagedFreed);

        using var normal = new ManagedBufferHolder();
        normal.Dispose();
        Assert.True(normal.ManagedDisposed);
        Assert.True(normal.UnmanagedFreed);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.DisposePattern;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposePattern;

public sealed class CSJ14Lab02InitialTests
{
    [Fact]
    public void MissingDisposingCheckTouchesManagedFieldFromFinalizerPath()
    {
        var finalizerOnly = new ManagedBufferHolder();
        finalizerOnly.SimulateGcFinalizerOnly();
        Assert.True(finalizerOnly.ManagedDisposed);
    }
}""",
            investigate_steps=[
                "در تست اولیه بعد از `finalizerOnly.SimulateGcFinalizerOnly()` متد `SimulateGcFinalizerOnly()` را دوباره صدا بزن؛ بدون فیلد `_disposed` مسیر پاک‌سازی چند بار اجرا می‌شود.",
                "در کد اولیه destructor `~ManagedBufferHolder()` وجود دارد اما `GC.SuppressFinalize(this)` در `Dispose()` نیست؛ چک کن چرا وجود destructor حتی پس از `using` شیء را به صف `Finalizer` می‌فرستد و از `Gen0` بیرون می‌کشد.",
            ],
            modify_task=(
                "در همان `ManagedBufferHolder` گارد `if (disposing)` را دور آزادسازی `_managedBuffer` و `GC.SuppressFinalize(this)` را در `Dispose()` قرار بده تا `CSJ14Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/NativeHandle/NativeHandleWrapper.cs` و تست `tests/ShopCore.Tests/Features/Orders/NativeHandle/NativeHandleWrapperTests.cs` | "
                "در `ShopCore` کلاس `NativeHandleWrapper` را با `Dispose(bool disposing)` و `GC.SuppressFinalize(this)` بساز و با `dotnet test tests/ShopCore.Tests --filter NativeHandleWrapperTests` هر دو مسیر `Dispose()` و `SimulateGcFinalizerOnly()` را سبز کن."
            ),
            failure_mode="دسترسی به اشیای مدیریت‌شده از داخل `~Finalizer` می‌تواند با موجودیتی مواجه شود که پیش‌تر Finalize شده است.",
            tradeoff="در کد مدرن دات‌نت، پیچیدن هندل OS درون `SafeHandle` از نوشتن دستی `~Finalizer` در کلاس‌های `sealed` بی‌نیازت می‌کند.",
        ),
    ],
    "CSJ15": [
        make_lab(
            "CSJ15-LAB-01",
            "سریالایز کردن گراف دوطرفهٔ سفارش با `OrderGraphSerializer`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/JsonCycle/OrderGraphSerializer.cs",
            [0],
            "فقط `.NET SDK` (`System.Text.Json`) و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderGraphSerializer.SerializeOrder` شیء `CircularOrder` شامل `CircularItem` است که دوباره به `CircularOrder` اشاره دارد؛ خروجی `JsonSerializer.Serialize(order)` چیست؟",
            """using System.Collections.Generic;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonCycle;

public sealed class CircularOrder { public int Id { get; set; } public List<CircularItem> Items { get; set; } = []; }
public sealed class CircularItem { public int Id { get; set; } public CircularOrder? Order { get; set; } }

public static class OrderGraphSerializer
{
    public static string SerializeOrder(CircularOrder order)
        => JsonSerializer.Serialize(order);
}""",
            "فراخوانی `JsonSerializer.Serialize(order)` چرخهٔ نامتناهی ارجاع را تشخیص داده و استثنای `JsonException` پرتاب می‌کند.",
            "",
            """using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonCycle;

public sealed class CircularOrder { public int Id { get; set; } public List<CircularItem> Items { get; set; } = []; }
public sealed class CircularItem { public int Id { get; set; } public CircularOrder? Order { get; set; } }
public sealed record OrderSummaryDto(int Id, int[] ItemIds);

public static class OrderGraphSerializer
{
    public static string SerializeOrder(CircularOrder order)
    {
        var dto = new OrderSummaryDto(order.Id, order.Items.Select(i => i.Id).ToArray());
        return JsonSerializer.Serialize(dto);
    }
}""",
            """using ShopCore.Api.Features.Orders.JsonCycle;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonCycle;

public sealed class CSJ15Lab01Tests
{
    [Fact]
    public void FlatDtoProjectionSerializesCleanlyWithoutObjectCycle()
    {
        var order = new CircularOrder { Id = 7 };
        order.Items.Add(new CircularItem { Id = 99, Order = order });

        string json = OrderGraphSerializer.SerializeOrder(order);
        Assert.Equal("{\\\"Id\\\":7,\\\"ItemIds\\\":[99]}", json);
    }
}""",
            initial_tests="""using System.Text.Json;
using ShopCore.Api.Features.Orders.JsonCycle;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonCycle;

public sealed class CSJ15Lab01InitialTests
{
    [Fact]
    public void BidirectionalEntityReferenceThrowsJsonCycleException()
    {
        var order = new CircularOrder { Id = 7 };
        order.Items.Add(new CircularItem { Id = 99, Order = order });

        Assert.Throws<JsonException>(() => OrderGraphSerializer.SerializeOrder(order));
    }
}""",
            investigate_steps=[
                "در کد اولیه یک `new JsonSerializerOptions { ReferenceHandler = ReferenceHandler.IgnoreCycles }` به `Serialize` بده و خروجی JSON را چاپ کن تا ببینی فیلد اضافهٔ `\"Order\": null` در خروجی می‌ماند و ساختار Entity لو می‌رود.",
                "یک فیلد فرضی محرمانه مثل `internal` یا `CostPrice` به `CircularOrder` اضافه کن تا ببینی ارسال مستقیم Entity در خروجی API چطور قرارداد پاسخ را شکننده می‌کند.",
            ],
            modify_task=(
                "در همان `OrderGraphSerializer` یک `OrderSummaryDto(int Id, int[] ItemIds)` بساز و `SerializeOrder` را با نگاشت به DTO صاف بازنویسی کن تا `CSJ15Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/CategoryTree/CategoryDtoSerializer.cs` و تست `tests/ShopCore.Tests/Features/Orders/CategoryTree/CategoryDtoSerializerTests.cs` | "
                "در `ShopCore` مدل دوطرفهٔ `ParentCategory`/`ChildProduct` را به `CategoryResponseDto` صاف نگاشت کن و با `dotnet test tests/ShopCore.Tests --filter CategoryDtoSerializerTests` خروجی JSON بدون خطای چرخه را سبز کن."
            ),
        ),
        make_lab(
            "CSJ15-LAB-02",
            "سنجش مصرف حافظه در ساخت مکرر `JsonSerializerOptions` در `OrderDtoJsonExporter`",
            "MicroLab",
            "PerformanceBenchmark",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/JsonOptions/OrderDtoJsonExporter.cs",
            [0],
            "فقط `.NET SDK` (`System.Text.Json`) و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از فراخوانی گرم‌کردن JIT استفاده می‌شود)",
            "در `OrderDtoJsonExporter.ExportBatch` در هر صدا زدن `new JsonSerializerOptions(JsonSerializerDefaults.Web)` ساخته می‌شود؛ در ۲۰۰ بار فراخوانی آیا حافظهٔ تخصیص‌یافته کوچک می‌ماند یا صدها کیلوبایت متادیتا از نو کش می‌شود؟",
            """using System;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonOptions;

public sealed record OrderExportDto(int Id, decimal Total);

public static class OrderDtoJsonExporter
{
    public static (string LastJson, long AllocatedBytes) ExportBatch(OrderExportDto dto, int rounds)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string last = "";
        for (int i = 0; i < rounds; i++)
        {
            var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web);
            last = JsonSerializer.Serialize(dto, opts);
        }
        return (last, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "هر نمونهٔ `new JsonSerializerOptions(...)` کش داخلی متادیتای نوع‌ها را از نو می‌سازد؛ پس برای ۲۰۰ تکرار بیش از ۴۵ کیلوبایت تخصیص ایجاد می‌شود (`AllocatedBytes >= 45_000`).",
            "",
            """using System;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonOptions;

public sealed record OrderExportDto(int Id, decimal Total);

public static class OrderDtoJsonExporter
{
    private static readonly JsonSerializerOptions SharedWebOptions = new(JsonSerializerDefaults.Web);

    public static (string LastJson, long AllocatedBytes) ExportBatch(OrderExportDto dto, int rounds)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        string last = "";
        for (int i = 0; i < rounds; i++)
            last = JsonSerializer.Serialize(dto, SharedWebOptions);
        return (last, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using ShopCore.Api.Features.Orders.JsonOptions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonOptions;

public sealed class CSJ15Lab02Tests
{
    [Fact]
    public void ReusingStaticJsonSerializerOptionsDrasticallyDropsAllocation()
    {
        var dto = new OrderExportDto(7, 250.5m);
        _ = OrderDtoJsonExporter.ExportBatch(dto, 5);

        var (json, alloc) = OrderDtoJsonExporter.ExportBatch(dto, 200);
        Assert.Equal("{\\\"id\\\":7,\\\"total\\\":250.5}", json);
        Assert.True(alloc < 25_000, $"Expected <25KB for 200 serializations with shared options, got {alloc}");
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.JsonOptions;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonOptions;

public sealed class CSJ15Lab02InitialTests
{
    [Fact]
    public void AllocatingFreshJsonSerializerOptionsPerCallExplodesAllocation()
    {
        var dto = new OrderExportDto(7, 250.5m);
        _ = OrderDtoJsonExporter.ExportBatch(dto, 2);
        var (_, alloc) = OrderDtoJsonExporter.ExportBatch(dto, 200);
        Assert.True(alloc >= 45_000, $"Expected >=45KB reflection metadata churn, got {alloc}");
    }
}""",
            investigate_steps=[
                "در کد اولیه به جای `new JsonSerializerOptions(JsonSerializerDefaults.Web)` از گزینهٔ آمادهٔ `JsonSerializerOptions.Web` در دات‌نت ۹/۱۰ استفاده کن و `AllocatedBytes` را اندازه‌گیری کن تا ببینی اختلاف مصرف روی ۲۰۰ تکرار چقدر است.",
                "در یک پروژهٔ دارای `PublishAot=true` اگر کلاس فاقد `[JsonSerializable(typeof(OrderExportDto))]` روی `JsonSerializerContext` باشد، با فراخوانی عادی `JsonSerializer.Serialize` چه اتفاقی هنگام حذف رفلکشن (Trimming) می‌افتد؟",
            ],
            modify_task=(
                "در همان `OrderDtoJsonExporter` فیلد `private static readonly JsonSerializerOptions SharedWebOptions = new(JsonSerializerDefaults.Web);` بساز و داخل حلقه استفاده کن تا `CSJ15Lab02Tests` زیر ۲۵ کیلوبایت سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/ReceiptJson/ReceiptJsonWriter.cs` و تست `tests/ShopCore.Tests/Features/Orders/ReceiptJson/ReceiptJsonWriterTests.cs` | "
                "در `ShopCore` مبدل `ReceiptJsonWriter` را با یک `static readonly JsonSerializerOptions` مشترک و `JsonIgnoreCondition.WhenWritingNull` بساز و با `dotnet test tests/ShopCore.Tests --filter ReceiptJsonWriterTests` تخصیص زیر ۲۵ کیلوبایت در ۲۰۰ بار اجرا را سبز کن."
            ),
        ),
        make_lab(
            "CSJ15-LAB-03",
            "استخراج تک‌فیلد از JSON بزرگ در `WebhookPayloadInspector`",
            "MicroLab",
            "PerformanceBenchmark",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/JsonDoc/WebhookPayloadInspector.cs",
            [1],
            "فقط `.NET SDK` (`System.Text.Json`) و `xunit` (بدون Docker و دیتابیس؛ از `GC.GetAllocatedBytesForCurrentThread()` پس از گرم‌کردن برای سنجش دقیق حافظه استفاده می‌شود)",
            "در `WebhookPayloadInspector.ExtractEventType` کل JSON در قالب `Dictionary<string, object>` Deserialize می‌شود؛ اگر روی یک JSON شامل ۵۰ فیلد فقط مقدار یک فیلد را بخواهیم، آیا کل فیلدها روی Heap شیء می‌سازند؟",
            """using System;
using System.Collections.Generic;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonDoc;

public static class WebhookPayloadInspector
{
    public static (string? EventType, long AllocatedBytes) ExtractEventType(string json)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        var dict = JsonSerializer.Deserialize<Dictionary<string, object>>(json);
        string? value = dict is not null && dict.TryGetValue("eventType", out object? raw) ? raw.ToString() : null;
        return (value, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            "تبدیل به `Dictionary<string, object>` برای کلیدها `string` جدید و برای مقادیر `JsonElement` Boxشده می‌سازد، درحالی‌که `JsonDocument` با `using` بایت‌های استخر را بدون ساخت گراف شیء می‌خواند.",
            "",
            """using System;
using System.Text.Json;

namespace ShopCore.Api.Features.Orders.JsonDoc;

public static class WebhookPayloadInspector
{
    public static (string? EventType, long AllocatedBytes) ExtractEventType(string json)
    {
        long before = GC.GetAllocatedBytesForCurrentThread();
        using JsonDocument doc = JsonDocument.Parse(json);
        string? value = doc.RootElement.TryGetProperty("eventType", out JsonElement prop) ? prop.GetString() : null;
        return (value, GC.GetAllocatedBytesForCurrentThread() - before);
    }
}""",
            """using System.Linq;
using ShopCore.Api.Features.Orders.JsonDoc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonDoc;

public sealed class CSJ15Lab03Tests
{
    [Fact]
    public void UsingJsonDocumentReadsTargetedPropertyWithFractionOfAllocation()
    {
        string fields = string.Join(",", Enumerable.Range(0, 50).Select(i => $"\\\"f{i}\\\":{i}"));
        string json = "{\\\"eventType\\\":\\\"OrderPaid\\\"," + fields + "}";
        _ = WebhookPayloadInspector.ExtractEventType(json);

        var (evt, alloc) = WebhookPayloadInspector.ExtractEventType(json);
        Assert.Equal("OrderPaid", evt);
        Assert.True(alloc < 6000, $"Expected <6KB with using JsonDocument, got {alloc}");
    }
}""",
            initial_tests="""using System.Linq;
using ShopCore.Api.Features.Orders.JsonDoc;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JsonDoc;

public sealed class CSJ15Lab03InitialTests
{
    [Fact]
    public void DeserializingWholeDictionaryAllocatesHeavyObjectGraphForSingleField()
    {
        string fields = string.Join(",", Enumerable.Range(0, 50).Select(i => $"\\\"f{i}\\\":{i}"));
        string json = "{\\\"eventType\\\":\\\"OrderPaid\\\"," + fields + "}";
        _ = WebhookPayloadInspector.ExtractEventType(json);

        var (evt, alloc) = WebhookPayloadInspector.ExtractEventType(json);
        Assert.Equal("OrderPaid", evt);
        Assert.True(alloc > 10_000, $"Expected >10KB Dictionary boxing allocation, got {alloc}");
    }
}""",
            investigate_steps=[
                "در کد اولیه نوع مقصد را از `Dictionary<string, object>` به `Dictionary<string, JsonElement>` تغییر بده و ببین با وجود حذف Boxing روی `object`، هنوز ساخت ۵۰ کلید رشته‌ای در دیکشنری چقدر حافظه مصرف می‌کند.",
                "حالا اگر بعد از `ExtractEventType` بخواهی یک فیلد جدید (`eventId`) هم بخوانی، با تغییر `JsonDocument.Parse` بررسی کن اگر `using` را بگذاری و خودِ `JsonElement` (به‌جای `.GetString()`) را بیرون از متد برگردانی چه استثنایی رخ می‌دهد.",
            ],
            modify_task=(
                "در همان `WebhookPayloadInspector.ExtractEventType` از `using JsonDocument doc = JsonDocument.Parse(json);` و `TryGetProperty(\"eventType\", ...)` استفاده کن تا `CSJ15Lab03Tests` با زیر ۶ کیلوبایت تخصیص سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/WebhookTime/WebhookSignatureTimeReader.cs` و تست `tests/ShopCore.Tests/Features/Orders/WebhookTime/WebhookSignatureTimeReaderTests.cs` | "
                "در `ShopCore` متد `TryReadTimestamp(string json)` را با `using JsonDocument` بساز که فقط فیلد `\"timestamp\"` را بخواند و با `dotnet test tests/ShopCore.Tests --filter WebhookSignatureTimeReaderTests` تخصیص زیر ۶ کیلوبایت را سبز کن."
            ),
        ),
        make_lab(
            "CSJ15-LAB-04",
            "خواندن تکراری فهرست فیلدها با `Reflection` در `MetadataPropertyCache`",
            "MicroLab",
            "PerformanceBenchmark",
            12,
            4,
            "src/ShopCore.Api/Features/Orders/ReflectionCache/MetadataPropertyCache.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `MetadataPropertyCache.GetPublicPropertyNames` هر بار `GetProperties` و `ToArray` اجرا می‌شود؛ اگر این متد دو بار پیاپی برای یک نوع صدا زده شود، آیا همان آرایهٔ قبلی برمی‌گردد یا هر بار آرایهٔ جدید می‌سازد؟",
            """using System;
using System.Linq;
using System.Reflection;

namespace ShopCore.Api.Features.Orders.ReflectionCache;

public static class MetadataPropertyCache
{
    public static string[] GetPublicPropertyNames(Type type)
        => type.GetProperties(BindingFlags.Public | BindingFlags.Instance)
               .Select(p => p.Name)
               .ToArray();
}""",
            "در هر بار فراخوانی، Reflection اجرا شده و یک آرایهٔ تازهٔ `string[]` روی Heap تخصیص داده می‌شود (`!ReferenceEquals(a, b)`).",
            "",
            """using System;
using System.Collections.Concurrent;
using System.Linq;
using System.Reflection;

namespace ShopCore.Api.Features.Orders.ReflectionCache;

public static class MetadataPropertyCache
{
    private static readonly ConcurrentDictionary<Type, string[]> Cache = new();

    public static string[] GetPublicPropertyNames(Type type)
        => Cache.GetOrAdd(type, static t =>
            t.GetProperties(BindingFlags.Public | BindingFlags.Instance)
             .Select(p => p.Name)
             .ToArray());
}""",
            """using ShopCore.Api.Features.Orders.ReflectionCache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ReflectionCache;

public sealed class CSJ15Lab04Tests
{
    private sealed record OrderSampleDto(int OrderId, string Status);

    [Fact]
    public void ConcurrentDictionaryCachesReflectedPropertyArrayReference()
    {
        string[] first = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));
        string[] second = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));

        Assert.Same(first, second);
        Assert.Equal(["OrderId", "Status"], first);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.ReflectionCache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.ReflectionCache;

public sealed class CSJ15Lab04InitialTests
{
    private sealed record OrderSampleDto(int OrderId, string Status);

    [Fact]
    public void UncachedReflectionCreatesDistinctArraysOnEveryCall()
    {
        string[] first = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));
        string[] second = MetadataPropertyCache.GetPublicPropertyNames(typeof(OrderSampleDto));

        Assert.NotSame(first, second);
        Assert.Equal(["OrderId", "Status"], first);
    }
}""",
            investigate_steps=[
                "در کد اولیه در تست `CSJ15Lab04InitialTests` متد `GetPublicPropertyNames` را `100` بار در حلقه صدا بزن و کل تخصیص حافظه را اندازه بگیر تا هزینهٔ تکرار `GetProperties()` را ببینی.",
                "در تست اولیه یک کلاس تستی بساز که خاصیت `private` هم داشته باشد و با افزودن یا حذف `BindingFlags.NonPublic` خروجی `GetProperties` را مشاهده کن (و تأثیر Trimming در Native AOT را بسنج).",
            ],
            modify_task=(
                "در همان `MetadataPropertyCache` یک `ConcurrentDictionary<Type, string[]>` با `static t => ...` بساز تا در فراخوانی‌های بعدی دقیقاً همان مرجع کش‌شده (`Assert.Same`) برگردد و `CSJ15Lab04Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/DisplayCache/DisplayLabelResolver.cs` و تست `tests/ShopCore.Tests/Features/Orders/DisplayCache/DisplayLabelResolverTests.cs` | "
                "در `ShopCore` سرویس `DisplayLabelResolver` را با `ConcurrentDictionary<Type, string[]>` و `static` لامبدا بساز و با `dotnet test tests/ShopCore.Tests --filter DisplayLabelResolverTests` یکسانی مرجع (`Assert.Same`) را سبز کن."
            ),
        ),
    ],
    "CSJ16": [
        make_lab(
            "CSJ16-LAB-01",
            "زمان اجرای اعتبارسنجی آرگومان در متد جریانی `OrderPageStream`",
            "MicroLab",
            "BugAndFix",
            10,
            1,
            "src/ShopCore.Api/Features/Orders/IteratorValidation/OrderPageStream.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPageStream.StreamOrders(0)` شرط `pageSize <= 0` درست بالای بلوک تکرار نوشته شده؛ آیا بلافاصله در لحظهٔ فراخوانی `OrderPageStream.StreamOrders(0)` (پیش از شروع حلقهٔ پیمایش) خطا پرتاب می‌شود؟",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.IteratorValidation;

public static class OrderPageStream
{
    public static IEnumerable<int> StreamOrders(int pageSize)
    {
        if (pageSize <= 0)
            throw new ArgumentOutOfRangeException(nameof(pageSize));

        for (int i = 1; i <= pageSize; i++)
            yield return i;
    }
}""",
            "خیر؛ متد دارای `yield return` فقط یک ماشین وضعیت می‌سازد و بدون خطا `seq` برمی‌گرداند؛ استثنا تازه وقتی جایی دیگر `foreach` روی `seq` شروع شود پرتاب می‌گردد.",
            "",
            """using System;
using System.Collections.Generic;

namespace ShopCore.Api.Features.Orders.IteratorValidation;

public static class OrderPageStream
{
    public static IEnumerable<int> StreamOrders(int pageSize)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(pageSize);
        return Iterate();

        IEnumerable<int> Iterate()
        {
            for (int i = 1; i <= pageSize; i++)
                yield return i;
        }
    }
}""",
            """using System;
using System.Linq;
using ShopCore.Api.Features.Orders.IteratorValidation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.IteratorValidation;

public sealed class CSJ16Lab01Tests
{
    [Fact]
    public void EagerWrapperValidatesArgumentsAtCallSiteBeforeEnumeration()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => _ = OrderPageStream.StreamOrders(0));
        Assert.Equal([1, 2, 3], OrderPageStream.StreamOrders(3).ToArray());
    }
}""",
            initial_tests="""using System;
using System.Linq;
using ShopCore.Api.Features.Orders.IteratorValidation;
using Xunit;

namespace ShopCore.Tests.Features.Orders.IteratorValidation;

public sealed class CSJ16Lab01InitialTests
{
    [Fact]
    public void IteratorMethodDefersArgumentExceptionUntilEnumerationStarts()
    {
        var deferred = OrderPageStream.StreamOrders(0);
        Assert.Throws<ArgumentOutOfRangeException>(() => deferred.ToList());
    }
}""",
            investigate_steps=[
                "در تست اولیه خط `var deferred = OrderPageStream.StreamOrders(0);` را صدا بزن و پیش از `.ToList()` خط دیگری بنویس؛ ببین چرا تا لحظهٔ `foreach` یا `.ToList()` هیچ استثنایی نمی‌افتد و ردیف خطا (StackTrace) محل ساخت غلط را نشان نمی‌دهد.",
                "در کد اولیه یک `try { ... } finally { disposed = true; }` داخل متد `yield return` بگذار و فقط `.Take(1).ToList()` را صدا بزن تا لحظهٔ واقعی اجرای `finally` را ببینی.",
            ],
            modify_task=(
                "در همان `OrderPageStream.StreamOrders`، بررسی `pageSize` را در متد بیرونی همگام نگه دار و `yield return` را به تابع محلی `Iterate()` ببر تا `CSJ16Lab01Tests` بلافاصله در لحظهٔ فراخوانی `ArgumentOutOfRangeException` را بگیرد."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/BatchSlice/BatchSliceGenerator.cs` و تست `tests/ShopCore.Tests/Features/Orders/BatchSlice/BatchSliceGeneratorTests.cs` | "
                "در `ShopCore` متد `GenerateIds(int startId, int count)` را با Wrapper بیرونی + Local Function بساز و با `dotnet test tests/ShopCore.Tests --filter BatchSliceGeneratorTests` پرتاب فوری خطای `count <= 0` قبل از پیمایش را سبز کن."
            ),
        ),
        make_lab(
            "CSJ16-LAB-02",
            "تعداد پیمایش `Any()` و `Count()` روی جریان در `OrderStreamEvaluator`",
            "CrisisLab",
            "ComparisonXY",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/CollectionContract/OrderStreamEvaluator.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderStreamEvaluator.Inspect` روی پارامتر `source` یک‌بار `Any()` و بار دوم `Count()` فراخوانی شده است؛ اگر `source` یک دنبالهٔ تنبل ۴عضوی باشد، بدنهٔ تولیدکنندهٔ آن در کل چند بار اجرا می‌شود (`4` یا `8`)؟",
            """using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.CollectionContract;

public static class OrderStreamEvaluator
{
    public static (bool Any, int Count) Inspect(IEnumerable<int> source)
        => (source.Any(), source.Count());
}""",
            "فراخوانی `Any()` و سپس `Count()` جریان تنبل را **دو بار** (`executions == 2`) پیمایش می‌کند.",
            "",
            """using System.Collections.Generic;
using System.Linq;

namespace ShopCore.Api.Features.Orders.CollectionContract;

public static class OrderStreamEvaluator
{
    public static IReadOnlyList<int> MaterializeOnce(IEnumerable<int> source)
        => source as IReadOnlyList<int> ?? source.ToList();

    public static (bool Any, int Count) Inspect(IEnumerable<int> source)
    {
        IReadOnlyList<int> items = MaterializeOnce(source);
        return (items.Count > 0, items.Count);
    }
}""",
            """using System.Collections.Generic;
using ShopCore.Api.Features.Orders.CollectionContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CollectionContract;

public sealed class CSJ16Lab02Tests
{
    [Fact]
    public void MaterializeOnceEnsuresDeferredSourceEnumeratesExactlyOnce()
    {
        int executions = 0;
        IEnumerable<int> YieldOrders()
        {
            executions++;
            yield return 10;
            yield return 20;
        }

        var res = OrderStreamEvaluator.Inspect(YieldOrders());
        Assert.True(res.Any);
        Assert.Equal(2, res.Count);
        Assert.Equal(1, executions);
    }
}""",
            initial_tests="""using System.Collections.Generic;
using ShopCore.Api.Features.Orders.CollectionContract;
using Xunit;

namespace ShopCore.Tests.Features.Orders.CollectionContract;

public sealed class CSJ16Lab02InitialTests
{
    [Fact]
    public void CallingAnyThenCountReEnumeratesDeferredSourceTwice()
    {
        int executions = 0;
        IEnumerable<int> YieldOrders()
        {
            executions++;
            yield return 10;
            yield return 20;
        }

        var res = OrderStreamEvaluator.Inspect(YieldOrders());
        Assert.True(res.Any);
        Assert.Equal(2, res.Count);
        Assert.Equal(2, executions);
    }
}""",
            investigate_steps=[
                "در تست اولیه یک `Count() > 0` اضافه هم صدا بزن و ببین شمارندهٔ `executions` چگونه با هر عملگر مصرف‌کننده به `3` افزایش می‌یابد.",
                "یک بار به عنوان ورودی `Inspect` آرایهٔ از پیش‌ساختهٔ `new[] { 10, 20 }` بده و با `source as IReadOnlyList<int>` بررسی کن چطور روی کلکسیون‌های مادی‌شده می‌توان بدون کپی `ToList()` به `Count` دسترسی داشت.",
            ],
            modify_task=(
                "در همان `OrderStreamEvaluator` متد کمکی `MaterializeOnce` را اضافه کرده و `Inspect` را به استفادهٔ تک‌گذر و خواندن `items.Count` اصلاح کن تا `CSJ16Lab02Tests` با `executions == 1` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/MetricsReporter/OrderMetricsReporter.cs` و تست `tests/ShopCore.Tests/Features/Orders/MetricsReporter/OrderMetricsReporterTests.cs` | "
                "در `ShopCore` متد `Summarize(IEnumerable<decimal> amounts)` را با یک مادی‌سازی بساز و با `dotnet test tests/ShopCore.Tests --filter OrderMetricsReporterTests` اجرای دقیقاً یک پیمایش (`executions == 1`) را سبز کن."
            ),
            failure_mode="بازگرداندن `IEnumerable<T>` که روی منبع `using` داخلی ساخته شده پیش از مصرف با `ObjectDisposedException` روبه‌رو می‌شود.",
            tradeoff="`source as IReadOnlyList<int> ?? source.ToList()` تنها در حالت جریان واقعی یک لیست می‌سازد و برای لیست‌های آماده صفر کپی دارد.",
        ),
    ],
    "CSJ17": [
        make_lab(
            "CSJ17-LAB-01",
            "ترجمهٔ SQL فیلتر سفارش‌ها با `IQueryable` و `IEnumerable` در `OrderFilterQuery`",
            "MicroLab",
            "ComparisonXY",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/QueryableTrap/OrderFilterQuery.cs",
            [0],
            "فقط `.NET SDK` و `Npgsql.EntityFrameworkCore.PostgreSQL` (تست با `ToQueryString` بدون Docker؛ نکته: برای کارکرد SQLite `:memory:` باید اتصال تا پایان کار با `OpenConnection()` باز بماند و `EnsureCreated()` اجرا شود)",
            "در `OrderFilterQuery.BuildOrdersQuerySql` متغیر `all` از نوع `IEnumerable<Order>` تعریف شده و سپس `.Where(...)` و `.Take(10)` اعمال می‌شوند؛ در رشتهٔ خروجی از `db.Orders` شرط `WHERE` وجود دارد یا فقط `ToQueryString()` روی `IQueryable` پایه باقی مانده است؟",
            """using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.QueryableTrap;

public static class OrderFilterQuery
{
    public static (string Sql, int FilteredCount) BuildOrdersQuerySql(StoreDbContext db)
    {
        IQueryable<Order> root = db.Orders.AsNoTracking();
        string sql = root.ToQueryString();
        IEnumerable<Order> all = root;
        int count = all.Where(o => o.TotalAmount >= 1000m).Take(10).Count();
        return (sql, count);
    }
}""",
            "به علت سقوط به `IEnumerable<Order>` پیش از `Where`، کوئریِ فرستاده‌شده به SQL فاقد `WHERE` و `LIMIT` است و کل جدول را برای فیلتر کردن در حافظه می‌کشد.",
            "",
            """using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.QueryableTrap;

public static class OrderFilterQuery
{
    public static IQueryable<long> BuildHighValueOrderIdsQuery(StoreDbContext db)
        => db.Orders
            .AsNoTracking()
            .Where(o => o.TotalAmount >= 1000m)
            .OrderBy(o => o.Id)
            .Take(10)
            .Select(o => o.Id);

    public static (string Sql, int FilteredCount) BuildOrdersQuerySql(StoreDbContext db)
    {
        var query = BuildHighValueOrderIdsQuery(db);
        return (query.ToQueryString(), 0);
    }
}""",
            """using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.QueryableTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.QueryableTrap;

public sealed class CSJ17Lab01Tests
{
    [Fact]
    public void KeepingIQueryableTranslatesWhereOrderAndLimitToSql()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Database=shopcore_test;Username=postgres;Password=x")
            .Options;
        using var db = new StoreDbContext(opts);

        var (sql, _) = OrderFilterQuery.BuildOrdersQuerySql(db);
        Assert.Contains("WHERE", sql, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("ORDER BY", sql, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("LIMIT", sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            initial_tests="""using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.QueryableTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.QueryableTrap;

public sealed class CSJ17Lab01InitialTests
{
    [Fact]
    public void SwitchingToEnumerableTooEarlyLeavesSqlWithoutWhereOrLimit()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        using var db = new StoreDbContext(opts);
        db.Database.OpenConnection();
        db.Database.EnsureCreated();

        var (sql, _) = OrderFilterQuery.BuildOrdersQuerySql(db);
        Assert.DoesNotContain("WHERE", sql, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("LIMIT", sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            investigate_steps=[
                "در کد اولیه نوع متغیر `IEnumerable<Order> all = root;` را به `IQueryable<Order>` تغییر بده و `all.Where(...)` را بزن تا ببینی از لحظهٔ `IQueryable`, متد `ToQueryString()` بلافاصله شرط `WHERE` را در SQL تولید می‌کند.",
                "در تست `CSJ17Lab01InitialTests` یک شرطِ غیرقابل‌ترجمه (مثلاً یک متد لوکال C#) داخل `Where` روی `IQueryable` بگذار تا خطای `Client Evaluation` را مستقیم در EF Core ببینی.",
            ],
            modify_task=(
                "در همان `OrderFilterQuery` شرط `Where`، `OrderBy`، `Take(10)` و پروجکشن `Select(o => o.Id)` را مستقیم روی `IQueryable` بنویس تا `ToQueryString()` دارای `WHERE` و `LIMIT` شده و `CSJ17Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentQueries/PendingPaymentQueryBuilder.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentQueries/PendingPaymentQueryBuilderTests.cs` | "
                "در `ShopCore` متد `Build(StoreDbContext db)` را بساز که پرداخت‌های بالای `500m` را با `AsNoTracking` و `LIMIT 20` به SQL ترجمه کند و با `dotnet test tests/ShopCore.Tests --filter PendingPaymentQueryBuilderTests` و `ToQueryString()` سبز شود."
            ),
        ),
        make_lab(
            "CSJ17-LAB-02",
            "طول عمر `StoreDbContext` هنگام بازگشت `IQueryable` در `OrderPageRepository`",
            "CrisisLab",
            "BugAndFix",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/DisposedQueryable/OrderPageRepository.cs",
            [1],
            "فقط `.NET SDK` و `Microsoft.EntityFrameworkCore.Sqlite` (اجرای آنی بدون Docker؛ نکته: دیتابیس SQLite `:memory:` تا زمانی زنده می‌ماند که کانکشن باز نگه داشته شود)",
            "در `OrderPageRepository.GetPendingIds` یک `StoreDbContext` داخل بلوک `using` ساخته شده و `IQueryable<long>` بدون واکشی فوری برگردانده می‌شود؛ هنگام پیمایش نتیجه در مصرف‌کننده چه خطایی رخ می‌دهد؟",
            """using System;
using System.Collections.Generic;
using System.Linq;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DisposedQueryable;

public static class OrderPageRepository
{
    public static IEnumerable<long> GetPendingIds(Func<StoreDbContext> factory, int take = 10)
    {
        using var db = factory();
        return db.Orders
            .Where(o => o.Status == "Pending")
            .Take(take)
            .Select(o => o.Id);
    }
}""",
            "در لحظهٔ `return` هیچ کوئری‌ای اجرا نشده و با خروج از متد `StoreDbContext` بسته (`Dispose`) می‌شود؛ هنگام فراخوانی `.ToList()` خطای `ObjectDisposedException` پرتاب می‌شود (ضمن نبود `OrderBy` قطعی).",
            "",
            """using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DisposedQueryable;

public static class OrderPageRepository
{
    public static IQueryable<long> BuildKeysetPageQuery(StoreDbContext db, long? lastSeenId, int take)
    {
        var query = db.Orders.AsNoTracking().Where(o => o.Status == "Pending");
        if (lastSeenId is { } id)
            query = query.Where(o => o.Id > id);

        return query
            .OrderBy(o => o.Id)
            .Take(Math.Clamp(take, 1, 100))
            .Select(o => o.Id);
    }

    public static IReadOnlyList<long> GetPendingIds(Func<StoreDbContext> factory, int take = 10, long? lastSeenId = null)
    {
        using var db = factory();
        return BuildKeysetPageQuery(db, lastSeenId, take).ToList();
    }
}""",
            """using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.DisposedQueryable;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposedQueryable;

public sealed class CSJ17Lab02Tests
{
    [Fact]
    public void MaterializingOrderedKeysetPageInsideScopePreventsDisposedContextError()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        using var seedDb = new StoreDbContext(opts);
        seedDb.Database.OpenConnection();
        seedDb.Database.EnsureCreated();
        var user = new User { FullName = "Ali", Email = "ali@shopcore.local", CreatedAt = System.DateTimeOffset.UtcNow };
        seedDb.Users.Add(user);
        seedDb.SaveChanges();
        seedDb.Orders.Add(new Order { UserId = user.Id, Status = "Pending", TotalAmount = 100m, PlacedAt = System.DateTimeOffset.UtcNow });
        seedDb.Orders.Add(new Order { UserId = user.Id, Status = "Pending", TotalAmount = 200m, PlacedAt = System.DateTimeOffset.UtcNow });
        seedDb.SaveChanges();

        var conn = seedDb.Database.GetDbConnection();
        IReadOnlyList<long> ids = OrderPageRepository.GetPendingIds(() =>
        {
            var inner = new DbContextOptionsBuilder<StoreDbContext>().UseSqlite(conn).Options;
            return new StoreDbContext(inner);
        }, take: 1);

        Assert.Single(ids);
        string sql = OrderPageRepository.BuildKeysetPageQuery(seedDb, lastSeenId: 50, take: 10).ToQueryString();
        Assert.Contains("ORDER BY", sql, System.StringComparison.OrdinalIgnoreCase);
    }
}""",
            initial_tests="""using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.DisposedQueryable;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DisposedQueryable;

public sealed class CSJ17Lab02InitialTests
{
    [Fact]
    public void ReturningDeferredIQueryableOutsideUsingDbContextThrowsObjectDisposed()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;

        IEnumerable<long> deferred = OrderPageRepository.GetPendingIds(() => new StoreDbContext(opts), take: 5);
        Assert.Throws<ObjectDisposedException>(() => deferred.ToList());
    }
}""",
            investigate_steps=[
                "در کد اولیه خروجی را از `.Select(o => o.Id)` به `.ToQueryString()` در خط `return` نگاه کن؛ ببین با وجود نداشتن `.OrderBy(...)`، SQL تولیدشده فقط `LIMIT` دارد و ترتیب صفحات بین درخواست‌های هم‌زمان ناپایدار است.",
                "در `GetPendingIds` موقتاً `.Skip(10).Take(10)` و `.Where(o => o.Id > lastSeenId).Take(10)` را روی `ToQueryString()` مقایسه کن تا حذف اسکنِ ردیف‌های دورریخته‌شده در Keyset را ببینی.",
            ],
            modify_task=(
                "در همان `OrderPageRepository` متد `BuildKeysetPageQuery` را با `AsNoTracking`، `OrderBy(o => o.Id)` و فیلتر Keyset بساز و در `GetPendingIds` پیش از پایان `using var db` نتیجه را با `.ToList()` برگردان تا `CSJ17Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/KeysetReader/ProductKeysetReader.cs` و تست `tests/ShopCore.Tests/Features/Orders/KeysetReader/ProductKeysetReaderTests.cs` | "
                "در `ShopCore` رپازیتوری `GetNextPage` را با Keyset Pagination و مادی‌سازی پیش از بسته شدن `DbContext` بساز و با `dotnet test tests/ShopCore.Tests --filter ProductKeysetReaderTests` روی SQLite `:memory:` سبز کن."
            ),
            failure_mode="فراموش کردن مرتب‌سازی یکتا (`Id`) هنگام صفحه‌بندی یا خروج `IQueryable` از عمر `DbContext`.",
            tradeoff="مادی‌سازی کنترل‌شده همراه `Select` تنها ستون‌های موردنیاز را می‌آورد و خطر `ObjectDisposedException` را صفر می‌کند.",
        ),
    ],
}
