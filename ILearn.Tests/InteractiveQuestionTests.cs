using System.Text.Json;

namespace ILearn.Tests;

public sealed class InteractiveQuestionTests
{
    [Fact]
    public void MultiChoiceGradesUnorderedSetsAndFormatsReference()
    {
        var q = new StudyQuestion("تشخیص قرارداد", "کدام متدها بدون اثر جانبی هستند؟", "0,2",
            "GET و HEAD نباید وضعیت منبع را تغییر دهند.", ["GET", "POST", "HEAD"])
        {
            Kind = "multi-choice",
            OptionHints = ["", "POST منبع تازه می‌سازد.", ""]
        };

        Assert.Equal("multi-choice", q.EffectiveKind);
        Assert.True(AssessmentGrader.Matches(q, "2,0"));
        Assert.True(AssessmentGrader.Matches(q, "۲،۰"));
        Assert.False(AssessmentGrader.Matches(q, "0"));
        Assert.False(AssessmentGrader.Matches(q, "0,1"));
        Assert.Equal("GET ، HEAD", AssessmentGrader.ReferenceAnswer(q));
    }

    [Fact]
    public void BugLineGradesOneBasedLineNumbersWithPersianOrLatinDigits()
    {
        var q = new StudyQuestion("عیب‌یابی شرط", "کدام خط باعث خطای اندیس می‌شود؟", "3",
            "شرط باید < باشد نه <=.", null)
        {
            Kind = "bug-line",
            Code = "int[] items = { 1, 2 };\nint sum = 0;\nfor (int i = 0; i <= items.Length; i++)\n    sum += items[i];"
        };

        Assert.True(AssessmentGrader.Matches(q, "3"));
        Assert.True(AssessmentGrader.Matches(q, "۳"));
        Assert.False(AssessmentGrader.Matches(q, "2"));
        Assert.Contains("خط 3:", AssessmentGrader.ReferenceAnswer(q));
    }

    [Fact]
    public void OrderQuestionNeverStartsSolvedAndAcceptsValidAlternatives()
    {
        var q = new StudyQuestion("وابستگی مراحل", "مراحل را به ترتیب درست بچین.", "0,1,2",
            "ابتدا پوشه و ذخیره، سپس اجرا.", ["پوشه بساز", "کد را بنویس", "اجرا کن"])
        {
            Kind = "order",
            AcceptedAnswers = ["1,0,2"]
        };

        for (var i = 0; i < 10; i++)
        {
            var initial = string.Join(",", q.ItemOrder(Guid.NewGuid()));
            Assert.NotEqual("0,1,2", initial);
            Assert.NotEqual("1,0,2", initial);
        }

        Assert.True(AssessmentGrader.Matches(q, "0,1,2"));
        Assert.True(AssessmentGrader.Matches(q, "۱،۰،۲"));
        Assert.False(AssessmentGrader.Matches(q, "2,1,0"));
        Assert.Contains("1) پوشه بساز", AssessmentGrader.ReferenceAnswer(q));
    }

    [Fact]
    public void CodeBlankAndTextNormalizeSafelyWhilePreservingQuotedSqlCase()
    {
        var sqlQ = new StudyQuestion("تکمیل پرس‌وجو", "شرط نام شهر را کامل کن.", "WHERE city = 'North'",
            "رشته در SQL با کوتیشن تکی و حساس به حروف بزرگ و کوچک است.")
        {
            Kind = "code-blank",
            AcceptedAnswers = ["where city='North'"]
        };

        Assert.True(AssessmentGrader.Matches(sqlQ, "where   city = 'North'", Lesson.SqlSubject));
        Assert.False(AssessmentGrader.Matches(sqlQ, "where city = 'north'", Lesson.SqlSubject));
        Assert.True(AssessmentGrader.Matches(sqlQ, "where   city = 'North'", Lesson.SqlServerSubject));
        Assert.False(AssessmentGrader.Matches(sqlQ, "where city = 'north'", Lesson.SqlServerSubject));

        var csharpQ = new StudyQuestion("تکمیل کد", "کلیدواژهٔ خواندن فقط‌خواندنی را بنویس.", "readonly",
            "فیلد readonly فقط هنگام ساخت مقدار می‌گیرد.")
        {
            Kind = "code-blank"
        };
        Assert.True(AssessmentGrader.Matches(csharpQ, "readonly", Lesson.CSharpSubject));
        Assert.False(AssessmentGrader.Matches(csharpQ, "ReadOnly", Lesson.CSharpSubject));

        var textQ = new StudyQuestion("مفهوم", "این سازوکار چه نام دارد؟", "بستار یا closure",
            "بستار متغیر محیطی را نگه می‌دارد.")
        {
            Kind = "text",
            AcceptedAnswers = ["closure"]
        };
        Assert.True(AssessmentGrader.Matches(textQ, "Closure", Lesson.CSharpSubject));
        Assert.True(AssessmentGrader.Matches(textQ, "بستار یا closure", Lesson.CSharpSubject));
    }

    [Fact]
    public void GuidedActivitiesEvaluateAllInteractiveFormatsDeterministicallyAndPersist()
    {
        var orderAct = new Activity
        {
            Id = "order-1", Kind = "order", Title = "ترتیب", Prompt = "مرتب کن",
            Options = ["اول", "دوم", "سوم"], Answers = ["0", "1", "2"], AcceptedAnswers = ["1,0,2"],
            Hint = "کمک", Solution = "توضیح", Explanation = "توضیح"
        };
        Assert.True(ActivityEvaluation.Check(orderAct, new("", ["1", "0", "2"], true)));
        Assert.False(ActivityEvaluation.Check(orderAct, new("", ["2", "1", "0"], true)));

        var matchAct = new Activity
        {
            Id = "match-1", Kind = "match", Title = "تطبیق", Prompt = "وصل کن",
            Rows = ["R1", "R2"], Options = ["O1", "O2"], Answers = ["0:1", "1:0"],
            Hint = "کمک", Solution = "توضیح", Explanation = "توضیح"
        };
        Assert.True(ActivityEvaluation.Check(matchAct, new("", ["1:0", "0:1"], true)));
        Assert.False(ActivityEvaluation.Check(matchAct, new("", ["0:0", "1:1"], true)));

        var bugAct = new Activity
        {
            Id = "bug-1", Kind = "bug-line", Title = "باگ", Prompt = "خط غلط؟",
            Code = "var x = 1;\nvar y = x / 0;", Answers = ["2"],
            Hint = "تقسیم", Solution = "خط ۲", Explanation = "تقسیم بر صفر"
        };
        Assert.True(ActivityEvaluation.Check(bugAct, new("", ["۲"], true)));
        Assert.False(ActivityEvaluation.Check(bugAct, new("", ["1"], true)));

        var fillAct = new Activity
        {
            Id = "fill-1", Kind = "fill-blank", Title = "تکمیل", Prompt = "کد؟",
            AnswerFormat = "sql", Solution = "GROUP BY", AcceptedAnswers = ["group by"],
            Hint = "گروه‌بندی", SolutionCode = "", Explanation = "گروه‌بندی ردیف‌ها"
        };
        Assert.True(ActivityEvaluation.Check(fillAct, new("group   by", [], true)));

        var repairAct = new Activity
        {
            Id = "rep-1", Kind = "repair", Title = "تصحیح", Prompt = "اصلاح کن",
            AnswerFormat = "code", Code = "if (a = 1) {}", SolutionCode = "if (a == 1) {}",
            RubricCriteria = ["استفاده از عملگر مقایسه == به‌جای ="],
            Hint = "مقایسه", Solution = "توضیح", Explanation = "توضیح"
        };
        Assert.True(repairAct.IsAi);
        Assert.True(ActivityEvaluation.Check(repairAct, new("if (a == 1) {}", [], true)));
        Assert.False(ActivityEvaluation.Check(repairAct, new("if (a = 1) {}", [], true)));
    }

    [Fact]
    public void StudyContentAndCurriculumSnapshotValidateAllNewKinds()
    {
        var pack = CurriculumSnapshot.ReadPack(File.ReadAllBytes(
            Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"))));
        var clone = JsonSerializer.Deserialize<CurriculumSnapshot>(
            JsonSerializer.Serialize(pack, CurriculumSnapshot.Serialization), CurriculumSnapshot.Serialization)!;
        clone.Validate();

        var q = new StudyQuestion("مهارت", "سؤال؟", "1,0", "توضیح", ["الف", "ب"]) { Kind = "order" };
        var mc = new StudyQuestion("مهارت", "سؤال؟", "0,2", "توضیح", ["الف", "ب", "ج"]) { Kind = "multi-choice", OptionHints = ["", "ب غلط است", ""] };
        var bl = new StudyQuestion("مهارت", "خط؟", "2", "توضیح") { Kind = "bug-line", Code = "a;\nb;" };
        Assert.Equal("order", q.EffectiveKind);
        Assert.Equal("multi-choice", mc.EffectiveKind);
        Assert.Equal("bug-line", bl.EffectiveKind);
    }

    [Fact]
    public void AppealEvaluatesNonNumericRubricItemsAccurately()
    {
        var state = new StudyTopicProgress();
        state.Attempts.Add(new(StudyStage.Assessment, new(2026, 11, 22), ["۲،۰", "خطا"], 50, ["مهارت دوم"],
            Rubric:
            [
                new("مهارت اول", "0,2", "بازخورد اول", "الف ، ج", "multi-choice"),
                new("مهارت دوم", "2", "بازخورد دوم", "خط ۲", "bug-line")
            ]));

        var appealed = AssessmentGrader.Appeal(state, 0, "بررسی دوباره");
        Assert.Contains("مهارت اول — درست است.", appealed.AppealResult);
        Assert.Contains("مهارت دوم — بازخورد دوم", appealed.AppealResult);
    }

    [Fact]
    public void StudyPack_PassesFullSnapshotValidation()
    {
        var packPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        var pack = CurriculumSnapshot.ReadPack(File.ReadAllBytes(packPath));
        pack.Validate();

        Assert.Equal(13, pack.Courses.Count);
        Assert.Equal(1, pack.Courses.Count(c => c.IsCore));
        Assert.Equal(12, pack.Courses.Count(c => !c.IsCore));
        Assert.Equal(458, pack.Lessons.Count);
        var referenceCourses = pack.Courses.Where(c => !c.IsCore).Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        Assert.Equal(433, pack.Lessons.Count(l => referenceCourses.Contains(l.Subject)));
        Assert.Equal(1168, pack.Lessons.Where(l => referenceCourses.Contains(l.Subject)).Sum(l => l.Sessions.Count()));
        Assert.Equal(12, pack.CodeTemplates.Count);

        var guidedKinds = pack.Lessons.SelectMany(l => l.Activities).Select(a => a.Kind).ToHashSet(StringComparer.Ordinal);
        string[] expectedGuided = ["choice", "bug-line", "fill-blank", "order", "match", "repair", "explain", "workshop"];
        foreach (var kind in expectedGuided)
            Assert.Contains(kind, guidedKinds);

        string[] expectedAssess = ["choice", "multi-choice", "number", "text", "code-blank", "bug-line", "order", "code-fix"];
        foreach (var course in pack.Courses.Where(c => !c.IsCore))
        {
            var courseKinds = pack.Lessons
                .Where(l => l.CourseId == course.Id)
                .SelectMany(l => pack.StudyAssessments[l.Id])
                .SelectMany(v => v)
                .Select(q => q.EffectiveKind)
                .ToHashSet(StringComparer.Ordinal);
            foreach (var kind in expectedAssess)
                Assert.Contains(kind, courseKinds);
        }

        var crSubjects = pack.CodeRoomSamples.Select(s => s.Subject).ToHashSet(StringComparer.Ordinal);
        foreach (var subject in new[] { "csharp", "git", "sql-fundamentals", "rest-api", "postgresql", "sql-server", "ef-core", "dapper", "docker", "auth-security", "di-testing-tdd", "architecture-patterns", "redis" })
            Assert.Contains(subject, crSubjects);

        var ivById = pack.Interviews.ToDictionary(i => i.Id, StringComparer.Ordinal);
        foreach (var subject in new[] { "csharp", "git", "sql-fundamentals", "rest-api", "postgresql", "sql-server", "ef-core", "dapper", "docker", "auth-security", "di-testing-tdd", "architecture-patterns" })
        {
            Assert.True(ivById.TryGetValue(subject, out var bank), $"Missing interview subject {subject}");
            Assert.True(bank.Questions.Count >= 25, $"Expected >=25 questions for {subject}, found {bank.Questions.Count}");
        }
    }
}
