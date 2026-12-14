namespace ILearn.Tests;

static class CurriculumTestBuilder
{
    public static CurriculumSnapshot Build()
    {
        Course[] courses =
        [
            new(Lesson.CSharpCoreSubject, "C# Core مصاحبه‌محور", "C# Core (مسیر بازار کار)", "مسیر مصاحبه‌محور C# و مباحث کلیدی بک‌اند"),
            new(Lesson.RestApiCoreSubject, "REST API Core مصاحبه‌محور", "REST API Core (مسیر بازار کار)", "مسیر مصاحبه‌محور طراحی REST API و ASP.NET Core")
        ];

        Lesson[] lessons =
        [
            new()
            {
                Id = "CSJ00",
                CourseId = Lesson.CSharpCoreSubject,
                Phase = 0,
                PhaseTitle = "شروع از صفر و مفاهیم پایه",
                Title = "متغیرها، ساختار برنامه و حلقه",
                Objective = "تشخیص مقدار، نوع و رفع خطای اولیه در C#",
                Summary = "آشنایی گام‌به‌گام با نوع‌های پایه، اندیس آرایه و اجرای برنامه در .NET.",
                Example = "int count = 2;\nConsole.WriteLine(count + 3);",
                ExampleOutput = "5",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "ساختار متغیرها و نوع‌ها",
                        Goal = "تعیین مقدار و نوع درست متغیر در C#",
                        Text = "متغیر پیش از استفاده باید مقداردهی شود.\n```csharp\nint count = 2;\n```",
                        CommonMistake = "استفاده از متغیر پیش از مقداردهی اولیه",
                        Practice = new("یک متغیر شمارنده تعریف کن.", "تعریف int با مقدار اولیه معتبر", ShowWithActivity: false),
                        ActivityIds = ["constraints", "order-flow", "match-types"]
                    },
                    new()
                    {
                        ResumeIndex = 2,
                        Title = "یافتن خطای خط کد و تکمیل",
                        Goal = "تشخیص خط معیوب در حلقه و تکمیل عبارت",
                        Text = "اندیس آرایه از صفر تا طول منهای یک است.\n```csharp\nfor (int i = 0; i < items.Length; i++)\n```",
                        CommonMistake = "استفاده از <= به‌جای < روی طول آرایه",
                        Practice = new("شرط پایان حلقه را بررسی کن.", "توضیح خطای اندیس خارج از محدوده", ShowWithActivity: false),
                        ActivityIds = ["trace", "fill-blank"]
                    },
                    new()
                    {
                        ResumeIndex = 3,
                        Title = "کارگاه عملی متد جمع",
                        Goal = "پیاده‌سازی متد جمع اعداد آرایه",
                        Text = "جمع اعضای آرایه را با حلقه بنویس.",
                        CommonMistake = "فراموش‌کردن مقدار اولیه جمع",
                        Practice = new("خروجی متد برای آرایه خالی را توضیح بده.", "برگشت صفر برای آرایه خالی", ShowWithActivity: true),
                        ActivityIds = ["workshop", "explain"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "constraints",
                        Kind = "choice",
                        Title = "انتخاب نوع مناسب",
                        Prompt = "کدام تعریف برای شمارندهٔ صحیح درست است؟",
                        Options = ["int count = 0;", "bool count = 0;"],
                        Answers = ["0"],
                        OptionHints = ["", "نوع bool فقط true یا false می‌گیرد."],
                        Hint = "نوع عدد صحیح را انتخاب کن.",
                        Solution = "int count = 0;",
                        Explanation = "int برای نگهداری اعداد صحیح است."
                    },
                    new()
                    {
                        Id = "order-flow",
                        Kind = "order",
                        Title = "ترتیب اجرای برنامه",
                        Prompt = "مراحل ساخت و اجرای پروژه را به ترتیب بچین.",
                        Options = ["نوشتن کد", "ساخت با build", "اجرا"],
                        Answers = ["0", "1", "2"],
                        AcceptedAnswers = ["0,1,2"],
                        Hint = "پیش از اجرا باید کد نوشته و ساخته شود.",
                        Solution = "نوشتن کد، build، سپس اجرا.",
                        Explanation = "اجرا بر خروجی build تکیه دارد."
                    },
                    new()
                    {
                        Id = "match-types",
                        Kind = "match",
                        Title = "تطبیق نوع‌ها",
                        Prompt = "هر نام نوع را به کاربردش وصل کن.",
                        Rows = ["int", "bool"],
                        Options = ["درست/نادرست", "عدد صحیح"],
                        Answers = ["0:1", "1:0"],
                        Hint = "int برای عدد است.",
                        Solution = "int عدد صحیح و bool منطقی است.",
                        Explanation = "تطبیق نوع‌های پایه."
                    },
                    new()
                    {
                        Id = "trace",
                        Kind = "bug-line",
                        Title = "تشخیص خط معیوب",
                        Prompt = "در کدام خط خطای اندیس رخ می‌دهد؟",
                        Code = "int[] items = { 1, 2 };\nConsole.WriteLine(items[2]);",
                        Answers = ["2"],
                        Hint = "طول آرایه دو است.",
                        Solution = "خط ۲: items[2] خارج از محدوده است.",
                        Explanation = "اندیس‌های معتبر ۰ و ۱ هستند."
                    },
                    new()
                    {
                        Id = "fill-blank",
                        Kind = "fill-blank",
                        AnswerFormat = "code",
                        Title = "تکمیل شرط",
                        Prompt = "شرط توقف حلقه پیش از طول آرایه را بنویس.",
                        Placeholder = "عبارت مقایسه",
                        Hint = "از < استفاده کن.",
                        Solution = "i < items.Length",
                        AcceptedAnswers = ["i<items.Length"],
                        Explanation = "کمتر از طول از خطا جلوگیری می‌کند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        Title = "جمع آرایه",
                        Prompt = "متد Sum(int[] items) را پیاده‌سازی کن.",
                        Code = "int Sum(int[] items)\n{\n}",
                        Placeholder = "بدنهٔ متد Sum به C#",
                        Hint = "روی عناصر حلقه بزن.",
                        Solution = "مجموع تمام عناصر آرایه را برمی‌گرداند.",
                        SolutionCode = "int Sum(int[] items) { int s = 0; foreach (var x in items) s += x; return s; }",
                        Explanation = "باید با آرایه خالی هم صفر برگرداند."
                    },
                    new()
                    {
                        Id = "explain",
                        Kind = "explain",
                        AnswerFormat = "text",
                        Title = "توضیح مقداردهی اولیه",
                        Prompt = "چرا باید متغیر محلی را پیش از خواندن مقداردهی کرد؟",
                        Placeholder = "دلیل را کوتاه توضیح بده",
                        Hint = "قانون definite assignment کامپایلر را بگو.",
                        Solution = "کامپایلر C# اجازهٔ خواندن متغیر محلی مقداردهی‌نشده را نمی‌دهد تا از مقدار تصادفی جلوگیری شود.",
                        Explanation = "قاعدهٔ definite assignment در زمان کامپایل خطا می‌دهد."
                    }
                ]
            },
            new()
            {
                Id = "CSJ01",
                CourseId = Lesson.CSharpCoreSubject,
                Phase = 1,
                PhaseTitle = "مدل حافظه و نوع‌ها",
                Title = "حافظه و باکسینگ در C#",
                Objective = "تشخیص محل واقعی ذخیرهٔ struct و جلوگیری از باکسینگ پنهان",
                Summary = "بررسی تفاوت انتقال مقداری و ارجاعی و آثار باکسینگ روی Heap.",
                Example = "int x = 5;\nConsole.WriteLine(x);",
                ExampleOutput = "5",
                Prerequisites = ["CSJ00"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مدل Stack و Heap واقعی",
                        Goal = "شناخت محل ذخیره فیلد struct درون کلاس",
                        Text = "وقتی struct فیلد کلاس باشد درون Heap ذخیره می‌شود.",
                        CommonMistake = "تصور همیشگی Stack بودن struct",
                        Practice = new("توضیح بده struct درون کلاس کجا ذخیره می‌شود.", "روی Heap داخل همان شیء کلاس", ShowWithActivity: true),
                        ActivityIds = ["memory-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "ساخت کتابخانه بدون باکسینگ",
                        Goal = "جداسازی متد ژنریک کمکی در فایل جداگانه",
                        Text = "با قید ژنریک بدون باکسینگ کار کن.",
                        CommonMistake = "تبدیل struct به object هنگام ارسال",
                        Practice = new("تفاوت object و ژنریک را بنویس.", "ژنریک از باکسینگ جلوگیری می‌کند", ShowWithActivity: true),
                        ActivityIds = ["multi-file-workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "memory-choice",
                        Kind = "choice",
                        Title = "انتخاب محل ذخیره",
                        Prompt = "فیلد struct داخل class کجا می‌نشیند؟",
                        Options = ["روی Heap", "روی Stack"],
                        Answers = ["0"],
                        OptionHints = ["", "فقط متغیرهای محلی مستقل ممکن است روی Stack بمانند."],
                        Hint = "به عمر شیء پدر فکر کن.",
                        Solution = "روی Heap",
                        Explanation = "فیلد جزئی از بدنهٔ شیء کلاس روی Heap است."
                    },
                    new()
                    {
                        Id = "multi-file-workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        Title = "کارگاه دو فایلی ژنریک",
                        Prompt = "متد کمکی PrintValue<T> را بنویس تا با Library.cs کار کند.",
                        Code = "PrintValue(42);",
                        Placeholder = "کد متد اصلی را بنویس",
                        Hint = "از متد ژنریک در Library.cs کمک بگیر.",
                        Solution = "متد ژنریک مقدار را بدون باکسینگ چاپ می‌کند.",
                        SolutionCode = "Helper.PrintValue(42);",
                        ReferenceFiles = new() { ["Library.cs"] = "static class Helper { public static void PrintValue<T>(T value) => Console.WriteLine(value); }" },
                        Explanation = "فایل کتابخانه و فایل برنامه با هم کار می‌کنند."
                    }
                ],
                JobReady = new(
                    IsFoundationPrimer: false,
                    ProblemSolved: "درک مدل واقعی حافظه برای پرهیز از تخصیص اضافه.",
                    WhenNotToUse: "در DTOهای معمولی نیازی به struct بزرگ نیست.",
                    EssentialPrerequisitesNote: "آشنایی پایه با نوع‌های C#.",
                    ReviewDeepSummary: "محل ذخیره تابع عمر ظرف نگهدارنده است؛ تبدیل struct به interface باعث Boxing می‌شود.",
                    RedFlags: ["ادعای همیشگی Stack بودن struct", "نداشتن اطلاع از هزینهٔ Boxing"],
                    Interview: new(
                        ScenarioTitle: "باکسینگ پنهان در سرویس سفارش ShopCore",
                        MainQuestion: "چرا پاس‌دادن struct به متد object هزینه دارد؟",
                        Code: "object b = new Point();",
                        FollowUps: ["تفاوتش با ژنریک چیست؟", "چطور قید `where T : struct` رفتار IL را عوض می‌کند؟"],
                        ModelAnswer: "Boxing باعث ساخت شیء جدید و کپی بایت‌ها روی Heap می‌شود و متد ژنریک با constraint این هزینه را حذف می‌کند.",
                        Rubric:
                        [
                            new("توضیح Boxing و تخصیص Heap", 60, "انکار کپی شدن روی Heap"),
                            new("پیشنهاد ژنریک به‌جای object", 40, "")
                        ]),
                    AdditionalInterviews:
                    [
                        new(
                            ScenarioTitle: "کپی دفاعی در ارسال readonly struct با in",
                            MainQuestion: "تفاوت ارسال struct معمولی و readonly struct با کلیدواژهٔ in چیست؟",
                            Code: "void Handle(in OrderSummary meta) { }",
                            FollowUps: ["چرا در متد غیر-readonly کپی مخفی رخ می‌دهد؟", "چه زمانی `ref readonly` به جای `in` بهتر است؟"],
                            ModelAnswer: "برای struct غیر-readonly کامپایلر هنگام تماس متد، یک کپی دفاعی می‌سازد تا تغییر ناخواسته رخ ندهد؛ در readonly struct ارجاع بدون کپی منتقل می‌شود.",
                            Rubric:
                            [
                                new("توضیح Defensive Copy در struct معمولی", 60, "تصور عدم وجود کپی برای struct قابل تغییر"),
                                new("نبود کپی در readonly struct", 40, "")
                            ])
                    ])
            },
            new()
            {
                Id = "CSJ02",
                CourseId = Lesson.CSharpCoreSubject,
                Phase = 1,
                PhaseTitle = "مدل حافظه و نوع‌ها",
                Title = "تغییرناپذیری و ارجاع رشته‌ها",
                Objective = "تحلیل رفتار string و StringBuilder در پردازش متن",
                Summary = "بررسی تفاوت تخصیص در رشته‌های تغییرناپذیر و بافر متنی.",
                Example = "var text = \"ok\";\nConsole.WriteLine(text);",
                ExampleOutput = "ok",
                Prerequisites = ["CSJ01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "رشته‌های تغییرناپذیر",
                        Goal = "تشخیص ساخت شیء جدید در الحاق رشته",
                        Text = "هر الحاق مستقیم روی string یک شیء تازه می‌سازد.",
                        CommonMistake = "الحاق متوالی داخل حلقه بزرگ",
                        Practice = new("علت ساخت رشته جدید را بگو.", "تغییرناپذیری string روی Heap", ShowWithActivity: true),
                        ActivityIds = ["string-choice"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "string-choice",
                        Kind = "choice",
                        Title = "انتخاب ابزار الحاق در حلقه",
                        Prompt = "برای الحاق صدها رشته در حلقه چه کلاسی مناسب‌تر است؟",
                        Options = ["StringBuilder", "string + string"],
                        Answers = ["0"],
                        OptionHints = ["", "الحاق مستقیم رشته‌های موقت زیاد می‌سازد."],
                        Hint = "بافر قابل تغییر را انتخاب کن.",
                        Solution = "StringBuilder",
                        Explanation = "StringBuilder تخصیص‌های میانی را کاهش می‌دهد."
                    }
                ],
                JobReady = new(
                    IsFoundationPrimer: false,
                    ProblemSolved: "جلوگیری از فشار GC هنگام ساخت پیام‌های متنی.",
                    WhenNotToUse: "در الحاق دو یا سه رشته ثابت نیازی به StringBuilder نیست.",
                    EssentialPrerequisitesNote: "شناخت Heap و نوع مرجعی.",
                    ReviewDeepSummary: "string مرجعی و تغییرناپذیر است؛ StringBuilder بافر درجا ارائه می‌دهد.",
                    RedFlags: ["تصور اینکه += رشته موجود را تغییر می‌دهد"],
                    Interview: new(
                        ScenarioTitle: "فشار GC در ساخت گزارش متنی",
                        MainQuestion: "چرا الحاق رشته داخل حلقهٔ ۱۰ هزارتایی سرعت را می‌گیرد؟",
                        Code: "string res = \"\";\nfor (int i = 0; i < 10000; i++) res += i;",
                        FollowUps: ["در چه تعداد الحاق ساده، concat کافی است؟", "چه زمانی `DefaultInterpolatedStringHandler` بهینه‌تر عمل می‌کند؟"],
                        ModelAnswer: "هر بار شیء جدیدی روی Heap ساخته و کپی می‌شود و پیچیدگی O(n²) و فشار روی Gen0 ایجاد می‌کند.",
                        Rubric:
                        [
                            new("توضیح تخصیص O(n²) و فشار GC", 70, "تصور تغییر درجا"),
                            new("معرفی StringBuilder", 30, "")
                        ]))
            },
            new()
            {
                Id = "RAJ00",
                CourseId = Lesson.RestApiCoreSubject,
                Phase = 1,
                PhaseTitle = "مبانی HTTP و قرارداد REST",
                Title = "متدها، مسیرها و کدهای وضعیت HTTP",
                Objective = "تشخیص متد ایمن، تکرارپذیر و کد وضعیت مناسب در REST",
                Summary = "مرور قرارداد پایهٔ HTTP برای طراحی مسیر و کد بازگشتی دقیق.",
                Example = "app.MapGet(\"/api/orders/{id:int}\", (int id) => Results.Ok(new { id }));",
                ExampleOutput = "{\"id\":1}",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "متدهای GET، POST، PUT و DELETE",
                        Goal = "تفاوت عملیات خواندن، ساخت و جایگزینی کامل",
                        Text = "GET بدون اثر جانبی است و PUT منبع را کامل جایگزین می‌کند.",
                        CommonMistake = "ساخت یا حذف منبع با متد GET",
                        Practice = new("متد مناسب دریافت فهرست سفارش‌ها را بگو.", "GET /api/orders", ShowWithActivity: false),
                        ActivityIds = ["http-method"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "مسیر استاندارد REST",
                        Goal = "نام‌گذاری منبع به‌صورت جمع و سلسله‌مراتبی",
                        Text = "نام منبع در مسیر به‌صورت اسم جمع مثل `/api/orders` نوشته می‌شود.",
                        CommonMistake = "استفاده از فعل مثل `/api/getOrders` در URI",
                        Practice = new("مسیر درست گرفتن یک سفارش را بنویس.", "GET /api/orders/{id}", ShowWithActivity: true),
                        ActivityIds = ["http-route"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "http-method",
                        Kind = "choice",
                        Title = "انتخاب متد خواندن",
                        Prompt = "کدام متد HTTP فقط برای خواندن بدون اثر جانبی است؟",
                        Options = ["GET", "POST"],
                        Answers = ["0"],
                        OptionHints = ["", "POST تغییر وضعیت ایجاد می‌کند."],
                        Hint = "متد ایمن و کش‌پذیر را انتخاب کن.",
                        Solution = "GET",
                        Explanation = "GET باید ایمن و بدون اثر جانبی بماند."
                    },
                    new()
                    {
                        Id = "http-route",
                        Kind = "fill-blank",
                        AnswerFormat = "http",
                        Title = "نوشتن درخواست GET",
                        Prompt = "درخواست دریافت سفارش شماره ۹۰ را در قالب خط HTTP بنویس.",
                        Placeholder = "متد و مسیر مثل GET /api/...",
                        Hint = "از اسم جمع orders استفاده کن.",
                        Solution = "GET /api/orders/90",
                        AcceptedAnswers = ["get /api/orders/90"],
                        Explanation = "متد GET روی مسیر جمع و شناسه سفارش."
                    }
                ]
            },
            new()
            {
                Id = "RAJ01",
                CourseId = Lesson.RestApiCoreSubject,
                Phase = 1,
                PhaseTitle = "مبانی HTTP و قرارداد REST",
                Title = "طراحی خطای استاندارد و اعتبارسنجی",
                Objective = "برگرداندن ProblemDetails در خطاهای ورودی و پیش‌نیاز",
                Summary = "جداسازی خطای کلاینت از خطای سرور با RFC 9457 ProblemDetails.",
                Example = "return Results.Problem(statusCode: 400, title: \"Invalid request\");",
                ExampleOutput = "400 Bad Request",
                Prerequisites = ["RAJ00", "CSJ01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "پاسخ ProblemDetails در ASP.NET Core",
                        Goal = "ارسال بدنهٔ یکدست خطا بدون نشت StackTrace",
                        Text = "استفاده از `Results.ValidationProblem` یا `ProblemDetails` قرارداد خطا را یکدست می‌کند.",
                        CommonMistake = "بازگرداندن HTTP 200 با فیلد `{ ok: false }` در خطا",
                        Practice = new("چرا 200 برای خطای منطقی خطرناک است؟", "کلاینت و پروکسی آن را موفقیت فرض می‌کنند", ShowWithActivity: true),
                        ActivityIds = ["problem-choice"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "problem-choice",
                        Kind = "choice",
                        Title = "کد وضعیت ورودی نامعتبر",
                        Prompt = "برای دادهٔ ورودی نامعتبر کدام کد وضعیت مناسب است؟",
                        Options = ["400 Bad Request", "200 OK"],
                        Answers = ["0"],
                        OptionHints = ["", "کد 200 نشانهٔ موفقیت است."],
                        Hint = "کد خانوادهٔ 4xx را انتخاب کن.",
                        Solution = "400 Bad Request",
                        Explanation = "خطای اعتبارسنجی باید با 4xx برگردد."
                    }
                ],
                JobReady = new(
                    IsFoundationPrimer: false,
                    ProblemSolved: "جلوگیری از پاسخ‌های خطای ناهمگون در API.",
                    WhenNotToUse: "در فایل باینری دانلود موفق نیازی به ProblemDetails نیست.",
                    EssentialPrerequisitesNote: "آشنایی با HTTP status codeها.",
                    ReviewDeepSummary: "ProblemDetails (RFC 9457) ساختار یکدست خطا را با Content-Type: application/problem+json ارائه می‌دهد.",
                    RedFlags: ["برگرداندن 200 OK برای خطای اعتبارسنجی", "ارسال StackTrace در محیط Production"],
                    Interview: new(
                        ScenarioTitle: "نشت StackTrace یا کد ۲۰۰ در خطای API",
                        MainQuestion: "چرا نباید در خطای اعتبارسنجی کد ۲۰۰ همراه با پیام خطا برگردانیم؟",
                        Code: "return Ok(new { error = \"Invalid id\" });",
                        FollowUps: ["چه رسانه‌ای برای ProblemDetails استفاده می‌شود؟", "فیلد `traceId` چطور در `CustomizeProblemDetails` اضافه می‌شود؟"],
                        ModelAnswer: "کلاینت، کش و مانیتورینگ 200 را موفقیت تلقی می‌کنند؛ باید کد 400/422 و فرمت RFC 9457 ProblemDetails برگردد.",
                        Rubric:
                        [
                            new("توضیح معنایی 4xx و اثر بر مانیتورینگ/کلاینت", 60, "دفاع از 200 با فیلد error"),
                            new("اشاره به RFC 9457 / application/problem+json", 40, "")
                        ]))
            }
        ];

        var assessments = lessons.ToDictionary(l => l.Id, BuildVariants, StringComparer.Ordinal);
        return new CurriculumSnapshot(courses, lessons, assessments).Validate().RequirePublishedEdition();
    }

    public static CurriculumSnapshot BuildWithModularChapter()
    {
        var baseSnap = Build();
        var modularLesson = new Lesson
        {
            Id = "CSJ18",
            CourseId = Lesson.CSharpCoreSubject,
            Phase = 1,
            PhaseTitle = baseSnap.Lessons.First(l => l.Subject == Lesson.CSharpCoreSubject && l.Phase == 1).PhaseTitle,
            Title = "اجرای تنبل و بهینه‌سازی کوئری (ShopCore)",
            Objective = "شناخت Deferred Execution و رفع N+1 با Projection",
            Summary = "آشنایی عملی با IEnumerable vs IQueryable و آزمایشگاه‌های PRIMM.",
            Example = "var ids = new[] { 1, 2 }.ToList(); Console.WriteLine(ids.Count);",
            ExampleOutput = "2",
            Prerequisites = ["CSJ01"],
            Sessions =
            [
                new()
                {
                    ResumeIndex = 0,
                    SessionType = StudySessionType.Lesson,
                    EstimatedMinutes = 12,
                    Title = "اجرای تنبل و Projection",
                    Goal = "تفکیک اجرای تنبل و مادی‌سازی",
                    Text = "فیلتر روی IQueryable در SQL اجرا می‌شود و Select اندازه Payload را کم می‌کند.",
                    CommonMistake = "صدا زدن Count() و ToList() پیاپی روی جریان تنبل"
                }
            ],
            Activities = [],
            PracticalLabs =
            [
                new PracticalLab(
                    Id: "CSJ18-LAB-01",
                    SortOrder: 1,
                    Title: "آزمایشگاه شمارش در ShopCore",
                    LabTier: LabTier.MicroLab,
                    LabArchetype: LabArchetype.BugAndFix,
                    EstimatedMinutes: 15,
                    LinkedLessonResumeIndices: [0],
                    IsolatedModulePath: "src/ShopCore.Api/Features/Orders/Enumeration/Endpoint.cs",
                    RequiredPackagesAndSetup: "dotnet run --project src/ShopCore.Api",
                    InitialExperimentCode: "var x = new[] { 1, 2 };",
                    PredictPrompt: "خروجی شمارنده evalCount را پیش‌بینی کن.",
                    HowToRunAndObserve: "curl /labs/csj18/enumeration",
                    ExpectedInitialOutput: "evalCount = 4",
                    FixOrNextMissionAndAcceptanceCriteria: "حذف پیمایش دوباره و استفاده از Projection",
                    InterviewTrapHandsOnTest: null,
                    AntiPatternAndWhenNotToUse: null,
                    FailureModeAndEdgeCase: null,
                    TradeoffAndTestabilityCheck: null,
                    ReferenceSolutionSpoiler: "```csharp\nvar ids = new[] { 1 };\n```",
                    ReadmeLogTemplate: "## CSJ18-LAB-01\n- Fix enumeration trap")
            ],
            JobReady = new(
                IsFoundationPrimer: false,
                ProblemSolved: "حذف پیمایش چندباره و N+1 در کوئری سفارش‌های ShopCore.",
                WhenNotToUse: "وقتی Entity باید برای SaveChanges رهگیری شود از AsNoTracking استفاده نکن.",
                EssentialPrerequisitesNote: "تسلط بر مبانی C# و کلکسیون‌ها",
                ReviewDeepSummary: "Projection تک‌کوئری و حذف پیمایش تکراری در LINQ.",
                RedFlags: ["بارگذاری کل جدول قبل از Where", "N+1 در حلقه گزارش", "فراخوانی Count پیاپی"],
                UsesModularFlow: true,
                BriefingEstimatedMinutes: 7,
                InterviewEstimatedMinutes: 20,
                CoreQuestion: "چگونه از پیمایش تکراری و N+1 در کوئری جلوگیری کنیم؟",
                BigPicture: "کوئری فقط هنگام Materialize به SQL تبدیل می‌شود.",
                Interview: new(
                    ScenarioTitle: "گزارش کند سفارش‌ها در ShopCore",
                    MainQuestion: "چگونه گزارش کند سفارش‌ها را بدون N+1 اصلاح می‌کنی؟",
                    Code: "var list = db.Orders.ToList();",
                    FollowUps: ["چه زمانی AsSplitQuery نیاز به RepeatableRead دارد؟", "چطور از کارایی Covering Index روی `Orders` مطمئن می‌شویم؟"],
                    ModelAnswer: "با بردن فیلتر و Select روی IQueryable و AsNoTracking تک‌کوئری بساز.",
                    Rubric:
                    [
                        new("تشخیص Materialize زودهنگام", 50, "استفاده از ToList قبل از Where", LinkedLessonResumeIndex: 0, LinkedLabId: "CSJ18-LAB-01"),
                        new("طراحی Projection و AsNoTracking", 50, "رها کردن N+1", LinkedLessonResumeIndex: 0, LinkedLabId: "CSJ18-LAB-01")
                    ]))
        };

        var updatedLessons = baseSnap.Lessons.Append(modularLesson).ToList();
        var updatedAssessments = new Dictionary<string, StudyQuestion[][]>(baseSnap.StudyAssessments!, StringComparer.Ordinal)
        {
            ["CSJ18"] = []
        };
        return new CurriculumSnapshot(baseSnap.Courses, updatedLessons, updatedAssessments).Validate().RequirePublishedEdition();
    }

    static StudyQuestion[][] BuildVariants(Lesson lesson)
    {
        return lesson.Id switch
        {
            "CSJ00" =>
            [
                [
                    new("نوع متغیر", "پرسش تمرین ۱ CSJ00: کدام تعریف درست است؟", "0", "int برای عدد صحیح است.", ["int x = 1;", "var x;"])
                    { Kind = "choice", OptionHints = ["", "var بدون مقدار اولیه خطاست."] },
                    new("تشخیص خط", "خط خطای CSJ00 تمرینی را مشخص کن:", "2", "اندیس ۲ خارج از آرایه دوتایی است.", null)
                    { Kind = "bug-line", Code = "int[] a = { 1, 2 };\nint x = a[2];" }
                ],
                [
                    new("نوع متغیر", "پرسش جایگزین CSJ00: چند گزاره درست‌اند؟", "0,2", "int و bool انواع پایه هستند.", ["int مجاز است", "string مقداری است", "bool مجاز است"])
                    { Kind = "multi-choice", OptionHints = ["", "string نوع مرجعی است.", ""] },
                    new("تشخیص خط", "خط خطای CSJ00 بازیابی را بیاب:", "2", "تقسیم بر صفر در خط ۲ رخ می‌دهد.", null)
                    { Kind = "bug-line", Code = "int x = 5;\nint y = x / 0;" }
                ],
                [
                    new("نوع متغیر", "آزمون ۱ CSJ00: کلیدواژهٔ خواندن عدد ثابت را بنویس.", "const", "const در زمان کامپایل ثابت است.", null)
                    { Kind = "code-blank", Placeholder = "کلیدواژه" },
                    new("تشخیص خط", "مقدار خروجی `int a = 4 + 2;` چیست؟", "6", "جمع عددها ۶ است.", null)
                    { Kind = "number" }
                ],
                [
                    new("نوع متغیر", "آزمون ۲ CSJ00: کد مقایسه غلط را به تساوی اصلاح کن.", "a == b", "برای مقایسه == لازم است.", null)
                    { Kind = "code-fix", Code = "bool same = a = b;" },
                    new("تشخیص خط", "مقدار خروجی `int b = 9 - 2;` چند می‌شود؟", "7", "تفریق ۹ منهای ۲ برابر ۷ است.", null)
                    { Kind = "number" }
                ],
                [
                    new("نوع متغیر", "آزمون ۳ CSJ00: مراحل ساخت را به ترتیب درست بگذار.", "0,1", "ابتدا کد بنویس سپس بساز.", ["بنویس", "بساز"])
                    { Kind = "order", AcceptedAnswers = ["1,0"] },
                    new("تشخیص خط", "اصطلاح نگهداری مقدار پس از بسته شدن دامنه چیست؟", "closure", "بستار یا closure.", null)
                    { Kind = "text", AcceptedAnswers = ["بستار"] }
                ]
            ],
            _ => Enumerable.Range(0, 5).Select(variant => new[]
            {
                new StudyQuestion(
                    $"مهارت یکم {lesson.Id}",
                    $"{lesson.Id}-V{variant}-Q1: بهترین گزینه را انتخاب کن.",
                    (variant % 2).ToString(),
                    $"توضیح {lesson.Id} نسخه {variant} پرسش اول.",
                    [$"گزینه الف {lesson.Id} #{variant}", $"گزینه ب {lesson.Id} #{variant}"])
                {
                    Kind = "choice",
                    OptionHints = variant % 2 == 0 ? ["", "گزینه دوم نادرست است."] : ["گزینه اول نادرست است.", ""]
                },
                new StudyQuestion(
                    $"مهارت دوم {lesson.Id}",
                    $"{lesson.Id}-V{variant}-Q2: حاصل عبارت `(variant + 1) * 2` چند است؟",
                    ((variant + 1) * 2).ToString(),
                    $"پاسخ عددی {(variant + 1) * 2} است.",
                    null)
                {
                    Kind = "number"
                }
            }).ToArray()
        };
    }
}
