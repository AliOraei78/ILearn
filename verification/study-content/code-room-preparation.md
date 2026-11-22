# مثال‌های حل‌شدهٔ کُد روم

## repair-sum

در جست‌وجو از انتهای آرایه، نخستین جای معتبر `Length - 1` است. شرط حلقه قبل از خواندن عضو بررسی می‌شود. در آرایهٔ خالی اندیس آغاز `-1` است، پس حلقه اجرا نمی‌شود. این نمونه آخرین عضو زوج را پیدا می‌کند و از دو انتها و ورودی خالی شاهد می‌گیرد.

```csharp
int[] numbers = [6, 4, 9];
Console.WriteLine(LastEven(numbers));
Console.WriteLine(LastEven([]));

static int LastEven(int[] numbers)
{
    for (int i = numbers.Length - 1; i >= 0; i--)
        if (numbers[i] % 2 == 0)
            return numbers[i];
    return -1;
}
```

```output
4
-1
```

## optimize-counts

برای یک نتیجه به‌ازای هر منطقه، ردیف‌ها را با کلید منطقه گروه‌بندی کن. `COUNT(*)` هر ردیف گروه را می‌شمارد. `ORDER BY` فقط ترتیب نمایش را مشخص می‌کند. از شمارش دستی یک گروه کوچک برای کنترل نتیجه استفاده کن.

```sql
WITH dispatch(district) AS (VALUES ('east'), ('west'), ('east'))
SELECT district, COUNT(*) AS deliveries
FROM dispatch
GROUP BY district
ORDER BY district;
```

```output
east|2
west|1
```

## predict-counter

این فرمان‌ها را در Redis آزمایشی و با کلید مخصوص همین مثال بخوان. `SET` وضعیت را می‌نویسد، `INCRBY` همان عدد را تغییر می‌دهد و عدد تازه را برمی‌گرداند. `GET` در پایان رشتهٔ ذخیره‌شده را می‌خواند.

```redis
SET ilearn:example:visitors 8
INCRBY ilearn:example:visitors 3
GET ilearn:example:visitors
```

```output
OK
11
"11"
```

## implement-positive-count

قرارداد این مثال تعداد برچسب‌های کوتاه‌تر از سه نویسه است. شمارنده از صفر شروع می‌شود و فقط در صورت برقراری شرط زیاد می‌شود. به همین دلیل برای آرایهٔ خالی صفر به دست می‌آید.

```csharp
Console.WriteLine(CountShortLabels(["go", "river", "a"]));
Console.WriteLine(CountShortLabels([]));

static int CountShortLabels(string[] labels)
{
    int count = 0;
    foreach (string label in labels)
        if (label.Length < 3)
            count++;
    return count;
}
```

```output
2
0
```

## complete-even-condition

برای بررسی دو عضو پیاپی، پیمایش را از خانهٔ دوم شروع کن. هر دور عضو قبلی و فعلی را کنار هم می‌گذارد. این مثال فقط جفتی را چاپ می‌کند که دو اندازهٔ مساوی داشته باشد. آرایهٔ تک‌عضوی اصلاً جفت ندارد.

```csharp
int[] sizes = [4, 6, 6, 3];
for (int i = 1; i < sizes.Length; i++)
    if (sizes[i - 1] == sizes[i])
        Console.WriteLine($"{sizes[i - 1]}:{sizes[i]}");
```

```output
6:6
```

## reorder-counter

برای مرتب‌کردن عملیات، هر خواندن را به آخرین نوشتنی که قبل از آن اجرا می‌شود وصل کن. این نمونه عدد اولیهٔ ۹ را یک بار کم می‌کند. اگر `SET` بعد از `DECR` بیاید، مقدار قبلی بازنویسی می‌شود و `GET` مقدار ۹ را می‌خواند.

```redis
SET ilearn:example:queue 9
DECR ilearn:example:queue
GET ilearn:example:queue
```

```output
OK
8
"8"
```

## find-filter-data

برای ساخت دادهٔ آزمایشی از مرز شرط شروع کن. با `weight >= 5` مقدار مساوی ۵ باید وارد خروجی شود و مقدار ۴ بیرون بماند. مرتب‌سازی بر اساس شناسه باعث می‌شود ترتیب واردکردن ردیف‌ها در انتظار آزمون اثر نگذارد.

```sql
WITH parcels(id, weight) AS (VALUES (8, 6), (1, 4), (3, 5))
SELECT id FROM parcels WHERE weight >= 5 ORDER BY id;
```

```output
3
8
```

## test-age-boundaries

قرارداد نمونه بازهٔ نیمه‌باز `2 <= x < 5` است. برای هر مرز دو طرف تغییر رفتار را آزمایش کن. عدد ۲ وارد بازه می‌شود، اما عدد ۵ بیرون می‌ماند.

```csharp
foreach (int x in new[] { 1, 2, 4, 5 })
    Console.WriteLine($"{x}: {x >= 2 && x < 5}");
```

```output
1: False
2: True
4: True
5: False
```

## infer-text-rule

وقتی نمونه‌ها می‌توانند با دو قاعده سازگار باشند، ورودی‌ای انتخاب کن که نتیجهٔ دو قاعده فرق کند. برای ورودی ۳، «یک واحد اضافه کن و بعد دوبرابر کن» عدد ۸ می‌دهد. ترتیب وارونه عدد ۷ می‌دهد.

```csharp
int x = 3;
Console.WriteLine((x + 1) * 2);
Console.WriteLine(x * 2 + 1);
```

```output
8
7
```

## translate-sales

پیمایش نمونه بسته‌های ارسال‌شده را نگه می‌دارد و وزنشان را به‌ازای هر مسیر جمع می‌کند. در SQL شرط نگه‌داشتن ردیف در `WHERE`، کلید نگاشت در `GROUP BY` و جمع در `SUM` می‌آید. مسیری که هیچ ردیف ارسال‌شده ندارد، وارد نتیجه نمی‌شود.

```sql
WITH boxes(route, weight, sent) AS (
    VALUES ('north', 4, true), ('south', 9, false), ('north', 3, true)
)
SELECT route, SUM(weight) AS sent_weight
FROM boxes
WHERE sent
GROUP BY route;
```

```output
north|7
```

## contract-set-if-absent

در Redis آزمایشی یک کلید تازه انتخاب کن که هنوز وجود ندارد. `NX` شرط نوشتن است. در بار اول شرط برقرار است و `SET` مقدار می‌نویسد. بار دوم پاسخ تهی `(nil)` یعنی نوشتنی انجام نشده است. `GET` نتیجهٔ هر دو گام را مشخص می‌کند.

```redis
SET ilearn:example:seat north NX
SET ilearn:example:seat south NX
GET ilearn:example:seat
```

```output
OK
(nil)
"north"
```

## compare-negative-search

اگر فقط وجود یک عضو کافی است، با دیدن نخستین شاهد می‌توان به نتیجه رسید. `Any` بعد از یافتن شاهد متوقف می‌شود. `Count` برای شمارش دقیق همهٔ ردیف‌ها را بررسی می‌کند. در نمونه، جواب منطقی یکسان است و تعداد بررسی‌ها فرق دارد.

```csharp
string[] commands = ["idle", "run", "reset"];
int inspected = 0;
bool Matches(string value)
{
    inspected++;
    return value.StartsWith("r", StringComparison.Ordinal);
}

Console.WriteLine($"{commands.Any(Matches)}: {inspected}");
inspected = 0;
Console.WriteLine($"{commands.Count(Matches) > 0}: {inspected}");
```

```output
True: 2
True: 3
```

## repair-sum-reason

مثال یک آرایهٔ دوخانه‌ای دارد. اندیس صفر خانهٔ اول است و اندیس ۱ خانهٔ دوم. مقدار `Length` برابر ۲ است؛ درخواستی با اندیس ۲ خارج از آرایه می‌افتد و شرط نگهبان قبل از دسترسی آن را رد می‌کند.

```csharp
string[] levels = ["low", "high"];
foreach (int i in new[] { 1, 2 })
    Console.WriteLine(i >= 0 && i < levels.Length ? levels[i] : "out of range");
```

```output
high
out of range
```

## predict-counter-variation

برای پیداکردن مقدار آغاز، اثر نوشتن دوم را وارونه کن. اگر فرمان بعدی `DECR` باشد و خروجی باید ۱۴ شود، مقدار آغاز ۱۵ است. `GET` نتیجه را بدون تغییر می‌خواند.

```redis
SET ilearn:example:stock 15
DECR ilearn:example:stock
GET ilearn:example:stock
```

```output
OK
14
"14"
```
