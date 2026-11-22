using ILearn.Application.Learning;

namespace ILearn.Tests;

static class FoundationQuestions
{
    public static Func<int, StudyQuestion[]> For(string id) => id switch
    {
        "cs-arithmetic" => Arithmetic,
        "cs-branch" => Branch,
        "cs-loop" => Loop,
        "sql-filter" => Filter,
        _ => throw new InvalidDataException("Unknown foundation question generator: " + id)
    };

    // Each seed is persisted by attempt history, so a failed assessment opens a fresh problem.
    static StudyQuestion[] Arithmetic(int seed)
    {
        int before = 10 + seed, added = 2 + seed % 5, sold = 1 + seed % 3;
        var transfer = seed % 8 == 0
            ? Number("ردیابی چند انتساب", $"کیف پول `cash` با {before + 2} شروع می‌شود. ابتدا `cash = cash - {sold};` و بعد `cash = cash + {added};` اجرا می‌شود. `Console.WriteLine(cash);` چه عددی چاپ می‌کند؟",
                before + 2 - sold + added, "ابتدا برداشت را کم کن. سپس واریز را به مبلغ باقی‌مانده اضافه کن.")
            : Number("ردیابی چند انتساب", $"امتیاز `points` از {before + 2} شروع می‌شود. ابتدا `points = points - {sold};` و بعد `points = points + points;` اجرا می‌شود. `Console.WriteLine(points);` چه عددی چاپ می‌کند؟",
                2 * (before + 2 - sold), "ابتدا جریمهٔ امتیاز را کم کن. خط دوم امتیاز باقی‌مانده را دو برابر می‌کند.");
        return
        [
            Number("ترتیب انتساب", $"موجودی با {before} شروع می‌شود. پس از اجرای `stock = stock + {added};` مقدار stock چند است؟",
                before + added, "مقدار جدید از جمع موجودی قبلی و تعداد کالای ورودی به دست می‌آید."),
            transfer
        ];
    }

    static StudyQuestion[] Branch(int seed)
    {
        int limit = 6 + seed, delta = (seed / 8 + seed % 8) % 3 - 1;
        if (seed % 8 != 0)
        {
            return
            [
                Option("شرط مرزی", $"چراغ هشدار فقط وقتی روشن می‌شود که سرعت `speed` بیشتر از {limit} باشد. کدام شرط را می‌گذاری؟",
                    [$"speed > {limit}", $"speed >= {limit}", $"speed == {limit}"], 0, seed,
                    "بیشتر بودن با > بررسی می‌شود. سرعت دقیقاً برابر با حد پذیرفته نمی‌شود."),
                Number("انتخاب شاخه", $"گزارش موجودی با شرط `stock >= {limit}` ساخته شده است. وقتی شرط درست است عدد ۰ و در شاخهٔ `else` عدد ۱ چاپ می‌شود. اگر stock برابر {limit + delta} باشد، خروجی چیست؟",
                    delta >= 0 ? 0 : 1, "ابتدا موجودی را با حد مقایسه کن. اگر مساوی یا بیشتر است، عدد ۰ چاپ می‌شود. در بقیهٔ حالت‌ها عدد ۱ چاپ می‌شود.")
            ];
        }
        return
        [
            Option("شرط مرزی", $"ارسال سفارش از {limit} کالا به بالا رایگان است. شرط صحیح برای `count` چیست؟",
                [$"count > {limit}", $"count >= {limit}", $"count == {limit}"], 1, seed,
                "شرط بزرگ‌تر یا مساوی هم حد مرزی و هم مقدارهای بیشتر را می‌پذیرد."),
            Number("انتخاب شاخه", $"دستگاه برای دمای بزرگ‌تر از {limit} عدد ۱ و در غیر این صورت عدد ۰ چاپ می‌کند. شرط `temp > {limit}` است. اگر دما {limit + delta} باشد، خروجی چیست؟",
                delta > 0 ? 1 : 0, "فقط وقتی دما از آستانه بیشتر است، شاخهٔ اول عدد ۱ را چاپ می‌کند.")
        ];
    }

    static StudyQuestion[] Loop(int seed)
    {
        int last = 4 + seed, start = last - 2 - seed % 3;
        bool transfer = seed % 8 != 0;
        var bound = transfer ? "<=" : "<";
        var increment = transfer ? " + 1" : "";
        int terms = last - start + 1;
        return
        [
            Number("حد حلقه", $"در `for (int i = {start}; i {bound} {last}; i++)` بدنه چند بار اجرا می‌شود؟",
                transfer ? terms : terms - 1, transfer ? "از اولین مقدار تا خود حد را بشمار." : "اولین مقدار را بشمار و پیش از رسیدن به حد بایست."),
            Number("جمع انباشته", $"در این گزارش، عدد چاپ‌شده چند است؟\n\n```csharp\nint total = 1;\nfor (int day = {start}; day <= {last}; day++)\n{{\n    total = total + day{increment};\n}}\nConsole.WriteLine(total);\n```",
                1 + (start + last) * terms / 2 + (transfer ? terms : 0),
                transfer ? "جمع را از ۱ شروع کن. در هر دور، مقدار شمارنده و یک واحد دیگر به مجموع قبلی اضافه می‌شوند."
                    : "جمع را از ۱ شروع کن و همهٔ مقدارهای شمارنده تا خود حد را به آن اضافه کن.")
        ];
    }

    static StudyQuestion[] Filter(int seed)
    {
        int limit = 3 + seed, first = 10 + seed * 3;
        bool boundaryFirst = (seed / 8 + seed % 8) % 2 == 0;
        int firstQty = boundaryFirst ? limit : limit - 1;
        int secondQty = boundaryFirst ? limit + 2 : limit;
        int thirdQty = boundaryFirst ? limit - 1 : limit + 2;
        return
        [
            Option("انتخاب ستون", $"در جدول `orders`، ستون `order_id` شناسهٔ سفارش و `total` مبلغ آن است. گزارش باید فقط شناسهٔ سفارش‌هایی با مبلغ دست‌کم {limit + 2} را نمایش دهد. کدام پرس‌وجو درست است؟",
                [$"SELECT total FROM orders WHERE total >= {limit + 2}", $"SELECT order_id FROM orders WHERE total > {limit + 2}", $"SELECT order_id FROM orders WHERE total >= {limit + 2}"], 2, seed,
                "ستون خروجی order_id است. شرط باید مبلغ مساوی با حد را هم بپذیرد."),
            new("فیلتر ردیف", $"در انبار، کالای {first} موجودی {firstQty}، کالای {first + 1} موجودی {secondQty} و کالای {first + 2} موجودی {thirdQty} دارد. خروجی `SELECT id FROM stock WHERE qty >= {limit} ORDER BY id` چیست؟ شناسه‌ها را به‌ترتیب و با ویرگول جدا کن.",
                boundaryFirst ? $"{first},{first + 1}" : $"{first + 1},{first + 2}",
                $"موجودی {limit - 1} کمتر از حد است. هر دو موجودی {limit} و {limit + 2} پذیرفته می‌شوند. شناسهٔ ردیف‌های پذیرفته‌شده را به‌ترتیب بنویس.")
        ];
    }

    static StudyQuestion Number(string skill, string prompt, int answer, string feedback)
        => new(skill, prompt, answer.ToString(System.Globalization.CultureInfo.InvariantCulture), feedback);

    static StudyQuestion Option(string skill, string prompt, string[] options, int correct, int seed, string feedback)
    {
        var offset = (seed / 8 + seed % 8) % options.Length;
        return new(skill, prompt, ((correct - offset + options.Length) % options.Length).ToString(),
            feedback, [.. options.Skip(offset), .. options.Take(offset)]);
    }
}
