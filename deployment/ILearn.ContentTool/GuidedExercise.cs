using ILearn.Domain.Learning;

namespace ILearn.ContentTool;

static class GuidedExercise
{
    public static Activity Adapt(Activity source)
    {
        if (source.Game is null && source.Puzzle is null && source.Kind is "choice" or "explain" or "workshop")
            return source;

        var evidence = Evidence(source);
        var choice = source.Kind is "detective" or "concept" && source.Answers.Length > 0;
        var prompt = source.Kind switch
        {
            "constraints" or "order" => Rewrite(source.Prompt, "ترتیب مراحل و دلیل یکی از وابستگی‌ها را بنویس."),
            "simulation" or "pipeline" => Rewrite(source.Prompt, "ترتیب عملیات و وضعیت پایانی را بنویس."),
            "groups" => Rewrite(source.Prompt, "برای هر مورد، گروه و دلیل دسته‌بندی را بنویس."),
            "questions" => Rewrite(source.Prompt, "با شواهد گزارش زیر، نوع نتیجه را مشخص کن و دلیل بیاور."),
            "counterexample" => Rewrite(source.Prompt, "یک ورودی انتخاب کن و نتیجهٔ واقعی را با نتیجهٔ ادعاشده مقایسه کن."),
            "repair" => Rewrite(source.Prompt, "اصلاح را بنویس و توضیح بده چه رفتاری را در آزمون‌ها تغییر می‌دهد."),
            "experiment" => Rewrite(source.Prompt,
                $"فرضیهٔ سازگار را انتخاب کن و با دست‌کم {source.Game!.MinimumObservations} مشاهدهٔ مشخص از آن دفاع کن."),
            "budget" => Rewrite(source.Prompt, "انتخاب‌ها، هزینهٔ کل و نیازهایی را که پوشش می‌دهند بنویس."),
            "mission" => Rewrite(source.Prompt, "برای هر موقعیت، یکی از تصمیم‌های داده‌شده را انتخاب کن و پیامدش را بنویس."),
            "trace" or "slots" or "assessment" or "deduction" => Rewrite(source.Prompt, "نتیجه یا گزینهٔ هر ردیف را بنویس."),
            "argument" => Rewrite(source.Prompt, "ادعا، شاهد و دلیل مرتبط را به‌ترتیب بنویس."),
            "contradiction" => Rewrite(source.Prompt, "ادعاهای ناسازگار را مشخص کن و بگو کدام تغییر تناقض را برطرف می‌کند."),
            "analogy" => Rewrite(source.Prompt, "دو عضو و رابطه‌ای را که بین آن‌ها برقرار است مشخص کن."),
            "domino" => Rewrite(source.Prompt, "زنجیرهٔ مفاهیم را با ترتیب معتبر بنویس."),
            "spectrum" => Rewrite(source.Prompt, "مقدار دقیق را حساب کن و محاسبه را نشان بده."),
            "detective" or "concept" => Rewrite(source.Prompt, "بر اساس شواهد، گزینهٔ درست را انتخاب کن."),
            _ => throw new InvalidDataException("Unsupported exercise format: " + source.Kind)
        };

        return new Activity
        {
            Id = "guided-" + source.Id, ContentVersion = source.ContentVersion,
            Title = source.Title, Kind = choice ? "choice" : "explain", Prompt = Join(prompt, evidence),
            Code = source.Code, OptionHints = choice ? source.OptionHints : [], Options = choice ? source.Options : [],
            Answers = choice ? source.Answers : [], Multiple = choice && source.Multiple,
            Hint = Rewrite(source.Hint), Explanation = Rewrite(source.Explanation),
            Solution = Join(Rewrite(source.Solution), ReferenceEvidence(source)), SolutionCode = source.SolutionCode,
            ReferenceFiles = source.ReferenceFiles
        };
    }

    static string Evidence(Activity source)
    {
        var options = source.Kind is "concept" or "detective" or "spectrum" ? [] : source.Options;
        var specific = (source.Kind, source.Puzzle, source.Game) switch
        {
            ("groups", { } puzzle, _) => List(puzzle.Labels, "گروه‌ها"),
            ("questions", { } puzzle, _) => List(puzzle.Questions.Select((question, i) =>
                $"{question} {(puzzle.Traits[puzzle.Target][i] ? "بله" : "خیر")}"), "گزارش بررسی"),
            ("counterexample", { } puzzle, _) when string.IsNullOrWhiteSpace(source.Code) =>
                List(puzzle.Cases.Select(sample => $"{source.Options[sample.Input[0]]} — {sample.Actual}"), "نتیجه‌های مشاهده‌شده"),
            ("repair", { } puzzle, _) => Join(
                List(source.Rows.Select((row, index) => $"{row} — {source.Options[puzzle.Initial[index]]}"), "مقدارهای فعلی"),
                $"حداکثر {puzzle.Limit} جایگاه را تغییر بده.",
                List(puzzle.Tests, "بررسی‌های مورد انتظار")),
            ("simulation" or "pipeline", { States.Length: > 0 } puzzle, _) => Join(
                List([puzzle.States[puzzle.Start]], "وضعیت شروع"),
                $"سقف {puzzle.Limit} عملیات است.",
                source.Kind == "pipeline" && !puzzle.Repeat ? "هر عملیات حداکثر یک‌بار قابل استفاده است." : ""),
            ("domino", { } puzzle, _) => Join(
                $"آغاز از «{source.Options[puzzle.Start]}» و مقصد «{source.Options[puzzle.Target]}» است.",
                List(puzzle.Required.Select(index => source.Options[index]), "مفاهیم لازم در مسیر")),
            ("spectrum", { } puzzle, _) => Join(puzzle.Criterion.Replace(
                " در این نمونه Count و ToArray هر کدام query را یک بار می‌پیمایند.", "", StringComparison.Ordinal),
                List(puzzle.Anchors, "نمونه‌های بررسی")),
            ("experiment", _, { } game) => List(game.Results.Select((_, index) => Observation(game, index)), "مشاهده‌ها"),
            ("budget", _, { } game) => Join($"بودجهٔ تمرین {game.Limit} واحد است.", List(game.Goals, "نیازها"),
                List(source.Options.Select((option, i) =>
                    $"{option} ({game.Costs[i]} واحد) · پوشش {string.Join("، ", game.Covers[i])}"), "انتخاب‌ها")),
            ("concept", _, { } game) => List(source.Options.Select((option, index) =>
                $"{option} — {string.Join("، ", game.Features.Zip(game.Traits[index], (feature, trait) => $"{feature}: {trait}"))}"),
                "ویژگی‌های گزینه‌ها"),
            ("mission", _, { } game) => Join(game.Nodes.Where(node => node.Choices.Length > 0)
                .Select(node => Join(node.Text, List(node.Choices, "تصمیم‌های ممکن"))).ToArray()),
            _ => ""
        };
        return Join(specific, List(source.Rows, "ردیف‌ها"), List(source.Clues, "شواهد"),
            source.Kind == "budget" || source.Kind == "counterexample" && !string.IsNullOrWhiteSpace(specific)
                ? "" : List(options, "موارد مسئله"));
    }

    static string ReferenceEvidence(Activity source) => (source.Kind, source.Puzzle, source.Game) switch
    {
        ("counterexample", { } puzzle, _) => List(puzzle.Cases.Where(sample => sample.Success).Select(sample =>
            $"{source.Options[sample.Input[0]]} — طبق ادعا: {sample.Expected}؛ نتیجهٔ واقعی: {sample.Actual}"), "مقایسهٔ نتیجه‌ها"),
        ("repair", { } puzzle, _) => RepairEvidence(source, puzzle),
        ("simulation" or "pipeline", { } puzzle, _) => SimulationReference(source, puzzle),
        ("budget", _, { } game) when MiniGames.BudgetPlan(source, source.Answers) is { Uncovered.Length: 0 } plan =>
            $"این نمونه {plan.Spent} واحد هزینه دارد و همهٔ نیازها را پوشش می‌دهد: {string.Join("، ", game.Goals)}.",
        ("experiment", _, { RulesRuledOut.Length: > 0 } game) => List(game.RulesRuledOut
            .SelectMany((rules, index) => rules.Select(rule => (Rule: rule, Observation: index)))
            .DistinctBy(item => item.Rule)
            .Select(item => $"فرضیهٔ «{source.Options[item.Rule]}» با این مشاهده سازگار نیست: {Observation(game, item.Observation)}"),
            "شواهد رد فرضیه‌ها"),
        _ => ""
    };

    static string RepairEvidence(Activity source, Puzzle puzzle)
    {
        var repaired = puzzle.Cases.First(sample => sample.Passed.All(passed => passed) &&
            Puzzles.RepairCost(source, sample.Input.Select(index => index.ToString())) <= puzzle.Limit);
        var initial = puzzle.Cases.FirstOrDefault(sample => sample.Input.SequenceEqual(puzzle.Initial));
        var outcomes = initial is null ? [] : puzzle.Tests.Where((_, index) => !initial.Passed[index]).ToArray();
        return Join(
            List(outcomes, "آزمون‌هایی که در نسخهٔ اولیه رد می‌شوند و پس از اصلاح می‌گذرند"),
            repaired.Reason,
            "نسخهٔ اصلاح‌شده همهٔ آزمون‌های داده‌شده را می‌گذراند.");
    }

    static string SimulationReference(Activity source, Puzzle puzzle)
    {
        var steps = source.Solution.Split('\n', StringSplitOptions.TrimEntries)
            .Select(line => Array.IndexOf(source.Options, line)).Where(index => index >= 0).ToArray();
        if (steps.Length == 0 || !puzzle.Targets.Contains(Puzzles.State(source, steps)))
            return List(puzzle.Targets.Select(index => puzzle.States[index]), "وضعیت پایانی");
        return List(steps.Select((step, index) =>
            $"{source.Options[step]} — {puzzle.States[Puzzles.State(source, steps.Take(index + 1))]}"),
            "وضعیت پس از هر مرحله");
    }

    static string Observation(MiniGame game, int index) =>
        game.ExperimentInputs.ElementAtOrDefault(index) is { Length: > 0 } input
            ? $"{input} · {game.Results[index]}" : game.Results[index];

    static string List(IEnumerable<string> items, string label)
    {
        var entries = items.Where(item => !string.IsNullOrWhiteSpace(item)).Distinct().ToArray();
        return entries.Length == 0 ? "" : $"**{label}**\n\n- {string.Join("\n- ", entries)}";
    }

    static string Join(params string[] parts) => string.Join("\n\n", parts.Where(part => !string.IsNullOrWhiteSpace(part)));

    static string Rewrite(string text, string task = "") => Join(text
        .Replace("کارت‌ها را بچین", "مراحل را مرتب کن", StringComparison.Ordinal)
        .Replace("دستورهای روی دکمه‌ها", "دستورهای داده‌شده", StringComparison.Ordinal)
        .Replace("در بازی آزمایشی،", "در شروع اجرای برنامه،", StringComparison.Ordinal)
        .Replace("حداکثر ۵ حرکت داری.", "از حداکثر ۵ دستور استفاده کن.", StringComparison.Ordinal)
        .Replace("حداکثر دو حرکت داری.", "از حداکثر دو دستور استفاده کن.", StringComparison.Ordinal)
        .Replace("دو سرنخ از اجرای آزمایشی باز کن و مشخص کن", "دو شاهد اجرای آزمایشی را بخوان و مشخص کن", StringComparison.Ordinal)
        .Replace("حداکثر سه گزارش باز کن تا بفهمی", "گزارش‌های زیر را مقایسه کن و توضیح بده", StringComparison.Ordinal)
        .Replace("روش سازگار را در چهار حدس پیدا کن و از مقایسهٔ ویژگی‌ها کمک بگیر.", "ویژگی‌های گزینه‌ها را با نیاز گزارش مقایسه کن.", StringComparison.Ordinal)
        .Replace("کارت‌های شاهد یافته‌های بررسی کد هستند.", "شاهدها از بررسی کد به دست آمده‌اند.", StringComparison.Ordinal)
        .Replace("خروجی کارت فعلی و ورودی کارت بعدی", "خروجی هر مرحله و ورودی مرحلهٔ بعد", StringComparison.Ordinal)
        .Replace("جهت اتصال و کارت‌های لازم را نگه دار.", "جهت رابطه و مفاهیم لازم را در نظر بگیر.", StringComparison.Ordinal)
        .Replace("روی دکمه", "برای این انتخاب", StringComparison.Ordinal)
        .Replace("را بزن", "را اجرا کن", StringComparison.Ordinal)
        .Replace("بازی صدای ذخیره‌شده", "برنامه صدای ذخیره‌شده", StringComparison.Ordinal)
        .Replace("از پنج ورودی حداکثر سه مورد را امتحان کن. ", "", StringComparison.Ordinal)
        .Replace("حداکثر سه گزارش از پنج اجرای مستقل را باز کن تا", "گزارش‌های اجرای مستقل را مقایسه کن تا", StringComparison.Ordinal)
        .Replace("خروجی‌های آماده را باز کن. ", "", StringComparison.Ordinal)
        .Replace("از پنج درخواست، حداکثر سه مورد را باز کن تا بفهمی", "در نمونه‌های درخواست زیر مشخص کن", StringComparison.Ordinal)
        .Replace("حداکثر سه گزارش از پنج مورد را باز کن و", "گزارش‌ها را مقایسه کن و", StringComparison.Ordinal)
        .Replace("حداکثر سه آزمایش باز کن و تعیین کن", "گزارش آزمایش‌ها را مقایسه کن و تعیین کن", StringComparison.Ordinal)
        .Replace("مشاهده‌ها را دربارهٔ POST نمونه باز کن", "مشاهده‌های POST نمونه را بخوان", StringComparison.Ordinal)
        .Replace("با سه آزمایش مشخص کن", "با مقایسهٔ گزارش‌ها مشخص کن", StringComparison.Ordinal)
        .Replace("حداکثر سه آزمایش انتخاب کن تا", "مشاهده‌ها را مقایسه کن تا", StringComparison.Ordinal)
        .Replace("سه آزمایش فرصت داری. درخواست‌هایی را انتخاب کن", "از میان مشاهده‌ها، گزارش درخواست‌هایی را پیدا کن", StringComparison.Ordinal)
        .Replace("از پنج ورودی، حداکثر سه تا را آزمایش کن تا", "نتیجه‌های زیر را مقایسه کن تا", StringComparison.Ordinal)
        .Replace("واسط اجازه می‌دهد سه ورودی از پنج ورودی را آزمایش کنی. ورودی‌هایی را انتخاب کن", "گزارش ورودی‌هایی را پیدا کن", StringComparison.Ordinal)
        .Replace("سه مشاهدهٔ یک پنجره و شروع پنجرهٔ بعد را باز کن.", "رفتار محدودیت نرخ را در یک پنجره و ابتدای پنجرهٔ بعد مقایسه کن.", StringComparison.Ordinal), task);
}
