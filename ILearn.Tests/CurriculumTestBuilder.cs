namespace ILearn.Tests;

static class CurriculumTestBuilder
{
    public static CurriculumSnapshot Build()
    {
        Course[] courses =
        [
            new(Lesson.CSharpSubject, "C#", "C# و معماری نرم‌افزار", "مبانی زبان C# و ساختار کدنویسی"),
            new(Lesson.RestApiSubject, "REST API", "طراحی REST API", "قراردادهای HTTP و APIهای پایدار"),
            new(Lesson.SqlSubject, "SQL", "مبانی SQL", "پرس‌وجو، فیلتر و گروه‌بندی در SQL"),
            new(Lesson.PostgreSqlSubject, "PostgreSQL", "PostgreSQL عملی", "ایندکس، قفل و بهینه‌سازی در PostgreSQL")
        ];

        CodeTemplate[] templates =
        [
            new("implement", "پیاده‌سازی", "کد خواسته‌شده را از ابتدا بنویس."),
            new("complete", "تکمیل کد", "بخش ناتمام کد را کامل کن."),
            new("repair", "تصحیح کد", "باگ منطقی یا ساختاری کد را برطرف کن."),
            new("optimize", "بهینه‌سازی", "پرس‌وجو یا الگوریتم را بهینه‌تر کن."),
            new("predict", "پیش‌بینی رفتار", "خروجی یا رفتار کد را پیش‌بینی کن.", CodeAnswer: false),
            new("debug", "عیب‌یابی", "علت خطا و راه‌حل آن را بنویس.")
        ];

        CodeSubject[] codeSubjects =
        [
            new(Lesson.CSharpSubject, "C#", Lesson.CSharpSubject),
            new(Lesson.RestApiSubject, "REST API", Lesson.RestApiSubject),
            new(Lesson.SqlSubject, "SQL", Lesson.SqlSubject),
            new(Lesson.PostgreSqlSubject, "PostgreSQL", Lesson.PostgreSqlSubject),
            new("redis", "Redis", null)
        ];

        Lesson[] lessons =
        [
            new()
            {
                Id = "R001",
                CourseId = Lesson.CSharpSubject,
                Phase = 1,
                PhaseTitle = "مبانی و ساختار",
                Title = "متغیرها و قرارداد ساخت",
                Objective = "تشخیص مقدار، نوع و رفع خطای اولیه",
                Summary = "خلاصهٔ فصل اول دربارهٔ متغیرها و قرارداد ساخت.",
                Example = "int count = 2;\nConsole.WriteLine(count + 3);",
                ExampleOutput = "5",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "ساختار متغیرها",
                        Goal = "تعیین مقدار درست متغیر در C#",
                        Text = "متغیر پیش از استفاده باید مقداردهی شود.\n```csharp\nint count = 2;\n```",
                        CommonMistake = "استفاده از متغیر پیش از مقداردهی اولیه",
                        Practice = new("یک متغیر شمارنده تعریف کن.", "تعریف int با مقدار اولیه معتبر", ShowWithActivity: false),
                        ActivityIds = ["constraints"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "یافتن خطای خط کد",
                        Goal = "تشخیص خط معیوب در حلقه",
                        Text = "اندیس آرایه از صفر تا طول منهای یک است.\n```csharp\nfor (int i = 0; i < items.Length; i++)\n```",
                        CommonMistake = "استفاده از <= به‌جای < روی طول آرایه",
                        Practice = new("شرط پایان حلقه را بررسی کن.", "توضیح خطای اندیس خارج از محدوده", ShowWithActivity: false),
                        ActivityIds = ["trace"]
                    },
                    new()
                    {
                        ResumeIndex = 2,
                        Title = "کارگاه عملی",
                        Goal = "پیاده‌سازی متد جمع اعداد",
                        Text = "جمع اعضای آرایه را با حلقه بنویس.",
                        CommonMistake = "فراموش‌کردن مقدار اولیه جمع",
                        Practice = new("خروجی متد برای آرایه خالی را توضیح بده.", "برگشت صفر برای آرایه خالی", ShowWithActivity: true),
                        ActivityIds = ["workshop"]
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
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "جمع آرایه",
                        Prompt = "متد Sum(int[] items) را پیاده‌سازی کن.",
                        Code = "int Sum(int[] items)\n{\n}",
                        Hint = "روی عناصر حلقه بزن.",
                        Solution = "مجموع تمام عناصر آرایه را برمی‌گرداند.",
                        SolutionCode = "int Sum(int[] items) { int s = 0; foreach (var x in items) s += x; return s; }",
                        Explanation = "باید با آرایه خالی هم صفر برگرداند."
                    }
                ]
            },
            new()
            {
                Id = "R002",
                CourseId = Lesson.CSharpSubject,
                Phase = 1,
                PhaseTitle = "مبانی و ساختار",
                Title = "توالی و ارجاع چندفایلی",
                Objective = "مرتب‌سازی مراحل ساخت و جداسازی کتابخانه",
                Summary = "خلاصهٔ فصل دوم.",
                Example = "var message = \"ok\";\nConsole.WriteLine(message);",
                ExampleOutput = "ok",
                Prerequisites = ["R001"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مرتب‌سازی مراحل",
                        Goal = "ترتیب درست آماده‌سازی و اجرا",
                        Text = "ابتدا ساخت و سپس اجرا.\n```csharp\ndotnet build\n```",
                        CommonMistake = "اجرای خروجی قدیمی پیش از build",
                        Practice = new("مراحل ساخت را بنویس.", "ساخت پروژه پیش از اجرا"),
                        ActivityIds = ["order-flow"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه دو فایلی",
                        Goal = "تفکیک کتابخانه و اجرا",
                        Text = "کد اصلی در Program.cs و منطق در Library.cs قرار می‌گیرد.",
                        CommonMistake = "درهم‌تنیدگی منطق و خروجی",
                        Practice = new("نقش فایل کتابخانه چیست؟", "نگهداری منطق قابل آزمون"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "order-flow",
                        Kind = "order",
                        Title = "ترتیب آماده‌سازی",
                        Prompt = "مراحل اجرای پروژه را مرتب کن.",
                        Options = ["ساخت پروژه", "تست کد", "انتشار"],
                        Answers = ["0", "1", "2"],
                        AcceptedAnswers = ["1,0,2"],
                        Hint = "انتشار آخرین گام است.",
                        Solution = "ساخت پروژه، تست و سپس انتشار.",
                        Explanation = "انتشار پیش از ساخت ممکن نیست."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "complete",
                        Title = "جداکردن کتابخانه",
                        Prompt = "فایل Program.cs و Library.cs را تکمیل کن.",
                        Code = "Console.WriteLine(Helper.Greet());",
                        Hint = "از متد کمکی استاتیک استفاده کن.",
                        Solution = "فراخوانی Helper.Greet از فایل دوم.",
                        SolutionCode = "Console.WriteLine(Helper.Greet());",
                        ReferenceFiles = new()
                        {
                            ["Program.cs"] = "Console.WriteLine(Helper.Greet());",
                            ["Library.cs"] = "static class Helper { public static string Greet() => \"hi\"; }"
                        },
                        Explanation = "هر دو فایل باید هماهنگ باشند."

                    }
                ]
            },
            new()
            {
                Id = "R003",
                CourseId = Lesson.CSharpSubject,
                Phase = 2,
                PhaseTitle = "ساختارهای تطبیق و اصلاح",
                Title = "تطبیق مفاهیم و باگ‌زدایی",
                Objective = "تطبیق نگاشت‌ها و اصلاح شرط مقایسه",
                Summary = "خلاصهٔ فصل سوم.",
                Example = "bool same = a == b;",
                ExampleOutput = "True",
                Prerequisites = ["R002"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "تطبیق انواع",
                        Goal = "اتصال هر نوع به کاربردش",
                        Text = "انواع مقداری و مرجعی تفاوت حافظه دارند.",
                        CommonMistake = "اشتباه‌گرفتن struct و class",
                        Practice = new("تفاوت کپی را توضیح بده.", "کپی مقدار در struct و مرجع در class"),
                        ActivityIds = ["match-types"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه اصلاح",
                        Goal = "تصحیح مقایسه در کد",
                        Text = "استفاده از == در برابر =",
                        CommonMistake = "انتساب به جای مقایسه",
                        Practice = new("عملگر تساوی را نام ببر.", "=="),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "match-types",
                        Kind = "match",
                        Title = "تطبیق نوع و رفتار",
                        Prompt = "هر نوع را به رفتار درست وصل کن.",
                        Rows = ["int", "string"],
                        Options = ["رشتهٔ تغییرناپذیر", "عدد صحیح مقداری"],
                        Answers = ["0:1", "1:0"],
                        Hint = "string تغییرناپذیر است.",
                        Solution = "int مقداری و string تغییرناپذیر است.",
                        Explanation = "تطبیق نوع داده و رفتار حافظه."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "repair",
                        Title = "اصلاح شرط مقایسه",
                        Prompt = "باگ انتساب درون شرط را اصلاح کن.",
                        Code = "bool isReady = false;\nif (isReady == true) { }",
                        Hint = "عملگر مقایسه را بررسی کن.",
                        Solution = "شرط بولی مستقیم یا مقایسه با ==.",
                        SolutionCode = "if (isReady) { }",
                        Explanation = "پرهیز از انتساب اشتباه."

                    }
                ]
            },
            new()
            {
                Id = "API001",
                CourseId = Lesson.RestApiSubject,
                Phase = 1,
                PhaseTitle = "قراردادهای HTTP",
                Title = "هدر و کد وضعیت HTTP",
                Objective = "تشخیص هدرهای درخواست و پاسخ API",
                Summary = "خلاصهٔ فصل REST.",
                Example = "GET /items HTTP/1.1\nAccept: application/json",
                ExampleOutput = "200 OK",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "تکمیل هدر",
                        Goal = "تعیین نام هدر نوع محتوا",
                        Text = "هدر استاندارد نوع بدنه Content-Type است.\n```http\nContent-Type: application/json\n```",
                        CommonMistake = "نوشتن نام غیرمتعارف برای هدر JSON",
                        Practice = new("هدر پاسخ JSON چیست؟", "Content-Type"),
                        ActivityIds = ["fill-header"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه عیب‌یابی",
                        Goal = "یافتن علت خطای 415",
                        Text = "نبود Content-Type معتبر باعث 415 می‌شود.",
                        CommonMistake = "ارسال JSON با text/plain",
                        Practice = new("کد ۴۱۵ یعنی چه؟", "نوع رسانه پشتیبانی نمی‌شود"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "fill-header",
                        Kind = "fill-blank",
                        AnswerFormat = "http",
                        Placeholder = "نام هدر HTTP",
                        Title = "نام هدر بدنه",
                        Prompt = "نام هدر استاندارد نوع بدنه در HTTP را بنویس.",
                        Hint = "با Content شروع می‌شود.",
                        Solution = "Content-Type",
                        AcceptedAnswers = ["content-type"],
                        Explanation = "Content-Type فرمت بدنه را مشخص می‌کند."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "debug",
                        Title = "رفع خطای 415",
                        Prompt = "کد کلاینت HTTP را برای ارسال JSON درست کن.",
                        Code = "client.PostAsync(\"/api/items\", content);",
                        Hint = "مدیا تایپ را application/json بگذار.",
                        Solution = "تنظیم هدر Content-Type روی application/json.",
                        SolutionCode = "new StringContent(json, Encoding.UTF8, \"application/json\")",
                        Explanation = "سرور بدون Content-Type مناسب خطای 415 برمی‌گرداند."

                    }
                ]
            },
            new()
            {
                Id = "SQL001",
                CourseId = Lesson.SqlSubject,
                Phase = 1,
                PhaseTitle = "پرس‌وجوی پایه",
                Title = "فیلترکردن سطرها با WHERE",
                Objective = "انتخاب ستون و فیلترکردن ردیف‌ها در SQL",
                Summary = "خلاصهٔ فصل اول SQL.",
                Example = "SELECT id FROM books WHERE available = true;",
                ExampleOutput = "1",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "اصلاح پرس‌وجوی فیلتر",
                        Goal = "تصحیح کلیدواژهٔ جدول در SELECT",
                        Text = "ساختار پایه SELECT ستون FROM جدول WHERE شرط است.\n```sql\nSELECT id FROM copies WHERE title_id = 3;\n```",
                        CommonMistake = "جابه‌جایی WHERE و FROM",
                        Practice = new("یک کوئری روی copies بنویس.", "انتخاب با WHERE title_id = 3", ShowWithActivity: false),
                        ActivityIds = ["repair-select"]
                    },
                    new()
                    {
                        ResumeIndex = 2,
                        Title = "کارگاه عملی SQL",
                        Goal = "نوشتن پرس‌وجوی فیلتر سفارش‌ها",
                        Text = "سفارش‌های باز را با WHERE انتخاب کن.\n```sql\nSELECT id FROM orders WHERE status = 'open';\n```",
                        CommonMistake = "استفاده از دابل‌کوتیشن برای مقدار رشته‌ای",
                        Practice = new("چرا در SQL از تکی استفاده می‌شود؟", "تفکیک شناسه و رشته"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "repair-select",
                        Kind = "repair",
                        AnswerFormat = "code",
                        Title = "اصلاح عبارت SQL",
                        Prompt = "عبارت SELECT اشتباه را اصلاح کن.",
                        Code = "SELECT id FORM copies WHERE title_id = 3;",
                        Hint = "کلیدواژهٔ جدول را درست بنویس.",
                        Solution = "جایگزینی FORM با FROM.",
                        SolutionCode = "SELECT id FROM copies WHERE title_id = 3;",
                        RubricCriteria = ["استفاده از FROM پیش از نام جدول"],
                        Explanation = "ساختار درست باید FROM داشته باشد."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "پرس‌وجوی سفارش‌های فعال",
                        Prompt = "شناسه‌های جدول orders با وضعیت active را بگیر.",
                        Code = "-- بنویس",
                        Hint = "از سینگل کوتیشن برای 'active' استفاده کن.",
                        Solution = "فیلتر رشته با برابری دقیق.",
                        SolutionCode = "SELECT id FROM orders WHERE status = 'active';",
                        Explanation = "رشته‌ها در SQL حساس به حروف بزرگ و کوچک هستند."

                    }
                ]
            },
            new()
            {
                Id = "SQL002",
                CourseId = Lesson.SqlSubject,
                Phase = 1,
                PhaseTitle = "پرس‌وجوی پایه",
                Title = "تجمع و گروه‌بندی",
                Objective = "محاسبهٔ تعداد ردیف در هر گروه",
                Summary = "خلاصهٔ فصل دوم SQL.",
                Example = "SELECT category, COUNT(*) FROM books GROUP BY category;",
                ExampleOutput = "tech | 4",
                Prerequisites = ["SQL001"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "توضیح GROUP BY",
                        Goal = "شناخت فرق WHERE و HAVING",
                        Text = "HAVING شرط روی گروه‌ها را اعمال می‌کند.",
                        CommonMistake = "آوردن COUNT در WHERE",
                        Practice = new("کاربرد HAVING چیست؟", "فیلتر پس از GROUP BY"),
                        ActivityIds = ["explain-join"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه بهینه‌سازی SQL",
                        Goal = "حذف مرتب‌سازی اضافی",
                        Text = "ستون اضافی در GROUP BY هزینه می‌افزاید.",
                        CommonMistake = "انتخاب ستون غیرتجمعی بیرون GROUP BY",
                        Practice = new("تفاوت COUNT(*) و COUNT(col) چیست؟", "شمارش NULL"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "explain-join",
                        Kind = "explain",
                        AnswerFormat = "text",
                        Title = "تفاوت WHERE و HAVING",
                        Prompt = "تفاوت WHERE و HAVING را توضیح بده.",
                        Hint = "زمان اجرا پیش و پس از گروه‌بندی را مقایسه کن.",
                        Solution = "WHERE پیش از گروه‌بندی و HAVING پس از GROUP BY فیلتر می‌کند.",
                        Explanation = "توضیح زمان اعمال شرط."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "optimize",
                        Title = "بهینه‌سازی شمارش",
                        Prompt = "کوئری شمارش را تنها به یک پیمایش خلاصه کن.",
                        Code = "SELECT user_id FROM logs;",
                        Hint = "از GROUP BY با یک شاخص مناسب استفاده کن.",
                        Solution = "گروه‌بندی و شمارش مستقیم.",
                        SolutionCode = "SELECT user_id, COUNT(*) FROM logs GROUP BY user_id;",
                        Explanation = "کاهش انتقال داده و استفاده از تجمع SQL."

                    }
                ]
            },
            new()
            {
                Id = "PG01",
                CourseId = Lesson.PostgreSqlSubject,
                Phase = 1,
                PhaseTitle = "ایندکس و اجرا",
                Title = "ساخت ایندکس B-Tree در PostgreSQL",
                Objective = "انتخاب ایندکس مناسب برای فیلتر تساوی و ترتیب",
                Summary = "خلاصهٔ فصل اول PostgreSQL.",
                Example = "CREATE INDEX idx_orders_user ON orders (user_id);",
                ExampleOutput = "CREATE INDEX",
                Prerequisites = ["SQL002"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "کاربرد ایندکس",
                        Goal = "تشخیص ایندکس پیش‌فرض B-Tree",
                        Text = "B-Tree از برابری و بازه پشتیبانی می‌کند.\n```sql\nCREATE INDEX idx_orders_user ON orders (user_id);\n```",
                        CommonMistake = "ساخت ایندکس روی هر ستون بدون بررسی الگوی خواندن",
                        Practice = new("هزینهٔ ایندکس اضافه در نوشتن چیست؟", "کندشدن INSERT/UPDATE"),
                        ActivityIds = ["pg-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه ایندکس",
                        Goal = "طراحی ایندکس سفارش کاربر",
                        Text = "برای فیلتر user_id روی orders ایندکس بساز.",
                        CommonMistake = "ترتیب برعکس در ایندکس مرکب",
                        Practice = new("پیشوند سمت چپ چه نقشی دارد؟", "بهره‌گیری از بخش اول کلید"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "pg-choice",
                        Kind = "choice",
                        Title = "انتخاب ساختار ایندکس",
                        Prompt = "ایندکس پیش‌فرض در PostgreSQL برای بازه و تساوی کدام است؟",
                        Options = ["GIN", "B-Tree"],
                        Answers = ["1"],
                        OptionHints = ["GIN برای آرایه و JSONB و متن کامل است.", ""],
                        Hint = "رایج‌ترین نوع ایندکس جدولی را انتخاب کن.",
                        Solution = "B-Tree",
                        Explanation = "B-Tree هم برابری و هم مرتب‌سازی را پوشش می‌دهد."

                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "ساخت ایندکس روی orders",
                        Prompt = "ایندکس روی user_id جدول orders بساز.",
                        Code = "-- CREATE INDEX",
                        Hint = "از نام‌گذاری idx_orders_user استفاده کن.",
                        Solution = "تعریف ایندکس B-Tree روی user_id.",
                        SolutionCode = "CREATE INDEX idx_orders_user ON orders (user_id);",
                        ReferenceFiles = new()
                        {
                            ["schema.sql"] = "CREATE TABLE orders(id int, user_id int); CREATE INDEX idx_orders_user ON orders (user_id);"
                        },
                        Explanation = "ایندکس بازیابی سطرهای یک کاربر را تسریع می‌کند."

                    }
                ]
            }
        ];

        var assessments = lessons.ToDictionary(lesson => lesson.Id, BuildVariants, StringComparer.Ordinal);

        CodeExercise[] samples =
        [
            new()
            {
                Subject = "redis",
                Technology = "Redis",
                LessonId = "cache-ttl",
                LessonTitle = "انقضای کلید در Redis",
                Template = "predict",
                Preparation = "کلید با TTL ثانیه‌ای پس از پایان زمان حذف می‌شود.",
                Activity = new()
                {
                    Id = "ttl-predict",
                    Kind = "explain",
                    AnswerFormat = "text",
                    Title = "پیش‌بینی نتیجه GET پس از انقضا",
                    Prompt = "پس از پایان TTL کلید session چه پاسخی از Redis می‌آید؟",
                    Hint = "کلید منقضی خودکار پاک می‌شود.",
                    Solution = "پاسخ تهی (nil) برگردانده می‌شود.",
                    Explanation = "Redis پس از انقضا کلید را بازنمی‌گرداند."
                }
            },
            new()
            {
                Subject = Lesson.PostgreSqlSubject,
                Technology = "PostgreSQL",
                LessonId = "grouping",
                LessonTitle = "گروه‌بندی و فیلتر نتیجه",
                Template = "optimize",
                Preparation = "ابتدا سطرها را با WHERE کم کن، سپس GROUP BY اجرا کن.",
                Activity = new()
                {
                    Id = "group-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "شمارش سفارش‌های تاییدشده",
                    Prompt = "پرس‌وجویی برای شمارش سفارش‌های تاییدشده هر کاربر بنویس.",
                    Hint = "WHERE پیش از GROUP BY می‌نشیند.",
                    Solution = "استفاده از WHERE status = 'confirmed' قبل از GROUP BY user_id.",
                    SolutionCode = "SELECT user_id, COUNT(*) FROM orders WHERE status = 'confirmed' GROUP BY user_id;",
                    Explanation = "فیلتر زودهنگام سطرهای کمتری را گروه‌بندی می‌کند."
                }
            }
        ];

        InterviewSubject[] interviews =
        [
            BuildInterviewSubject(
                Lesson.CSharpSubject,
                "C#",
                "سؤال‌های گزینش تحریری مصاحبهٔ فنی C#.",
                "https://learn.microsoft.com/dotnet/csharp/",
                [
                    ("C001", "مبانی زبان", "مقدماتی", "تفاوت نوع مقداری و مرجعی چیست؟",
                        "نوع مقداری مقدار را نگه می‌دارد و هنگام انتساب کپی می‌شود؛ نوع مرجعی نشانهٔ شیء در heap است.",
                        new InterviewLesson("R001", 0)),
                    ("C002", "ساختار کد", "متوسط", "چرا منطق تجاری نباید داخل کنترلر یا رابط کاربری باشد؟",
                        "جداسازی لایه‌ها باعث آزمون‌پذیری مستقل و تغییر کم‌هزینهٔ سازوکار اجرا می‌شود.",
                        new InterviewLesson("R002", 1))
                ]),
            BuildInterviewSubject(
                Lesson.RestApiSubject,
                "REST API",
                "مفاهیم کلیدی طراحی قرارداد REST API.",
                "https://learn.microsoft.com/aspnet/core/web-api/",
                [
                    ("API-Q1", "قرارداد HTTP", "مقدماتی", "تفاوت کد وضعیت ۴۰۰ و ۴۱۵ در درخواست HTTP چیست؟",
                        "۴۰۰ نشانهٔ خطای ساختاری یا داده‌ای درخواست و ۴۱۵ نشانهٔ پشتیبانی‌نشدن Content-Type بدنه است.",
                        new InterviewLesson("API001", 0))
                ]),
            BuildInterviewSubject(
                Lesson.SqlSubject,
                "SQL",
                "پرس‌وجوی تحلیلی و قواعد اجرای SQL.",
                "https://learn.microsoft.com/sql/",
                [
                    ("SQL-Q1", "فیلتر و گروه‌بندی", "مقدماتی", "چرا تابع تجمعی را نمی‌توان مستقیم در WHERE نوشت؟",
                        "چون WHERE پیش از تشکیل گروه‌ها روی تک‌تک سطرها اجرا می‌شود؛ فیلتر گروه کار HAVING است.",
                        new InterviewLesson("SQL002", 0))
                ]),
            BuildInterviewSubject(
                Lesson.PostgreSqlSubject,
                "PostgreSQL",
                "معماری ایندکس و تراکنش در PostgreSQL.",
                "https://www.postgresql.org/docs/",
                [
                    ("PG-Q1", "ایندکس‌گذاری", "متوسط", "چه زمانی PostgreSQL با وجود ایندکس باز هم Seq Scan می‌زند؟",
                        "وقتی جدول بسیار کوچک است یا بخش بزرگی از سطرها با شرط تطبیق دارند و Cost خواندن ترتیبی کمتر است.",
                        new InterviewLesson("PG01", 0))
                ])
        ];

        var retired = new Dictionary<string, int>(StringComparer.Ordinal)
        {
            ["csharp/S08/assessment"] = 10,
            ["csharp/R001/legacy-quiz"] = 10
        };

        return new CurriculumSnapshot(courses, lessons, samples, interviews, assessments, retired)
        {
            CodeSubjects = codeSubjects,
            CodeTemplates = templates
        }.Validate().RequirePublishedEdition();
    }

    static StudyQuestion[][] BuildVariants(Lesson lesson)
    {
        return lesson.Id switch
        {
            "R001" =>
            [
                [
                    new("نوع متغیر", "پرسش تمرین ۱ R001: کدام تعریف درست است؟", "0", "int برای عدد صحیح است.", ["int x = 1;", "var x;"])
                    { Kind = "choice", OptionHints = ["", "var بدون مقدار اولیه خطاست."] },
                    new("تشخیص خط", "خط خطای R001 تمرینی را مشخص کن:", "2", "اندیس ۲ خارج از آرایه دوتایی است.", null)
                    { Kind = "bug-line", Code = "int[] a = { 1, 2 };\nint x = a[2];" }
                ],
                [
                    new("نوع متغیر", "پرسش جایگزین R001: چند گزاره درست‌اند؟", "0,2", "int و bool انواع پایه هستند.", ["int مجاز است", "string مقداری است", "bool مجاز است"])
                    { Kind = "multi-choice", OptionHints = ["", "string نوع مرجعی است.", ""] },
                    new("تشخیص خط", "خط خطای R001 بازیابی را بیاب:", "2", "تقسیم بر صفر در خط ۲ رخ می‌دهد.", null)
                    { Kind = "bug-line", Code = "int x = 5;\nint y = x / 0;" }
                ],
                [
                    new("نوع متغیر", "آزمون ۱ R001: کلیدواژهٔ خواندن عدد ثابت را بنویس.", "const", "const در زمان کامپایل ثابت است.", null)
                    { Kind = "code-blank", Placeholder = "کلیدواژه" },
                    new("تشخیص خط", "مقدار خروجی `int a = 4 + 2;` چیست؟", "6", "جمع عددها ۶ است.", null)
                    { Kind = "number" }
                ],
                [
                    new("نوع متغیر", "آزمون ۲ R001: کد مقایسه غلط را به تساوی اصلاح کن.", "a == b", "برای مقایسه == لازم است.", null)
                    { Kind = "code-fix", Code = "bool same = a = b;" },
                    new("تشخیص خط", "مقدار خروجی `int b = 9 - 2;` چند می‌شود؟", "7", "تفریق ۹ منهای ۲ برابر ۷ است.", null)
                    { Kind = "number" }
                ],
                [
                    new("نوع متغیر", "آزمون ۳ R001: مراحل ساخت را به ترتیب درست بگذار.", "0,1", "ابتدا کد بنویس سپس بساز.", ["بنویس", "بساز"])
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

    static InterviewSubject BuildInterviewSubject(
        string id,
        string title,
        string note,
        string docsUrl,
        (string Id, string Category, string Level, string Prompt, string Solution, InterviewLesson Prep)[] items)
    {
        return new InterviewSubject
        {
            Id = id,
            Title = title,
            SelectionNote = note,
            ReviewedOn = "2026-11-20",
            Sources =
            [
                new InterviewSource { Id = $"{id}-sel", Title = $"مبنای انتخاب {title}", Url = "https://www.linkedin.com/learning/", Role = "selection" },
                new InterviewSource { Id = $"{id}-ver", Title = $"مستندات رسمی {title}", Url = docsUrl, Role = "verification" }
            ],
            Questions = items.Select(q => new InterviewQuestion
            {
                Category = q.Category,
                Level = q.Level,
                SourceIds = [$"{id}-sel", $"{id}-ver"],
                Preparation = q.Prep,
                Activity = new Activity
                {
                    Id = q.Id,
                    Kind = "explain",
                    AnswerFormat = "text",
                    Title = $"سؤال {q.Id}",
                    Prompt = q.Prompt,
                    Hint = "کلیدواژه‌های اصلی را بیاور.",
                    Solution = q.Solution,
                    Explanation = q.Solution
                }
            }).ToList()
        };
    }
}
