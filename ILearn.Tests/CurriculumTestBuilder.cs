namespace ILearn.Tests;

static class CurriculumTestBuilder
{
    public static CurriculumSnapshot Build()
    {
        Course[] courses =
        [
            new(Lesson.CSharpCoreSubject, "C# Core مصاحبه‌محور", "C# Core (مسیر بازار کار)", "مسیر مصاحبه‌محور C# و مباحث کلیدی بک‌اند")
            {
                Track = Course.CoreTrack,
                PlacementQuestions =
                [
                    new("مدل حافظه", "یک struct داخل یک class کجا ذخیره می‌شود؟", "class A { Point p; }", ["روی Heap درون شیء کلاس", "روی Stack", "در فضای استاتیک"], ["", "درون کلاس عمر struct تابع شیء کلاس است.", "استاتیک نیست."], 0, "داخل کلاس روی Heap است.", "CSJ01"),
                    new("هم‌زمانی", "برای محافظت از await چه قفلی مناسب است؟", "", ["lock", "SemaphoreSlim(1,1)"], ["lock اجازه await نمی‌دهد.", ""], 1, "SemaphoreSlim از انتظار ناهمگام پشتیبانی می‌کند.", "CSJ01")
                ]
            },
            new(Lesson.CSharpSubject, "C#", "C# و معماری نرم‌افزار", "مبانی زبان C# و ساختار کدنویسی") { Track = Course.ReferenceTrack },
            new(Lesson.GitSubject, "Git و GitHub حرفه‌ای", "Git و GitHub حرفه‌ای (معماری DAG، Merge/Rebase، Reflog، Bisect و امنیت .NET)", "معماری اشیای DAG، Staging/diff --staged، شاخه‌سازی، Merge/zdiff3/rerere، Rebase، --force-with-lease، Reflog، Stash، Bisect و امنیت مخزن .NET") { Track = Course.ReferenceTrack },
            new(Lesson.SqlSubject, "SQL", "مبانی SQL", "پرس‌وجو، فیلتر و گروه‌بندی در SQL") { Track = Course.ReferenceTrack },
            new(Lesson.RestApiSubject, "REST API", "طراحی REST API", "قراردادهای HTTP و APIهای پایدار") { Track = Course.ReferenceTrack },
            new(Lesson.PostgreSqlSubject, "PostgreSQL", "PostgreSQL عملی", "ایندکس، قفل و بهینه‌سازی در PostgreSQL") { Track = Course.ReferenceTrack },
            new(Lesson.SqlServerSubject, "SQL Server و T-SQL", "SQL Server و T-SQL", "T-SQL، ایندکس و قفل‌گذاری در SQL Server") { Track = Course.ReferenceTrack },
            new(Lesson.EfCoreSubject, "Entity Framework Core", "Entity Framework Core (EF Core 10)", "مدل‌سازی، کوئری، Change Tracker، هم‌زمانی و کارایی با EF Core") { Track = Course.ReferenceTrack },
            new(Lesson.DapperSubject, "Dapper و انتخاب ابزار داده", "Dapper 2.1، AOT و انتخاب ابزار داده", "Micro-ORM، مدیریت اتصال، DbString، QueryMultiple، تراکنش مشترک و انتخاب ابزار داده") { Track = Course.ReferenceTrack },
            new(Lesson.DockerSubject, "Docker و Docker Compose", "Docker، Docker Compose و کانتینرسازی .NET 10", "معماری کانتینر، کش لایه‌ها، Multi-Stage، اجرای غیرریشه، Volumes، سخت‌سازی، Compose مدرن، Proxy و تست کانتینری") { Track = Course.ReferenceTrack },
            new(Lesson.AuthSecuritySubject, "احراز هویت و مجوز", "احراز هویت و مجوز (Identity، JWT و OAuth2)", "Identity، Cookie/BFF، JWT RS256، چرخش کلید، Refresh Rotation، Policy پویا، ضد-BOLA و آزمون امنیتی") { Track = Course.ReferenceTrack },
            new(Lesson.DiTestingTddSubject, "DI پیشرفته، تست‌نویسی و TDD", "DI پیشرفته، تست‌نویسی جامع (xUnit، Moq، Testcontainers) و TDD", "ServiceDescriptor، Captive Dependency، Keyed Services، Options ValidateOnStart، xUnit، TimeProvider، Fake/Moq، WebApplicationFactory، Testcontainers، هم‌زمانی، TDD و Mutation Testing") { Track = Course.ReferenceTrack },
            new(Lesson.ArchitecturePatternsSubject, "الگوهای طراحی و معماری .NET", "الگوهای طراحی کاربردی و معماری .NET (Clean، Onion، Vertical Slice، Modular Monolith)", "Coupling/Cohesion/Connascence، internal/sealed/*.Contracts، Clean/Onion/Hexagonal، Strategy+Keyed، ACL، Decorator+Scrutor، Result<T>/ProblemDetails، Repository/UoW، برش عمودی (VSA)، Modular Monolith، اسکیمای Postgres، Channel، Architecture Fitness Tests، AHA/Rule of Three، Strangler Fig و ADR/C4") { Track = Course.ReferenceTrack }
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
            new(Lesson.GitSubject, "Git و GitHub حرفه‌ای", Lesson.GitSubject),
            new(Lesson.SqlSubject, "SQL", Lesson.SqlSubject),
            new(Lesson.RestApiSubject, "REST API", Lesson.RestApiSubject),
            new(Lesson.PostgreSqlSubject, "PostgreSQL", Lesson.PostgreSqlSubject),
            new(Lesson.SqlServerSubject, "SQL Server و T-SQL", Lesson.SqlServerSubject),
            new(Lesson.EfCoreSubject, "Entity Framework Core", Lesson.EfCoreSubject),
            new(Lesson.DapperSubject, "Dapper و انتخاب ابزار داده", Lesson.DapperSubject),
            new(Lesson.DockerSubject, "Docker و Docker Compose", Lesson.DockerSubject),
            new(Lesson.AuthSecuritySubject, "احراز هویت و مجوز", Lesson.AuthSecuritySubject),
            new(Lesson.DiTestingTddSubject, "DI پیشرفته، تست‌نویسی و TDD", Lesson.DiTestingTddSubject),
            new(Lesson.ArchitecturePatternsSubject, "الگوهای طراحی و معماری .NET", Lesson.ArchitecturePatternsSubject),
            new("redis", "Redis", null)
        ];

        Lesson[] lessons =
        [
            new()
            {
                Id = "CSJ01",
                CourseId = Lesson.CSharpCoreSubject,
                Phase = 1,
                PhaseTitle = "مدل حافظه و نوع‌ها",
                Title = "حافظه و باکسینگ در C#",
                Objective = "تشخیص محل واقعی ذخیرهٔ struct و جلوگیری از باکسینگ پنهان",
                Summary = "بررسی تفاوت انتقال مقداری و ارجاعی و آثار باکسینگ روی Heap.",
                Example = "int x = 5;",
                ExampleOutput = "5",
                Prerequisites = [],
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
                        ActivityIds = ["constraints"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "constraints",
                        Kind = "choice",
                        Title = "انتخاب محل ذخیره",
                        Prompt = "فیلد struct داخل class کجا می‌نشیند؟",
                        Options = ["روی Heap", "روی Stack"],
                        Answers = ["0"],
                        OptionHints = ["", "فقط متغیرهای محلی مستقل ممکن است روی Stack بمانند."],
                        Hint = "به عمر شیء پدر فکر کن.",
                        Solution = "روی Heap",
                        Explanation = "فیلد جزئی از بدنهٔ شیء کلاس روی Heap است."
                    }
                ],
                JobReady = new(
                    IsFoundationPrimer: false,
                    ProblemSolved: "درک مدل واقعی حافظه برای پرهیز از تخصیص اضافه.",
                    WhenNotToUse: "در DTOهای معمولی نیازی به struct بزرگ نیست.",
                    EssentialPrerequisitesNote: "آشنایی پایه با نوع‌های C#.",
                    ReviewDeepSummary: "محل ذخیره تابع عمر ظرف نگهدارنده است؛ تبدیل struct به interface باعث Boxing می‌شود.",
                    RedFlags: ["ادعای همیشگی Stack بودن struct", "نداشتن اطلاع از هزینهٔ Boxing"],
                    ProjectChecklist: ["بررسی مدل‌های تیکتینگ از نظر پرهیز از struct بزرگ", "بررسی متدهای لاگ جهت نبود باکسینگ"],
                    Interview: new(
                        ScenarioTitle: "باکسینگ پنهان در سرویس تیکت",
                        MainQuestion: "چرا پاس‌دادن struct به متد object هزینه دارد؟",
                        Code: "object b = new Point();",
                        FollowUps: ["تفاوتش با ژنریک چیست؟"],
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
                            Code: "void Handle(in TicketMeta meta) { }",
                            FollowUps: ["چرا در متد غیر-readonly کپی مخفی رخ می‌دهد؟"],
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
                Id = "GIT01",
                CourseId = Lesson.GitSubject,
                Phase = 1,
                PhaseTitle = "معماری درونی Git، ناحیهٔ Staging و تاریخچهٔ اتمیک",
                Title = "گراف DAG، چهار شیء هسته‌ای Git (blob، tree، commit، tag) و اشاره‌گر HEAD",
                Objective = "درک مدل محتوامحور اشیای .git/objects و پیمایش ایمن شاخه و Detached HEAD",
                Summary = "خلاصهٔ فصل اول Git و GitHub حرفه‌ای.",
                Example = "git init -b main && git cat-file -t HEAD",
                ExampleOutput = "commit",
                Prerequisites = [],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "چهار شیء هسته‌ای Git و گراف DAG",
                        Goal = "تشخیص تفاوت blob، tree، commit و tag",
                        Text = "شیء blob محتوای خام فایل و شیء tree نام فایل‌ها را نگه می‌دارد.\n```bash\ngit cat-file -t HEAD\n```",
                        CommonMistake = "یکسان پنداشتن delta list با snapshot درختی",
                        Practice = new("تفاوت blob و tree در Git چیست؟", "blob محتوای خام فایل و tree ساختار پوشه و نام فایل‌ها را نگه می‌دارد."),
                        ActivityIds = ["git-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "اشاره‌گر HEAD و Detached HEAD",
                        Goal = "نجات کامیت در وضعیت Detached HEAD",
                        Text = "با git switch -c یک شاخه روی کامیت یتیم ساخته می‌شود.",
                        CommonMistake = "رها کردن کامیت در Detached HEAD و پرش به main",
                        Practice = new("چطور کامیت Detached HEAD را حفظ کنیم؟", "با اجرای git switch -c <branch> پیش از بازگشت به main."),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "git-choice",
                        Kind = "choice",
                        Title = "تشخیص شیء نام‌نگهدار",
                        Prompt = "در مخزن Git کدام شیء نام فایل‌ها را ذخیره می‌کند؟",
                        Options = ["tree", "blob"],
                        Answers = ["0"],
                        OptionHints = ["", "blob تنها بایت‌های خام محتوای فایل را نگه می‌دارد."],
                        Hint = "نمایندهٔ ساختار پوشه‌هاست.",
                        Solution = "tree",
                        Explanation = "نام فایل و مجوزها درون شیء tree ثبت می‌شوند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "راه‌اندازی مخزن با شاخهٔ main",
                        Prompt = "دستور ساخت مخزن جدید با نام شاخهٔ پیش‌فرض main را بنویس.",
                        Code = "git init",
                        Hint = "از پرچم -b استفاده کن.",
                        Solution = "git init -b main",
                        SolutionCode = "git init -b main",
                        Explanation = "پرچم -b شاخهٔ آغازین را صراحتاً main می‌گذارد."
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
            },
            new()
            {
                Id = "TSQL01",
                CourseId = Lesson.SqlServerSubject,
                Phase = 1,
                PhaseTitle = "محیط و مدل داده",
                Title = "اتصال و بررسی نسخه در SQL Server",
                Objective = "بررسی نام دیتابیس و کوئری پایه در T-SQL",
                Summary = "خلاصهٔ فصل اول SQL Server.",
                Example = "SELECT DB_NAME();",
                ExampleOutput = "ilearn_tsql",
                Prerequisites = ["SQL002"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "تشخیص دیتابیس جاری",
                        Goal = "خواندن نام دیتابیس با DB_NAME()",
                        Text = "تابع `DB_NAME()` نام دیتابیس همین اتصال را برمی‌گرداند.\n```sql\nSELECT DB_NAME();\n```",
                        CommonMistake = "فراموش کردن پیشوند اسکیما در جدول",
                        Practice = new("کدام تابع نام دیتابیس جاری را می‌دهد؟", "DB_NAME()"),
                        ActivityIds = ["tsql-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه اتصال",
                        Goal = "گزارش دیتابیس جاری",
                        Text = "در یک پرس‌وجو نام دیتابیس جاری را بگیر.",
                        CommonMistake = "استفاده از تابع PostgreSQL به‌جای DB_NAME()",
                        Practice = new("تفاوت dbo و library چیست؟", "دو اسکیمای متفاوت"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "tsql-choice",
                        Kind = "choice",
                        Title = "تابع نام دیتابیس",
                        Prompt = "در T-SQL کدام تابع نام دیتابیس جاری را برمی‌گرداند؟",
                        Options = ["DB_NAME()", "current_database()"],
                        Answers = ["0"],
                        OptionHints = ["", "این تابع متعلق به PostgreSQL است."],
                        Hint = "مخفف Database Name در T-SQL را انتخاب کن.",
                        Solution = "DB_NAME()",
                        Explanation = "تابع DB_NAME() نام پایگاه دادهٔ جاری را می‌دهد."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "بررسی دیتابیس جاری",
                        Prompt = "نام دیتابیس جاری را با T-SQL برگردان.",
                        Code = "-- SELECT",
                        Hint = "از DB_NAME() استفاده کن.",
                        Solution = "فراخوانی DB_NAME().",
                        SolutionCode = "SELECT DB_NAME();",
                        Explanation = "نام دیتابیس جاری را برمی‌گرداند."
                    }
                ]
            },
            new()
            {
                Id = "EF01",
                CourseId = Lesson.EfCoreSubject,
                Phase = 1,
                PhaseTitle = "معماری DbContext، مدل‌سازی و نگاشت پیشرفته",
                Title = "معماری EF Core و چرخهٔ عمر DbContext",
                Objective = "ثبت درست DbContext با طول عمر Scoped در DI",
                Summary = "خلاصهٔ فصل اول Entity Framework Core.",
                Example = "builder.Services.AddDbContext<LibraryDbContext>(opt => opt.UseSqlServer(cs));",
                ExampleOutput = "Scoped DbContext registered",
                Prerequisites = ["API001", "SQL002"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "طول عمر Scoped در DbContext",
                        Goal = "تشخیص چرخهٔ عمر درست DbContext",
                        Text = "متد `AddDbContext` به‌طور پیش‌فرض `DbContext` را با طول عمر `Scoped` ثبت می‌کند.\n```csharp\nbuilder.Services.AddDbContext<LibraryDbContext>(o => o.UseNpgsql(cs));\n```",
                        CommonMistake = "تزریق DbContext به سرویس Singleton",
                        Practice = new("چرا DbContext نباید Singleton باشد؟", "Thread-safe نیست و Change Tracker آن انباشته می‌شود."),
                        ActivityIds = ["ef-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه ثبت DbContext",
                        Goal = "ثبت صحیح DbContext در Program.cs",
                        Text = "ثبت DbContext با Provider مناسب.",
                        CommonMistake = "ساختن نمونهٔ مشترک بین چند Task هم‌زمان",
                        Practice = new("در سرویس پس‌زمینه چه رابطی برای ساخت DbContext استفاده می‌شود؟", "IDbContextFactory<TContext>"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "ef-choice",
                        Kind = "choice",
                        Title = "طول عمر پیش‌فرض ثبت کانتکست",
                        Prompt = "متد `AddDbContext<LibraryDbContext>` به‌طور پیش‌فرض چه طول عمری ثبت می‌کند؟",
                        Options = ["Scoped", "Singleton"],
                        Answers = ["0"],
                        OptionHints = ["", "DbContext امن برای تردهای هم‌زمان نیست و نباید Singleton باشد."],
                        Hint = "یک نمونه به ازای هر درخواست HTTP.",
                        Solution = "Scoped",
                        Explanation = "هر درخواست HTTP یک نمونهٔ جداگانه از DbContext و ChangeTracker دارد."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "ثبت کانتکست کتابخانه",
                        Prompt = "ثبت LibraryDbContext را در کانتینر DI بنویس.",
                        Code = "// AddDbContext",
                        Hint = "از متد توسعه‌ای AddDbContext استفاده کن.",
                        Solution = "فراخوانی builder.Services.AddDbContext<LibraryDbContext>(...).",
                        SolutionCode = "builder.Services.AddDbContext<LibraryDbContext>(o => o.UseSqlServer(cs));",
                        Explanation = "ثبت Scoped برای هر درخواست."
                    }
                ]
            },
            new()
            {
                Id = "DAP01",
                CourseId = Lesson.DapperSubject,
                Phase = 1,
                PhaseTitle = "معماری Dapper، ADO.NET زیربنایی و مدیریت اتصال",
                Title = "معماری Dapper، رابطه با ADO.NET و مدل IDbConnection",
                Objective = "اجرای کوئری پارامتری روی IDbConnection و نگاشت به DTO",
                Summary = "خلاصهٔ فصل اول Dapper و انتخاب ابزار داده.",
                Example = "var rows = await conn.QueryAsync<TitleRow>(\"SELECT id, name FROM library.titles\");",
                ExampleOutput = "Count=3",
                Prerequisites = ["EF01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "معماری Micro-ORM در Dapper",
                        Goal = "شناخت نقش SqlMapper روی IDbConnection",
                        Text = "Dapper مجموعه‌ای سبک از متدهای گسترشی روی `IDbConnection` است.\n```csharp\nvar list = (await conn.QueryAsync<TitleRow>(sql)).AsList();\n```",
                        CommonMistake = "ثبت IDbConnection به‌صورت Singleton",
                        Practice = new("چرا Dapper سرعت نزدیکی به ADO.NET خام دارد؟", "Deserializer تولیدشده با IL را در SqlMapper کش می‌کند."),
                        ActivityIds = ["dap-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه خواندن کاتالوگ با Dapper",
                        Goal = "نوشتن کوئری پارامتری بدون SELECT *",
                        Text = "فهرست‌کردن صریح ستون‌ها و عبور CancellationToken با CommandDefinition.",
                        CommonMistake = "استفاده از SELECT * بدون نام مستعار",
                        Practice = new("کدام ساختار در Dapper برای عبور CancellationToken استفاده می‌شود؟", "CommandDefinition"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "dap-choice",
                        Kind = "choice",
                        Title = "لایهٔ کاری Dapper",
                        Prompt = "Dapper به‌طور مستقیم روی کدام رابط ADO.NET پیاده‌سازی شده است؟",
                        Options = ["IDbConnection", "DbContext"],
                        Answers = ["0"],
                        OptionHints = ["", "DbContext متعلق به EF Core است نه Dapper."],
                        Hint = "رابط اتصال پایه در System.Data.",
                        Solution = "IDbConnection",
                        Explanation = "Dapper به‌صورت متدهای گسترشی روی IDbConnection کار می‌کند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "خواندن کاتالوگ با Dapper",
                        Prompt = "کوئری پارامتری خواندن عنوان‌ها را با CommandDefinition بنویس.",
                        Code = "// QueryAsync",
                        Hint = "از CommandDefinition و پارامتر @Category استفاده کن.",
                        Solution = "اجرای QueryAsync<TitleRow> روی اتصال کوتاه‌عمر.",
                        SolutionCode = "await conn.QueryAsync<TitleRow>(new CommandDefinition(sql, new { Category = cat }, cancellationToken: ct));",
                        Explanation = "عبور CancellationToken و فهرست صریح ستون‌ها."
                    }
                ]
            },
            new()
            {
                Id = "DOC01",
                CourseId = Lesson.DockerSubject,
                Phase = 1,
                PhaseTitle = "مبانی کانتینر، لایه‌های Image و Multi-Stage برای .NET 10",
                Title = "کانتینر در برابر ماشین مجازی: Namespaces، cgroups v2 و لایه‌های OverlayFS",
                Objective = "تمایز کانتینر از ماشین مجازی و نگهداری داده بیرون از لایهٔ فانی",
                Summary = "خلاصهٔ فصل اول Docker و Docker Compose.",
                Example = "ENTRYPOINT [\"dotnet\", \"Library.Api.dll\"]",
                ExampleOutput = "PID 1 = dotnet; ExitCode = 0",
                Prerequisites = ["API001", "EF01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مرز معماری کانتینر",
                        Goal = "شناخت Namespaces، cgroups v2 و اشتراک کرنل",
                        Text = "کانتینرها از کرنل مشترک میزبان با Namespaces و cgroups v2 استفاده می‌کنند.\n```dockerfile\nUSER $APP_UID\n```",
                        CommonMistake = "تصور اجرای کرنل مستقل در کانتینر",
                        Practice = new("تفاوت کانتینر و VM چیست؟", "کانتینر کرنل میزبان را با Namespaces/cgroups به اشتراک می‌گذارد."),
                        ActivityIds = ["doc-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه تصویر پایهٔ غیرریشه",
                        Goal = "اجرای غیرریشه و تحویل SIGTERM",
                        Text = "شکل آرایه‌ای ENTRYPOINT فرایند dotnet را در PID 1 می‌نشاند.",
                        CommonMistake = "استفاده از شکل Shell در ENTRYPOINT",
                        Practice = new("چرا شکل Exec برای ENTRYPOINT ضروری است؟", "تحویل مستقیم SIGTERM به dotnet"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "doc-choice",
                        Kind = "choice",
                        Title = "پایداری داده در کانتینر",
                        Prompt = "اگر فایلی بدون Named Volume درون لایهٔ نوشتنی کانتینر ذخیره شود با حذف کانتینر چه می‌شود؟",
                        Options = ["برای همیشه حذف می‌شود", "به‌طور خودکار داخل Image ذخیره می‌شود"],
                        Answers = ["0"],
                        OptionHints = ["", "لایه‌های Image فقط‌خواندنی هستند."],
                        Hint = "عمر لایهٔ نوشتنی به کانتینر وابسته است.",
                        Solution = "برای همیشه حذف می‌شود",
                        Explanation = "داده‌های پایدار باید بیرون از لایهٔ کانتینر در Named Volume بمانند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "تنظیم نقطهٔ ورود Exec",
                        Prompt = "نقطهٔ ورود ایمن برای تحویل SIGTERM به Library.Api.dll را بنویس.",
                        Code = "// Dockerfile",
                        Hint = "از آرایهٔ Exec استفاده کن.",
                        Solution = "شکل آرایه‌ای ENTRYPOINT برای تحویل مستقیم SIGTERM.",
                        SolutionCode = "ENTRYPOINT [\"dotnet\", \"Library.Api.dll\"]",
                        Explanation = "شکل Exec پردازش dotnet را در PID 1 می‌گذارد."
                    }
                ]
            },
            new()
            {
                Id = "AUTH01",
                CourseId = Lesson.AuthSecuritySubject,
                Phase = 1,
                PhaseTitle = "مبانی هویت، ASP.NET Core Identity و نشست Cookie",
                Title = "تفکیک Authentication و Authorization، خط لولهٔ Middleware و ClaimsPrincipal",
                Objective = "ثبت ترتیب درست Middlewareها و تفکیک کد ۴۰۱ و ۴۰۳",
                Summary = "خلاصهٔ فصل اول احراز هویت و مجوز.",
                Example = "app.UseAuthentication();\napp.UseAuthorization();",
                ExampleOutput = "401 for anonymous, 403 for forbidden",
                Prerequisites = ["API001", "EF01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مرز احراز هویت و مجوزدهی",
                        Goal = "تشخیص ۴۰۱ در برابر ۴۰۳ و ترتیب Middlewareها",
                        Text = "میان‌افزار `UseAuthentication` باید پیش از `UseAuthorization` قرار گیرد.\n```csharp\napp.UseAuthentication();\napp.UseAuthorization();\n```",
                        CommonMistake = "قراردادن UseAuthorization پیش از UseAuthentication",
                        Practice = new("تفاوت ۴۰۱ و ۴۰۳ چیست؟", "۴۰۱ شکست احراز هویت و ۴۰۳ کمبود مجوز کاربرِ شناسایی‌شده است."),
                        ActivityIds = ["auth-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه خط لولهٔ امنیت",
                        Goal = "ساخت ClaimsPrincipal احراز هویت‌شده",
                        Text = "تعیین AuthenticationType روی ClaimsIdentity برای IsAuthenticated.",
                        CommonMistake = "ساخت ClaimsIdentity بدون AuthenticationType",
                        Practice = new("کدام شیء هویت کاربر را در HttpContext نگه می‌دارد؟", "ClaimsPrincipal"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "auth-choice",
                        Kind = "choice",
                        Title = "مرز خطای مجوز",
                        Prompt = "وقتی کاربر احراز هویت شده اما مجوز حذف کتاب را ندارد چه کد وضعیتی باید برگردد؟",
                        Options = ["403 Forbidden", "401 Unauthorized"],
                        Answers = ["0"],
                        OptionHints = ["", "۴۰۱ برای شکست احراز هویت (ناشناس یا توکن نامعتبر) است."],
                        Hint = "هویت کاربر مشخص است اما سطح دسترسی کافی ندارد.",
                        Solution = "403 Forbidden",
                        Explanation = "نبود مجوز برای کاربرِ واردشده کد ۴۰۳ برمی‌گرداند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "ثبت خط لولهٔ امنیت",
                        Prompt = "ترتیب درست فراخوانی میان‌افزارهای احراز هویت و مجوزدهی را بنویس.",
                        Code = "// Middleware",
                        Hint = "ابتدا Authentication و سپس Authorization.",
                        Solution = "ثبت UseAuthentication پیش از UseAuthorization.",
                        SolutionCode = "app.UseAuthentication();\napp.UseAuthorization();",
                        Explanation = "هویت باید پیش از بررسی مجوز ساخته شود."
                    }
                ]
            },
            new()
            {
                Id = "TST01",
                CourseId = Lesson.DiTestingTddSubject,
                Phase = 1,
                PhaseTitle = "عمق DI در .NET 10، مالکیت Dispose و گراف‌های پیشرفته",
                Title = "تزریق وابستگی عمیق: ServiceDescriptor، مالکیت Dispose و ضدالگوی Service Locator",
                Objective = "درک ردیابی Dispose، جلوگیری از نشت Root و جایگزینی Service Locator",
                Summary = "خلاصهٔ فصل اول DI پیشرفته، تست‌نویسی و TDD.",
                Example = "await using var scope = rootProvider.CreateAsyncScope();",
                ExampleOutput = "Scoped & Transient IAsyncDisposable instances disposed deterministically.",
                Prerequisites = ["EF01", "DOC01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مالکیت Dispose در کانتینر DI",
                        Goal = "شناخت ServiceDescriptor و پرهیز از نشت Transient Disposable",
                        Text = "کانتینر نمونه‌های IDisposable ساخته‌شده توسط خودش را تا Dispose محدوده نگه می‌دارد.\n```csharp\nawait using var scope = provider.CreateAsyncScope();\n```",
                        CommonMistake = "حل سرویس Transient دارای Dispose از Root Provider",
                        Practice = new("چرا حل Transient Disposable از Root نشت حافظه می‌سازد؟", "زیرا تا خاموشی برنامه در Root می‌ماند."),
                        ActivityIds = ["tst-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه حذف Service Locator",
                        Goal = "جایگزینی IServiceProvider با تزریق صریح سازنده",
                        Text = "وابستگی‌ها باید به‌صورت صریح در سازنده اعلام شوند نه پنهان در بدنهٔ متد.",
                        CommonMistake = "تزریق IServiceProvider به کلاس‌های دامنه",
                        Practice = new("خطر تزریق IServiceProvider در دامنه چیست؟", "پنهان‌کردن وابستگی و تاخیر خطای DI"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "tst-choice",
                        Kind = "choice",
                        Title = "اعتبارسنجی گراف در Build",
                        Prompt = "کدام گزینه تمام گراف سرویس‌ها را پیش از رسیدن درخواست اول بررسی می‌کند؟",
                        Options = ["ValidateOnBuild = true", "GC.Collect()"],
                        Answers = ["0"],
                        OptionHints = ["", "ربطی به گراف DI ندارد."],
                        Hint = "در BuildServiceProvider اجرا می‌شود.",
                        Solution = "ValidateOnBuild = true",
                        Explanation = "تمام سرویس‌های ثبت‌شده را در لحظهٔ Build بررسی می‌کند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "repair",
                        Title = "ساخت Scope ناهمگام در Worker",
                        Prompt = "محدودهٔ ناهمگام روی IServiceScopeFactory بساز.",
                        Code = "using var scope = scopeFactory.CreateScope();",
                        Hint = "از CreateAsyncScope استفاده کن.",
                        Solution = "ساخت AsyncServiceScope با await using.",
                        SolutionCode = "await using var scope = scopeFactory.CreateAsyncScope();",
                        Explanation = "پشتیبانی ایمن از IAsyncDisposable در سرویس‌های Scoped."
                    }
                ]
            },
            new()
            {
                Id = "ARC01",
                CourseId = Lesson.ArchitecturePatternsSubject,
                Phase = 1,
                PhaseTitle = "مبانی معماری، کپسوله‌سازی و جهت وابستگی",
                Title = "چسبندگی، همبستگی، Connascence و هزینهٔ تغییر پراکنده",
                Objective = "تشخیص Shotgun Surgery و کاهش Coupling میان بخش‌ها",
                Summary = "خلاصهٔ فصل اول الگوهای طراحی و معماری .NET.",
                Example = "public sealed record ReservationDto(Guid Id, string Status);",
                ExampleOutput = "Domain zero external dependency verified via Reflection.",
                Prerequisites = ["TST01"],
                Sessions =
                [
                    new()
                    {
                        ResumeIndex = 0,
                        Title = "مرز Coupling و Cohesion در .NET",
                        Goal = "تشخیص Connascence پرخطر و کاهش تغییر پراکنده",
                        Text = "وابستگی باید به‌سوی قراردادهای پایدار برود تا تغییر داخلی ماژول پخش نشود.\n```csharp\npublic sealed record ReservationDto(Guid Id, string Status);\n```",
                        CommonMistake = "پخش کردن جزئیات داخلی جدول و درایور در کل پروژه",
                        Practice = new("تفاوت Coupling و Cohesion چیست؟", "کاهش وابستگی بیرونی و بالا بردن تمرکز داخلی هر ماژول"),
                        ActivityIds = ["arc-choice"]
                    },
                    new()
                    {
                        ResumeIndex = 1,
                        Title = "کارگاه قفل مرز ماژول",
                        Goal = "تست ارجاعات Domain با GetReferencedAssemblies",
                        Text = "اسمبلی دامنه تنها به System.* ارجاع دارد.",
                        CommonMistake = "افزودن پکیج EF Core یا AspNetCore به Domain",
                        Practice = new("چرا Domain نباید به EF Core ارجاع دهد؟", "حفظ استقلال منطق دامنه از زیرساخت"),
                        ActivityIds = ["workshop"]
                    }
                ],
                Activities =
                [
                    new()
                    {
                        Id = "arc-choice",
                        Kind = "choice",
                        Title = "حفاظت از قرارداد بیرونی",
                        Prompt = "کدام مورد از نشت جزئیات داخلی زیرساخت به مصرف‌کنندگان ماژول جلوگیری می‌کند؟",
                        Options = ["انتشار *.Contracts سبک و internal sealed نگه‌داشتن آداپتورها", "public کردن DbContext و مدل‌های داخلی در کل سولوشن"],
                        Answers = ["0"],
                        OptionHints = ["", "public کردن آداپتور مرز ماژول را از بین می‌برد."],
                        Hint = "آداپتورها را پنهان و قرارداد را تغییرناپذیر نگه دار.",
                        Solution = "انتشار *.Contracts سبک و internal sealed نگه‌داشتن آداپتورها",
                        Explanation = "تنها متد ثبت ماژول و قراردادهای Contracts باید عمومی بمانند."
                    },
                    new()
                    {
                        Id = "workshop",
                        Kind = "workshop",
                        AnswerFormat = "code",
                        CodeRoomTemplate = "implement",
                        Title = "بررسی ارجاعات اسمبلی Domain",
                        Prompt = "نام متد Reflection برای گرفتن اسمبلی‌های ارجاع‌داده‌شده را بنویس.",
                        Code = "var refs = typeof(Reservation).Assembly.____();",
                        Hint = "آرایه‌ای از AssemblyName برمی‌گرداند.",
                        Solution = "فراخوانی GetReferencedAssemblies().",
                        SolutionCode = "var refs = typeof(Reservation).Assembly.GetReferencedAssemblies();",
                        Explanation = "GetReferencedAssemblies ارجاعات کامپایل‌شدهٔ اسمبلی را بررسی می‌کند."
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
                Subject = Lesson.GitSubject,
                Technology = "Git و GitHub حرفه‌ای",
                LessonId = "GIT01",
                LessonTitle = "گراف DAG، چهار شیء هسته‌ای Git (blob، tree، commit، tag) و اشاره‌گر HEAD",
                Template = "repair",
                Preparation = "برای ساخت مخزن با شاخهٔ آغازین main از پرچم -b استفاده کن.",
                Activity = new()
                {
                    Id = "git-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "تعیین نام شاخهٔ نخست مخزن",
                    Prompt = "دستور راه‌اندازی مخزن Git با شاخهٔ main را بنویس.",
                    Hint = "از -b main در کنار git init استفاده کن.",
                    Solution = "git init -b main",
                    SolutionCode = "git init -b main",
                    Explanation = "پرچم -b شاخهٔ اولیه را مستقیماً main می‌سازد."
                }
            },
            new()
            {
                Subject = Lesson.PostgreSqlSubject,
                Technology = "PostgreSQL",
                LessonId = "PG01",
                LessonTitle = "ساخت ایندکس B-Tree در PostgreSQL",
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
            },
            new()
            {
                Subject = Lesson.SqlServerSubject,
                Technology = "SQL Server و T-SQL",
                LessonId = "TSQL01",
                LessonTitle = "اتصال و بررسی نسخه در SQL Server",
                Template = "repair",
                Preparation = "از DB_NAME() به جای تابع PostgreSQL استفاده کن.",
                Activity = new()
                {
                    Id = "tsql-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "تبدیل بررسی دیتابیس به T-SQL",
                    Prompt = "کوئری گرفتن نام دیتابیس را برای SQL Server اصلاح کن.",
                    Hint = "تابع استاندارد T-SQL بدون آرگومان.",
                    Solution = "استفاده از DB_NAME().",
                    SolutionCode = "SELECT DB_NAME();",
                    Explanation = "در SQL Server از DB_NAME() استفاده می‌شود."
                }
            },
            new()
            {
                Subject = Lesson.EfCoreSubject,
                Technology = "Entity Framework Core",
                LessonId = "EF01",
                LessonTitle = "معماری EF Core و چرخهٔ عمر DbContext",
                Template = "optimize",
                Preparation = "در خواندن فقط‌خواندنی از AsNoTracking استفاده کن.",
                Activity = new()
                {
                    Id = "ef-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "خواندن فقط‌خواندنی بدون رهگیری",
                    Prompt = "کوئری فهرست کتاب‌ها را بدون سربار ChangeTracker بازنویسی کن.",
                    Hint = "متد حذف رهگیری را پیش از ToListAsync اضافه کن.",
                    Solution = "افزودن AsNoTracking().",
                    SolutionCode = "await db.Titles.AsNoTracking().ToListAsync();",
                    Explanation = "AsNoTracking از ذخیرهٔ اسنپ‌شات در ChangeTracker جلوگیری می‌کند."
                }
            },
            new()
            {
                Subject = Lesson.DapperSubject,
                Technology = "Dapper و انتخاب ابزار داده",
                LessonId = "DAP01",
                LessonTitle = "معماری Dapper، رابطه با ADO.NET و مدل IDbConnection",
                Template = "repair",
                Preparation = "در Dapper برای عبور CancellationToken از CommandDefinition استفاده کن.",
                Activity = new()
                {
                    Id = "dapper-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "ارسال CancellationToken در کوئری Dapper",
                    Prompt = "کوئری Dapper را با CommandDefinition دارای cancellationToken بازنویسی کن.",
                    Hint = "ساختار CommandDefinition را به QueryAsync بده.",
                    Solution = "استفاده از new CommandDefinition(sql, param, cancellationToken: ct).",
                    SolutionCode = "await conn.QueryAsync<TitleRow>(new CommandDefinition(sql, new { Category = cat }, cancellationToken: ct));",
                    Explanation = "CommandDefinition لغو درخواست را به ADO.NET منتقل می‌کند."
                }
            },
            new()
            {
                Subject = Lesson.DockerSubject,
                Technology = "Docker و Docker Compose",
                LessonId = "DOC01",
                LessonTitle = "کانتینر در برابر ماشین مجازی: Namespaces، cgroups v2 و لایه‌های OverlayFS",
                Template = "repair",
                Preparation = "در Dockerfile حرفه‌ای باید از کاربر غیرریشه $APP_UID و ENTRYPOINT آرایه‌ای استفاده کرد.",
                Activity = new()
                {
                    Id = "docker-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "اصلاح نقطهٔ ورود و کاربر غیرریشه",
                    Prompt = "فایل نمونه را با USER $APP_UID و ENTRYPOINT آرایه‌ای اصلاح کن.",
                    Hint = "پیش از اجرای برنامه کاربر غیرریشه و شکل Exec را قرار بده.",
                    Solution = "قراردادن USER $APP_UID و شکل آرایه‌ای ENTRYPOINT.",
                    SolutionCode = "USER $APP_UID\nENTRYPOINT [\"dotnet\", \"Library.Api.dll\"]",
                    Explanation = "کاربر غیرریشه امنیت را بالا می‌برد و شکل آرایه‌ای SIGTERM را تحویل می‌دهد."
                }
            },
            new()
            {
                Subject = Lesson.AuthSecuritySubject,
                Technology = "احراز هویت و مجوز",
                LessonId = "AUTH01",
                LessonTitle = "تفکیک Authentication و Authorization، خط لولهٔ Middleware و ClaimsPrincipal",
                Template = "repair",
                Preparation = "در ASP.NET Core همیشه UseAuthentication پیش از UseAuthorization ثبت می‌شود.",
                Activity = new()
                {
                    Id = "auth-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "اصلاح ترتیب خط لولهٔ امنیت",
                    Prompt = "ترتیب اشتباه میان‌افزارهای امنیت را اصلاح کن.",
                    Hint = "ابتدا احراز هویت و بعد مجوزدهی.",
                    Solution = "قراردادن app.UseAuthentication() پیش از app.UseAuthorization().",
                    SolutionCode = "app.UseAuthentication();\napp.UseAuthorization();",
                    Explanation = "بدون UseAuthentication پیش از UseAuthorization شیء HttpContext.User ناشناس می‌ماند."
                }
            },
            new()
            {
                Subject = Lesson.DiTestingTddSubject,
                Technology = "DI پیشرفته، تست‌نویسی و TDD",
                LessonId = "TST01",
                LessonTitle = "تزریق وابستگی عمیق: ServiceDescriptor، مالکیت Dispose و ضدالگوی Service Locator",
                Template = "repair",
                Preparation = "درک محدودهٔ Scope و تزریق صریح در سرویس‌های دات‌نت.",
                Activity = new()
                {
                    Id = "tst-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "تبدیل حل سرویس به CreateAsyncScope",
                    Prompt = "به جای حل مستقیم از ریشه، محدودهٔ ناهمگام ایجاد کن.",
                    Code = "using var scope = provider.CreateScope();",
                    Hint = "از متد ناهمگام استفاده کن.",
                    Solution = "استفاده از CreateAsyncScope با await using.",
                    SolutionCode = "await using var scope = provider.CreateAsyncScope();",
                    Explanation = "برای پشتیبانی کامل از IAsyncDisposable باید CreateAsyncScope به کار رود."
                }
            },
            new()
            {
                Subject = Lesson.ArchitecturePatternsSubject,
                Technology = "الگوهای طراحی و معماری .NET",
                LessonId = "ARC01",
                LessonTitle = "چسبندگی، همبستگی، Connascence و هزینهٔ تغییر پراکنده",
                Template = "repair",
                Preparation = "آداپتورهای زیرساخت باید internal sealed باشند و تنها قرارداد Contracts منتشر شود.",
                Activity = new()
                {
                    Id = "arc-sample",
                    Kind = "workshop",
                    AnswerFormat = "code",
                    Title = "محدودکردن دسترسی آداپتور زیرساخت",
                    Prompt = "دسترسی آداپتور زیرساخت را به internal sealed تغییر بده.",
                    Code = "public class InMemoryReservationStore : IReservationRepository { }",
                    Hint = "کلیدواژهٔ دسترسی را محدود کن.",
                    Solution = "تعریف کلاس آداپتور به شکل internal sealed.",
                    SolutionCode = "internal sealed class InMemoryReservationStore : IReservationRepository { }",
                    Explanation = "internal sealed جلوی وابستگی مستقیم سایر ماژول‌ها به آداپتور را می‌گیرد."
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
                Lesson.GitSubject,
                "Git و GitHub حرفه‌ای",
                "مفاهیم کلیدی DAG، Rebase و امنیت مخزن.",
                "https://git-scm.com/docs/git",
                [
                    ("GIT-Q1", "معماری اشیای DAG", "مقدماتی", "تفاوت شیء blob و tree در Git چیست؟",
                        "blob تنها بایت‌های خام فایل را نگه می‌دارد و tree نام فایل‌ها، مجوزها و اشاره‌گرها را ذخیره می‌کند.",
                        new InterviewLesson("GIT01", 0))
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
                Lesson.PostgreSqlSubject,
                "PostgreSQL",
                "معماری ایندکس و تراکنش در PostgreSQL.",
                "https://www.postgresql.org/docs/",
                [
                    ("PG-Q1", "ایندکس‌گذاری", "متوسط", "چه زمانی PostgreSQL با وجود ایندکس باز هم Seq Scan می‌زند؟",
                        "وقتی جدول بسیار کوچک است یا بخش بزرگی از سطرها با شرط تطبیق دارند و Cost خواندن ترتیبی کمتر است.",
                        new InterviewLesson("PG01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.SqlServerSubject,
                "SQL Server و T-SQL",
                "اصول T-SQL، ایندکس و تراکنش در SQL Server.",
                "https://learn.microsoft.com/en-us/sql/t-sql/language-reference",
                [
                    ("TSQL-Q1", "مدل داده", "مقدماتی", "نقش پیشوند N در رشته‌های فارسی SQL Server چیست؟",
                        "پیشوند N رشتهٔ ثابت را به‌صورت یونیکد (nvarchar) نگه می‌دارد تا حروف فارسی با کدپیج غیرفارسی به علامت سؤال تبدیل نشوند.",
                        new InterviewLesson("TSQL01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.EfCoreSubject,
                "Entity Framework Core",
                "مفاهیم کلیدی معماری، کوئری و کارایی EF Core 10.",
                "https://learn.microsoft.com/en-us/ef/core/",
                [
                    ("EF-Q1", "معماری و چرخهٔ عمر", "مقدماتی", "چرا نباید DbContext را با طول عمر Singleton در DI ثبت کرد؟",
                        "DbContext امن برای اجراهای هم‌زمان (thread-safe) نیست و انباشته شدن موجودیت‌ها در ChangeTracker باعث نشت حافظه و داده‌های کهنه می‌شود.",
                        new InterviewLesson("EF01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.DapperSubject,
                "Dapper و انتخاب ابزار داده",
                "مفاهیم کلیدی Dapper 2.1، AOT و انتخاب ابزار داده در .NET 10.",
                "https://github.com/DapperLib/Dapper",
                [
                    ("DAP-Q1", "معماری Dapper", "مقدماتی", "چرا نباید IDbConnection را به‌صورت Singleton در DI ثبت کرد؟",
                        "IDbConnection برای تردهای هم‌زمان ایمن نیست و باید از DbDataSource یا IDbConnectionFactory با اتصال کوتاه‌عمر استفاده کرد.",
                        new InterviewLesson("DAP01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.DockerSubject,
                "Docker و Docker Compose",
                "مفاهیم کلیدی Docker و Docker Compose در .NET 10.",
                "https://docs.docker.com/get-started/docker-overview/",
                [
                    ("DOC-Q1", "مبانی کانتینر", "مقدماتی", "تفاوت شکل آرایه‌ای Exec با Shell در ENTRYPOINT چیست؟",
                        "شکل Exec فرایند dotnet را در PID 1 نگه می‌دارد تا سیگنال SIGTERM مستقیم به برنامه تحویل داده شود.",
                        new InterviewLesson("DOC01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.AuthSecuritySubject,
                "احراز هویت و مجوز",
                "مفاهیم کلیدی احراز هویت و مجوزدهی در ASP.NET Core 10.",
                "https://learn.microsoft.com/en-us/aspnet/core/security/",
                [
                    ("AUTH-Q1", "مبانی امنیت", "مقدماتی", "تفاوت کد وضعیت ۴۰۱ و ۴۰۳ در API چیست؟",
                        "۴۰۱ نشانهٔ شکست احراز هویت (ناشناس یا توکن نامعتبر) و ۴۰۳ نشانهٔ کمبود مجوز برای کاربرِ احراز هویت‌شده است.",
                        new InterviewLesson("AUTH01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.DiTestingTddSubject,
                "DI پیشرفته، تست‌نویسی و TDD",
                "مفاهیم کلیدی تزریق وابستگی و تست در .NET 10.",
                "https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection",
                [
                    ("TST-Q1", "معماری DI", "مقدماتی", "تفاوت ValidateScopes با ValidateOnBuild در کانتینر دات‌نت چیست؟",
                        "ValidateScopes هنگام حل سرویس چک می‌کند اما ValidateOnBuild کل گراف ثبت‌شده را همان لحظهٔ BuildServiceProvider بررسی می‌نماید.",
                        new InterviewLesson("TST01", 0))
                ]),
            BuildInterviewSubject(
                Lesson.ArchitecturePatternsSubject,
                "الگوهای طراحی و معماری .NET",
                "مفاهیم کلیدی معماری تمیز، مرزبندی ماژولی و Fitness Tests.",
                "https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/",
                [
                    ("ARC-Q1", "معماری هسته‌ای", "مقدماتی", "قانون جهت وابستگی در Clean Architecture چه حکمی دارد؟",
                        "تمام وابستگی‌های زمان کامپایل باید به‌سمت هسته و دامنه اشاره کنند و دامنه هیچ وابستگی زیرساختی نداشته باشد.",
                        new InterviewLesson("ARC01", 0))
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
