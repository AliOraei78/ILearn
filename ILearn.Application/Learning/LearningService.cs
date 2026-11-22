namespace ILearn.Application.Learning;

public static class LearningService
{
    public static int Xp(ICurriculum content, Progress progress) => Xp(content.Lessons, progress, content.CodeExercises) +
        progress.Entries.Where(entry => entry.Value.Complete).Sum(entry => content.RetiredActivityXp.GetValueOrDefault(entry.Key));

    public static int Xp(IEnumerable<Lesson> lessons, Progress progress, IEnumerable<CodeExercise>? codeExercises = null) =>
        lessons.Sum(l => l.Activities.Where(a => progress.Entries.GetValueOrDefault(l.ActivityKey(a.Id))?.Complete == true).Sum(a => a.Xp)) +
        (codeExercises?.Where(exercise => progress.Entries.GetValueOrDefault(exercise.Key)?.Complete == true).Sum(exercise => exercise.Xp) ?? 0);
    public static void Start(Progress progress, string lesson) => progress.IntroductionsRead.Add(Lesson.ProgressKey(lesson));
    public static void Start(Progress progress, Lesson lesson) => progress.IntroductionsRead.Add(lesson.SaveKey);
    public static string CurrentFeedback(Activity activity, Entry entry)
    {
        if(activity.IsAi)return entry.Feedback;
        // Saved verdicts can outlive an edit to the lesson's explanation or hint.
        if(entry.Feedback.StartsWith("درست بود. ",StringComparison.Ordinal))return CorrectAnswer(activity, entry.GameState);
        if(entry.Feedback.StartsWith("هنوز درست نیست. ",StringComparison.Ordinal))return IncorrectAnswer(activity, entry.Answers, entry.GameState);
        if(activity.Kind == "constraints" && entry.Feedback.StartsWith("در این چینش ", StringComparison.Ordinal))
            return IncorrectAnswer(activity, entry.Answers, entry.GameState);
        return entry.Feedback;
    }
    public static Activity ReferenceActivity(Activity activity, Entry entry)
    {
        if (activity.Kind != "questions" || activity.Puzzle is not { } puzzle) return activity;
        var target = Puzzles.QuestionTarget(puzzle, entry.GameState);
        if (!puzzle.QuestionAlternatives.TryGetValue(target, out var explanation)) return activity;
        var clues = puzzle.Questions.Select((question, index) => $"{question} {(puzzle.Traits[target][index] ? "بله" : "خیر")}");
        return activity.WithSolution($"گزینهٔ این دور «{activity.Options[target]}» است.\n{explanation}\n\n" + string.Join("\n", clues));
    }
    static string CorrectAnswer(Activity activity, MiniGameState state)
    {
        var explanation = activity.Explanation;
        if (activity.Kind == "questions" && activity.Puzzle is { } puzzle &&
            puzzle.QuestionAlternatives.TryGetValue(Puzzles.QuestionTarget(puzzle, state), out var alternate))
            explanation = alternate;
        return "درست بود. " + explanation;
    }
    static string IncorrectAnswer(Activity activity, IReadOnlyList<string> input, MiniGameState state)
    {
        var hint = activity.Hint;
        if (activity.Kind == "counterexample" && Puzzles.WasTested(state, input) &&
            Puzzles.Configuration(activity, input) is { Success: false } sample)
            return "هنوز درست نیست. این نمونه ادعا را رد نمی‌کند. " + sample.Reason + " نمونهٔ دیگری را آزمایش کن.";
        if (activity.Kind is ("argument" or "analogy") &&
            Puzzles.Configuration(activity, input) is { Success: false, Reason.Length: > 0 } proof)
            return "هنوز درست نیست. " + proof.Reason;
        if (activity.Kind == "constraints" && Puzzles.OrderViolations(activity, input) is { Length: > 0 } violations)
        {
            var edge = violations[0];
            return $"هنوز درست نیست. در این چینش {violations.Length} وابستگی رعایت نشده. «{activity.Options[edge[0]]}» را پیش از «{activity.Options[edge[1]]}» انجام بده.";
        }
        if (activity.Kind == "questions" && activity.Puzzle is { } questions &&
            input is [var guess] && int.TryParse(guess, out var candidate))
        {
            var target = Puzzles.QuestionTarget(questions, state);
            if (Puzzles.ContradictingQuestion(questions, state.History, candidate, target) is { } question)
            {
                var answer = questions.Traits[target][question] ? "بله" : "خیر";
                return $"هنوز درست نیست. پاسخ پرسش «{questions.Questions[question]}» «{answer}» بود. آن را با گزینهٔ انتخابی مقایسه کن.";
            }
        }
        if (activity.Kind == "experiment" && activity.Game is { } experiment &&
            input is [var selectedRule] && int.TryParse(selectedRule, out var rule) &&
            MiniGames.ContradictingExperiment(activity, state, rule) is { } observation &&
            observation < experiment.ExperimentInputs.Length)
            return $"هنوز درست نیست. نتیجهٔ آزمایش {observation + 1}، «{experiment.ExperimentInputs[observation]}»، با قانون انتخابی سازگار نیست. " + hint;
        if (activity.Kind == "budget" && activity.Game is { } game &&
            MiniGames.BudgetPlan(activity, input) is { } budget)
        {
            var over = budget.Spent - game.Limit;
            var cost = over > 0 ? $"هزینهٔ طرح {over} واحد از سقف بیشتر است. " : "";
            var coverage = budget.Uncovered.Length > 0
                ? $"این نیازها هنوز پوشش ندارند: {string.Join("، ", budget.Uncovered)}. " : "";
            return "هنوز درست نیست. " + cost + coverage + hint;
        }
        if (activity.Kind is ("slots" or "assessment" or "trace") && CompleteRowAnswer(activity, input))
        {
            var matched = input.Intersect(activity.Answers).Count();
            var firstWrong = activity.Kind == "trace" ? FirstIncorrectStep(activity, input) : -1;
            var retry = firstWrong >= 0 ? $"ردگیری را از قدم {firstWrong + 1} دوباره شروع کن. " : "";
            return $"هنوز درست نیست. {matched} از {activity.Rows.Length} پاسخ درست است. " + retry + hint;
        }
        if (activity.Kind == "deduction" && DeductionIssue(activity, state) is null)
        {
            var matched = MiniGames.ConfirmedMatches(state).Intersect(activity.Answers).Count();
            return $"هنوز درست نیست. {matched} از {activity.Rows.Length} تطبیق درست است. " + hint;
        }
        if (activity.OptionHints.Length > 0 && input is [var selection] &&
            int.TryParse(selection, out var option) && option >= 0 && option < activity.OptionHints.Length &&
            !string.IsNullOrWhiteSpace(activity.OptionHints[option]))
            hint = activity.OptionHints[option];
        return "هنوز درست نیست. " + hint;
    }
    static bool CompleteRowAnswer(Activity activity, IReadOnlyList<string> input)
    {
        if (input.Count != activity.Rows.Length || input.Count == 0) return false;
        var rows = new HashSet<int>();
        foreach (var key in input)
        {
            if (!TryRowAnswer(activity, key, out var index) || !rows.Add(index))
                return false;
        }
        return true;
    }
    public static bool TryRowAnswer(Activity activity, string key, out int row)
    {
        row = -1;
        return key.Split(':') is [var index, var option] &&
            int.TryParse(index, out row) && row >= 0 && row < activity.Rows.Length &&
            int.TryParse(option, out var choice) && choice >= 0 && choice < activity.Options.Length;
    }
    static int FirstUnansweredStep(Activity activity, IReadOnlyList<string> input)
    {
        var answered = new HashSet<int>();
        foreach (var key in input)
            if (TryRowAnswer(activity, key, out var row)) answered.Add(row);
        return Enumerable.Range(0, activity.Rows.Length).FirstOrDefault(row => !answered.Contains(row), -1);
    }
    static int FirstIncorrectStep(Activity activity, IReadOnlyList<string> input)
    {
        var first = activity.Rows.Length;
        foreach (var key in activity.Answers.Except(input))
            if (TryRowAnswer(activity, key, out var row)) first = Math.Min(first, row);
        return first < activity.Rows.Length ? first : -1;
    }
    static string? DeductionIssue(Activity activity, MiniGameState state)
    {
        if (!MiniGames.ValidState(activity, state, []))
            return "علامت‌های جدول معتبر نیستند. دور را دوباره شروع کن.";
        var counts = new int[activity.Rows.Length];
        foreach (var key in MiniGames.ConfirmedMatches(state))
            counts[int.Parse(key.AsSpan(0, key.IndexOf(':')))]++;
        for (var index = 0; index < counts.Length; index++)
        {
            if (counts[index] == 0) return $"برای «{activity.Rows[index]}» یک گزینه را تأیید کن.";
            if (counts[index] > 1) return $"برای «{activity.Rows[index]}» فقط یک گزینه را در وضعیت تأیید بگذار.";
        }
        return null;
    }
    public static (Lesson Lesson, int Position)? NextReview(
        IEnumerable<Lesson> lessons, Progress progress, Lesson? current = null, int position = -1)
    {
        (Lesson Lesson, int Position)? first = null;
        var passedCurrent = current is null;
        foreach (var lesson in lessons)
        {
            for (var index = 0; index < lesson.Activities.Count; index++)
            {
                if (lesson.Id == current?.Id && index == position)
                {
                    passedCurrent = true;
                    continue;
                }
                if (progress.Entries.GetValueOrDefault(lesson.ActivityKey(lesson.Activities[index].Id))?.NeedsReview != true)
                    continue;
                if (passedCurrent) return (lesson, index);
                first ??= (lesson, index);
            }
        }
        return first;
    }
    public static void Complete(Entry entry) { if (string.IsNullOrWhiteSpace(entry.Draft)) return; entry.Complete = true; entry.Source = "ثبت شخصی"; entry.NeedsReview = entry.FeedbackError = false; entry.Feedback = "تکمیل با ارزیابی شخصی ثبت شد."; }
    public static void Check(Activity activity, Entry entry, IEnumerable<string> values, int clues)
    {
        var input = values.ToArray();
        if (activity.Puzzle is { } puzzle)
        {
            var issue = Puzzles.Missing(activity, entry.GameState, input);
            if (issue is not null)
            {
                entry.FeedbackError = activity.Kind != "groups" || Puzzles.GroupErrors(activity, entry.GameState) >= puzzle.Limit;
                entry.Feedback = issue;
                return;
            }
            var solved = Puzzles.Check(activity, entry.GameState, input);
            entry.FeedbackError = entry.NeedsReview = !solved;
            if (solved)
            {
                entry.Complete = true;
                entry.Source = "پاسخ‌نامه";
                entry.Feedback = CorrectAnswer(activity, entry.GameState);
            }
            else if (activity.Kind == "repair")
                entry.Feedback = Puzzles.RepairCost(activity, input) > puzzle.Limit
                    ? $"حداکثر {puzzle.Limit} جایگاه می‌تواند با نسخهٔ اولیه فرق داشته باشد. تغییرها را کمتر کن و نسخهٔ تازه را آزمایش کن."
                    : "تست‌های ردشده را در نتیجهٔ آزمایش ببین و تعمیر را دوباره امتحان کن. " + activity.Hint;
            else
                entry.Feedback = IncorrectAnswer(activity, input, entry.GameState);
            return;
        }
        var game = activity.Game;
        var node = game is not null && activity.Kind == "mission" ? MiniGames.Node(activity, entry.GameState) : -1;
        var missing = activity.Kind switch
        {
            "explain" or "workshop" => "پاسخت را در کادر بنویس و بررسی مدل یا ثبت شخصی تکمیل را انتخاب کن.",
            "detective" when clues < 2 => "اول دو سرنخ را بررسی کن.",
            "slots" or "assessment" or "trace" when !CompleteRowAnswer(activity, input) => "پاسخ همهٔ ردیف‌ها یا قدم‌ها را انتخاب کن، سپس جواب را ثبت کن.",
            "concept" when entry.GameState.History.Count == 0 => "ابتدا یک حدس انتخاب کن، سپس جواب را ثبت کن.",
            "budget" when MiniGames.BudgetPlan(activity, input) is null => "انتخاب‌های این دور معتبر نیستند. دور را دوباره شروع کن.",
            "experiment" when game is not null && entry.GameState.History.Count < game.MinimumObservations =>
                $"پیش از ثبت نتیجه، دست‌کم {game.MinimumObservations} آزمایش متفاوت باز کن.",
            "experiment" when game is not null && !MiniGames.HasExperimentEvidence(activity, entry.GameState) =>
                entry.GameState.History.Count >= game.Limit
                    ? "چند قانون هنوز با نتیجه‌ها سازگارند. یک دور تازه شروع کن و ورودی‌هایی را بیازما که این قانون‌ها را از هم جدا می‌کنند."
                    : "چند قانون هنوز با نتیجه‌ها سازگارند. آزمایشی را انتخاب کن که برای آن‌ها نتیجهٔ متفاوتی داشته باشد.",
            "experiment" when input.Length == 0 => "نتیجهٔ آزمایش‌ها را مقایسه کن و یک قانون انتخاب کن.",
            "mission" when game is not null && node >= 0 && node < game.Nodes.Length && game.Nodes[node].Choices.Length > 0 =>
                "مسیر هنوز به پایان نرسیده است. تصمیم بعدی را بگیر و سپس جواب را ثبت کن.",
            "deduction" => DeductionIssue(activity, entry.GameState),
            _ when input.Length == 0 && activity.Kind is not ("order" or "concept" or "mission" or "deduction") => "ابتدا گزینهٔ پاسخ را انتخاب کن.",
            _ => null
        };
        if (missing is not null)
        {
            entry.FeedbackError = true;
            if (activity.Kind == "trace" && FirstUnansweredStep(activity, input) is >= 0 and var firstMissing)
            {
                entry.Step = firstMissing;
                missing = $"برای قدم {firstMissing + 1} هم پاسخ انتخاب کن، سپس جواب را ثبت کن.";
            }
            entry.Feedback = missing;
            return;
        }
        var correct = game is not null ? MiniGames.Check(activity, entry.GameState, input) : activity.Kind == "order" ? activity.Answers.SequenceEqual(input) : activity.Check(input);
        if (!correct && activity.Kind == "trace" && FirstIncorrectStep(activity, input) is >= 0 and var firstWrong)
            entry.Step = firstWrong;
        entry.FeedbackError = entry.NeedsReview = !correct; entry.Feedback = correct ? "درست بود. " + activity.Explanation : IncorrectAnswer(activity, input, entry.GameState);
        if (correct) { entry.Complete = true; entry.Source = "پاسخ‌نامه"; }
    }
}
