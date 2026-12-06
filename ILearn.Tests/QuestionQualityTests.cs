using System.Globalization;
using System.Text.RegularExpressions;

namespace ILearn.Tests;

public sealed partial class QuestionQualityTests
{
    static readonly Lazy<CurriculumSnapshot> Pack = new(() =>
    {
        var path = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        return CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
    });

    static readonly string[] LegacyUiPhrases =
    [
        "در این شبیه‌ساز",
        "مدل بازی",
        "هزینهٔ هر کارت",
        "گروه دوتایی",
        "نتیجه‌های مشاهده‌شده"
    ];

    static readonly string[] BrokenRubricHeaders =
    [
        "یک مسیر معتبر:",
        "موارد ضروری:",
        "پاسخ معتبر:",
        "نکات کلیدی:"
    ];

    [Fact]
    public void AllInputQuestionsAndExercisesHaveNonEmptyPlaceholders()
    {
        var pack = Pack.Value;
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    if (item.EffectiveKind is "number" or "text" or "code-blank" or "code-fix")
                    {
                        if (string.IsNullOrWhiteSpace(item.Placeholder) || item.Placeholder.Trim().Length < 6)
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} ({item.EffectiveKind}) has missing/short placeholder.");
                    }
                }
            }
        }

        foreach (var lesson in pack.Lessons)
        {
            foreach (var act in lesson.Activities)
            {
                if (act.Kind is "fill-blank" or "repair" or "explain" or "workshop")
                {
                    if (string.IsNullOrWhiteSpace(act.Placeholder) || act.Placeholder.Trim().Length < 8)
                        failures.Add($"Activity {lesson.Id}/{act.Id} ({act.Kind}) has missing/short placeholder.");
                }
            }

            for (var s = 0; s < lesson.Sessions.Length; s++)
            {
                var practice = lesson.Sessions[s].Practice;
                if (practice is null) continue;
                var exercise = practice.AsExercise(lesson.GetSessionResumeIndex(s), lesson.Subject);
                if (string.IsNullOrWhiteSpace(exercise.Placeholder) || exercise.Placeholder.Trim().Length < 10)
                    failures.Add($"Practice {lesson.Id}#{s} produced empty/short placeholder.");
                if (lesson.Subject == Lesson.RestApiCoreSubject &&
                    exercise.Placeholder!.Contains("SQL", StringComparison.OrdinalIgnoreCase))
                    failures.Add($"REST API practice {lesson.Id}#{s} received misleading SQL placeholder: {exercise.Placeholder}");
            }
        }

        Assert.True(failures.Count == 0, $"Placeholder clarity failures ({failures.Count}):\n" + string.Join("\n", failures.Take(30)));
    }

    [Fact]
    public void NoPlaceholderLeaksExpectedAnswers()
    {
        var pack = Pack.Value;
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    var ph = item.Placeholder?.Trim();
                    if (string.IsNullOrEmpty(ph)) continue;

                    var kind = item.EffectiveKind;
                    var phNorm = Normalize(ph);
                    var answers = new List<string> { item.Answer };
                    if (item.AcceptedAnswers is { Length: > 0 })
                        answers.AddRange(item.AcceptedAnswers);

                    if (kind is "code-blank" or "text" or "code-fix")
                    {
                        foreach (var ans in answers)
                        {
                            var ansNorm = Normalize(ans);
                            if (ansNorm.Length < 2) continue;

                            if (phNorm == ansNorm || ContainsWholeToken(phNorm, ansNorm))
                            {
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) placeholder leaks answer '{ans}': {ph}");
                                break;
                            }
                        }

                        // Guard against ellipsis-prefix leaks like "مثلاً Interlocked..."
                        foreach (Match m in EllipsisPrefixRegex().Matches(ph))
                        {
                            var prefix = Normalize(m.Groups[1].Value);
                            if (prefix.Length >= 3 && answers.Any(a => Normalize(a).StartsWith(prefix, StringComparison.OrdinalIgnoreCase)))
                            {
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) placeholder leaks prefix '{prefix}': {ph}");
                                break;
                            }
                        }
                    }
                    else if (kind == "number")
                    {
                        var ansNorm = NormalizeDigits(item.Answer).Replace(" ", "", StringComparison.Ordinal);
                        var phDigits = NormalizeDigits(ph).Replace(" ", "", StringComparison.Ordinal);
                        if (ansNorm.Contains(',', StringComparison.Ordinal))
                        {
                            if (phDigits.Contains(ansNorm, StringComparison.Ordinal))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} (number) placeholder leaks multi-number answer '{item.Answer}': {ph}");
                        }
                        else if (Regex.IsMatch(phDigits, $@"(?<!\d){Regex.Escape(ansNorm)}(?!\d)") &&
                                 ph.Contains("مثلاً", StringComparison.Ordinal))
                        {
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} (number) example placeholder matches answer '{item.Answer}': {ph}");
                        }
                    }
                }
            }
        }

        foreach (var lesson in pack.Lessons)
        {
            foreach (var act in lesson.Activities)
            {
                if (act.Kind != "fill-blank" || string.IsNullOrWhiteSpace(act.Placeholder)) continue;
                var phNorm = Normalize(act.Placeholder);
                var answers = new List<string>();
                if (!string.IsNullOrWhiteSpace(act.Solution)) answers.Add(act.Solution);
                if (act.AcceptedAnswers is { Length: > 0 }) answers.AddRange(act.AcceptedAnswers);
                foreach (var ans in answers)
                {
                    var ansNorm = Normalize(ans);
                    if (ansNorm.Length >= 2 && (phNorm == ansNorm || ContainsWholeToken(phNorm, ansNorm)))
                    {
                        failures.Add($"Activity {lesson.Id}/{act.Id} (fill-blank) placeholder leaks answer '{ans}': {act.Placeholder}");
                        break;
                    }
                }
            }
        }

        Assert.True(failures.Count == 0, $"Placeholder leak failures ({failures.Count}):\n" + string.Join("\n", failures.Take(30)));
    }

    [Fact]
    public void NoPromptOrPlaceholderLeaksBugDiagnosisOrFixTokens()
    {
        var pack = Pack.Value;
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    var kind = item.EffectiveKind;
                    var prompt = item.Prompt ?? "";
                    var placeholder = item.Placeholder ?? "";

                    if (kind is "code-fix" or "code-blank" && !string.IsNullOrWhiteSpace(placeholder))
                    {
                        var codeTokens = new HashSet<string>(ExtractAsciiTokens(item.Code ?? ""), StringComparer.OrdinalIgnoreCase);
                        var answerDeltaTokens = ExtractAsciiTokens(item.Answer ?? "")
                            .Where(t => !codeTokens.Contains(t))
                            .ToHashSet(StringComparer.OrdinalIgnoreCase);
                        foreach (var tok in ExtractAsciiTokens(placeholder))
                        {
                            if (answerDeltaTokens.Contains(tok))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) placeholder leaks answer token '{tok}': {placeholder}");
                        }
                    }

                    if (kind is "text" or "code-blank" or "code-fix")
                    {
                        var answers = new List<string> { item.Answer ?? "" };
                        if (item.AcceptedAnswers is { Length: > 0 })
                            answers.AddRange(item.AcceptedAnswers);
                        foreach (Match m in EllipsisPrefixRegex().Matches(prompt))
                        {
                            var prefix = Normalize(m.Groups[1].Value);
                            if (prefix.Length >= 3 && answers.Any(a => Normalize(a).StartsWith(prefix, StringComparison.OrdinalIgnoreCase)))
                            {
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) prompt leaks prefix '{prefix}': {prompt}");
                                break;
                            }
                        }
                    }

                    if (kind is "code-fix" or "bug-line" or "code-blank" or "text")
                    {
                        if (DiagnosisSpoilerRegex().IsMatch(prompt) || DiagnosisSpoilerRegex().IsMatch(placeholder))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) contains diagnosis/fix spoiler.");
                    }
                }
            }
        }

        foreach (var lesson in pack.Lessons)
        {
            foreach (var act in lesson.Activities)
            {
                if (act.Kind is not ("repair" or "bug-line" or "fill-blank"))
                    continue;
                if (DiagnosisSpoilerRegex().IsMatch(act.Title ?? "") ||
                    DiagnosisSpoilerRegex().IsMatch(act.Prompt ?? "") ||
                    DiagnosisSpoilerRegex().IsMatch(act.Placeholder ?? ""))
                {
                    failures.Add($"Activity {lesson.Id}/{act.Id} ({act.Kind}) contains diagnosis/fix spoiler.");
                }
            }
        }

        Assert.True(failures.Count == 0, $"Diagnosis/fix leak failures ({failures.Count}):\n" + string.Join("\n", failures.Take(30)));
    }

    [Fact]
    public void NoPromptLeaksBugLineOrSpoilsChoicesOrUsesLegacyUiWording()
    {
        var pack = Pack.Value;
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    var kind = item.EffectiveKind;
                    var prompt = item.Prompt ?? "";

                    foreach (var phrase in LegacyUiPhrases)
                    {
                        if (prompt.Contains(phrase, StringComparison.Ordinal))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} contains legacy/spoiling phrase '{phrase}'.");
                    }

                    if (kind == "bug-line" && int.TryParse(NormalizeDigits(item.Answer), CultureInfo.InvariantCulture, out var lineNum))
                    {
                        var normPrompt = NormalizeDigits(prompt);
                        if (Regex.IsMatch(normPrompt, $@"(?:خط|سطر)\s*(?:شمارهٔ?\s*)?{lineNum}(?!\d)"))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} (bug-line) prompt leaks line {lineNum}: {prompt}");
                    }

                    if (kind == "code-blank")
                    {
                        var combined = $"{prompt}\n{item.Code ?? ""}";
                        if (!combined.Contains("___", StringComparison.Ordinal) && !combined.Contains("/*", StringComparison.Ordinal))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} (code-blank) has no visible blank marker.");
                    }

                    if (kind == "number" && item.Answer.Contains(',', StringComparison.Ordinal))
                    {
                        var combined = $"{prompt} {item.Placeholder ?? ""}";
                        if (!combined.Contains("کاما", StringComparison.Ordinal) && !combined.Contains("ویرگول", StringComparison.Ordinal) && !combined.Contains(",", StringComparison.Ordinal))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} (multi-number) does not clarify comma separation.");
                    }

                    if (ArabicIndicDigitRegex().IsMatch(prompt) ||
                        ArabicIndicDigitRegex().IsMatch(item.Feedback ?? "") ||
                        ArabicIndicDigitRegex().IsMatch(item.Placeholder ?? "") ||
                        (item.Options?.Any(o => ArabicIndicDigitRegex().IsMatch(o)) ?? false) ||
                        (item.OptionHints?.Any(h => ArabicIndicDigitRegex().IsMatch(h)) ?? false))
                        failures.Add($"Assessment {chapterId}:v{v}:q{q} uses Arabic-Indic digits.");

                    if (ColloquialStemRegex().IsMatch(prompt) ||
                        ColloquialStemRegex().IsMatch(item.Feedback ?? ""))
                        failures.Add($"Assessment {chapterId}:v{v}:q{q} uses colloquial verb stem.");

                    if (kind == "multi-choice")
                    {
                        if (SingularChoiceCueRegex().IsMatch(prompt) && !PluralChoiceCueRegex().IsMatch(prompt))
                            failures.Add($"Assessment {chapterId}:v{v}:q{q} (multi-choice) uses singular cue: {prompt}");
                    }
                }
            }
        }

        foreach (var lesson in pack.Lessons)
        {
            foreach (var act in lesson.Activities)
            {
                var prompt = act.Prompt ?? "";
                foreach (var phrase in LegacyUiPhrases)
                {
                    if (prompt.Contains(phrase, StringComparison.Ordinal))
                        failures.Add($"Activity {lesson.Id}/{act.Id} contains legacy/spoiling phrase '{phrase}'.");
                }

                if (TruncatedCoverageRegex().IsMatch(prompt))
                    failures.Add($"Activity {lesson.Id}/{act.Id} has truncated '· پوشش' line.");

                if (act.Kind == "choice" && act.Multiple)
                {
                    if (SingularChoiceCueRegex().IsMatch(prompt) && !PluralChoiceCueRegex().IsMatch(prompt))
                        failures.Add($"Activity {lesson.Id}/{act.Id} (multi choice) uses singular cue: {prompt}");
                }

                if (act.RubricCriteria is { Length: > 0 })
                {
                    foreach (var criterion in act.RubricCriteria)
                    {
                        if (BrokenRubricHeaders.Contains(criterion.Trim(), StringComparer.Ordinal))
                            failures.Add($"Activity {lesson.Id}/{act.Id} has broken rubric header '{criterion}'.");
                        if (criterion.Contains('…', StringComparison.Ordinal) || criterion.Trim().EndsWith("...", StringComparison.Ordinal))
                            failures.Add($"Activity {lesson.Id}/{act.Id} has truncated rubric criterion '{criterion}'.");
                    }
                }

                if (act.Id == "guided-argument")
                {
                    var joined = string.Join("\n", act.RubricCriteria ?? []);
                    if (!joined.Contains("ادعا", StringComparison.Ordinal) ||
                        !joined.Contains("شاهد", StringComparison.Ordinal) ||
                        !joined.Contains("دلیل", StringComparison.Ordinal))
                        failures.Add($"Activity {lesson.Id}/{act.Id} is missing Claim/Evidence/Reason rubric items.");
                }

                if (act.Kind == "explain" && IsBareYesNoPrompt(prompt))
                    failures.Add($"Activity {lesson.Id}/{act.Id} (explain) is a bare yes/no prompt: {prompt}");

                if (ArabicIndicDigitRegex().IsMatch(prompt) ||
                    ArabicIndicDigitRegex().IsMatch(act.Solution ?? "") ||
                    ArabicIndicDigitRegex().IsMatch(act.Explanation ?? "") ||
                    ArabicIndicDigitRegex().IsMatch(act.Hint ?? "") ||
                    act.Options.Any(o => ArabicIndicDigitRegex().IsMatch(o)) ||
                    act.OptionHints.Any(h => ArabicIndicDigitRegex().IsMatch(h)))
                    failures.Add($"Activity {lesson.Id}/{act.Id} uses Arabic-Indic digits.");

                if (ColloquialStemRegex().IsMatch(prompt) ||
                    ColloquialStemRegex().IsMatch(act.Solution ?? "") ||
                    ColloquialStemRegex().IsMatch(act.Explanation ?? "") ||
                    ColloquialStemRegex().IsMatch(act.Hint ?? "") ||
                    (act.RubricCriteria?.Any(c => ColloquialStemRegex().IsMatch(c)) ?? false))
                    failures.Add($"Activity {lesson.Id}/{act.Id} uses colloquial verb stem.");
            }

            if (ColloquialStemRegex().IsMatch(lesson.Summary ?? ""))
                failures.Add($"Lesson {lesson.Id} summary uses colloquial verb stem.");
            foreach (var session in lesson.Sessions)
            {
                if (ColloquialStemRegex().IsMatch(session.Text ?? "") ||
                    ColloquialStemRegex().IsMatch(session.Goal ?? "") ||
                    ColloquialStemRegex().IsMatch(session.CommonMistake ?? ""))
                    failures.Add($"Lesson {lesson.Id} session '{session.Title}' uses colloquial verb stem.");
            }
        }

        var lessonOrder = pack.Lessons.Select((l, idx) => (l.Id, idx)).ToDictionary(x => x.Id, x => x.idx, StringComparer.Ordinal);
        foreach (var lesson in pack.Lessons)
        {
            for (var s = 0; s < lesson.Sessions.Length; s++)
            {
                var practice = lesson.Sessions[s].Practice;
                if (practice is null) continue;
                var prompt = practice.Prompt ?? "";

                foreach (var phrase in LegacyUiPhrases)
                {
                    if (prompt.Contains(phrase, StringComparison.Ordinal))
                        failures.Add($"Practice {lesson.Id}#{s} contains legacy/spoiling phrase '{phrase}'.");
                }

                if (IsBareYesNoPrompt(prompt))
                    failures.Add($"Practice {lesson.Id}#{s} is a bare yes/no prompt: {prompt}");

                foreach (Match m in LessonIdRegex().Matches(prompt))
                {
                    if (lessonOrder.TryGetValue(m.Value, out var refIdx) && refIdx > lessonOrder[lesson.Id])
                        failures.Add($"Practice {lesson.Id}#{s} has forward reference to future lesson {m.Value}.");
                }
            }
        }

        Assert.True(failures.Count == 0, $"Prompt quality failures ({failures.Count}):\n" + string.Join("\n", failures.Take(30)));
    }

    [Fact]
    public void AllCodeFixAssessmentsGradeCanonicalAndAcceptedAnswersCleanly()
    {
        var pack = Pack.Value;
        var subjectByChapter = pack.Lessons.ToDictionary(l => l.Id, l => l.Subject, StringComparer.Ordinal);
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            var subject = subjectByChapter[chapterId];
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    if (item.EffectiveKind != "code-fix") continue;

                    if (!AssessmentGrader.Matches(item, item.Answer, subject))
                        failures.Add($"CodeFix {chapterId}:v{v}:q{q} does not match its own canonical answer.");

                    foreach (var alt in item.AcceptedAnswers ?? [])
                    {
                        if (!AssessmentGrader.Matches(item, alt, subject))
                            failures.Add($"CodeFix {chapterId}:v{v}:q{q} does not match accepted alternative.");
                    }
                }
            }
        }

        Assert.True(failures.Count == 0, $"CodeFix grading failures ({failures.Count}):\n" + string.Join("\n", failures.Take(20)));
    }

    [Fact]
    public void CurriculumInventoryCoversAllPureCoreLearningItems()
    {
        var pack = Pack.Value;
        var assessments = pack.StudyAssessments.Values.Sum(v => v.Sum(q => q.Length));
        var sessions = pack.Lessons.Sum(l => l.Sessions.Length);
        var interviews = pack.Lessons.Sum(l => l.JobReady?.AllInterviews.Count ?? 0);
        var placements = pack.Courses.Sum(c => c.PlacementQuestions?.Length ?? 0);

        Assert.Equal(2, pack.Courses.Count);
        Assert.Equal(50, pack.Lessons.Count);
        Assert.Equal(119, sessions);
        Assert.Equal(130, interviews);
        Assert.Equal(24, placements);
        Assert.Equal(500, assessments);
    }

    [Fact]
    public void DefaultCourseAndChapterOrderIsPedagogicallyAndTopologicallyValid()
    {
        var pack = Pack.Value;
        string[] expectedCourseOrder =
        [
            Lesson.CSharpCoreSubject,
            Lesson.RestApiCoreSubject
        ];

        Assert.Equal(expectedCourseOrder, pack.Courses.Select(c => c.Id).ToArray());

        var lessonCourseBlocks = new List<string>();
        foreach (var lesson in pack.Lessons)
        {
            if (lessonCourseBlocks.Count == 0 || lessonCourseBlocks[^1] != lesson.Subject)
                lessonCourseBlocks.Add(lesson.Subject);
        }
        Assert.Equal(expectedCourseOrder, lessonCourseBlocks.ToArray());

        var globalPosition = pack.Lessons
            .Select((l, index) => (l.Id, index))
            .ToDictionary(x => x.Id, x => x.index, StringComparer.Ordinal);
        for (var i = 0; i < pack.Lessons.Count; i++)
        {
            var lesson = pack.Lessons[i];
            foreach (var prereq in lesson.Prerequisites ?? [])
            {
                Assert.True(globalPosition.TryGetValue(prereq, out var prereqIndex), $"Missing prerequisite '{prereq}' on '{lesson.Id}'.");
                Assert.True(prereqIndex < i, $"Lesson '{lesson.Id}' (pos {i}) appears before prerequisite '{prereq}' (pos {prereqIndex}).");
            }
        }

        var expectedCapstones = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            [Lesson.CSharpCoreSubject] = "CSJ24",
            [Lesson.RestApiCoreSubject] = "RAJ24",
        };

        foreach (var courseId in expectedCourseOrder)
        {
            var courseLessons = pack.Lessons.Where(l => l.Subject == courseId).ToList();
            var phases = courseLessons.Select(l => l.Phase).ToList();
            Assert.Equal(phases.Order().ToList(), phases);
            Assert.Equal(expectedCapstones[courseId], courseLessons[^1].Id);
        }
    }

    [Fact]
    public void AllChoiceQuestionsAndActivitiesWithOptionsProvideNonEmptyOptionHints()
    {
        var pack = Pack.Value;
        foreach (var (lessonId, variants) in pack.StudyAssessments)
        {
            foreach (var variant in variants)
            {
                foreach (var q in variant)
                {
                    if (q.Options is not { Length: > 0 } opts || q.EffectiveKind is not ("choice" or "multi-choice"))
                        continue;

                    Assert.NotNull(q.OptionHints);
                    Assert.Equal(opts.Length, q.OptionHints!.Length);
                    var correct = q.Answer.Split(',').ToHashSet(StringComparer.Ordinal);
                    for (var i = 0; i < opts.Length; i++)
                    {
                        if (!correct.Contains(i.ToString(CultureInfo.InvariantCulture)))
                            Assert.False(string.IsNullOrWhiteSpace(q.OptionHints[i]), $"Missing OptionHint in {lessonId}: {q.Skill}");
                    }
                }
            }
        }
    }

    [Fact]
    public void AllSessionsProvideIndependentPractice()
    {
        var pack = Pack.Value;
        foreach (var lesson in pack.Lessons)
        {
            foreach (var session in lesson.Sessions)
            {
                Assert.NotNull(session.Practice);
                Assert.False(string.IsNullOrWhiteSpace(session.Practice!.Prompt), $"Missing Practice.Prompt in {lesson.Id}/{session.Title}");
                Assert.False(string.IsNullOrWhiteSpace(session.Practice.Criteria), $"Missing Practice.Criteria in {lesson.Id}/{session.Title}");
            }
        }
    }

    [Fact]
    public void EveryChapterHasCodeAssessmentAndOverallCodeRatioMeetsBaseline()
    {
        var pack = Pack.Value;
        var codeKinds = new HashSet<string>(StringComparer.Ordinal) { "code-blank", "code-fix", "bug-line" };
        var total = 0;
        var codeCount = 0;

        foreach (var (lessonId, variants) in pack.StudyAssessments)
        {
            var hasCodeInChapter = false;
            foreach (var q in variants.SelectMany(v => v))
            {
                total++;
                if (codeKinds.Contains(q.EffectiveKind))
                {
                    codeCount++;
                    hasCodeInChapter = true;
                }
            }
            Assert.True(hasCodeInChapter, $"Chapter '{lessonId}' has zero code-based assessment questions.");
        }

        Assert.True((double)codeCount / total >= 0.25, $"Code question ratio {codeCount}/{total} dropped below 25%.");
    }

    [Fact]
    public void CriticalCoreAssessmentsGradeAccurately()
    {
        var pack = Pack.Value;

        Assert.True(AssessmentGrader.Matches(pack.StudyAssessments["CSJ01"][0][0], pack.StudyAssessments["CSJ01"][0][0].Answer, Lesson.CSharpCoreSubject));
        Assert.True(AssessmentGrader.Matches(pack.StudyAssessments["RAJ02"][0][1], "Idempotency-Key", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(pack.StudyAssessments["RAJ10"][0][1], "If-Match", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(pack.StudyAssessments["RAJ12"][2][1], "Sunset", Lesson.RestApiCoreSubject));
        Assert.True(AssessmentGrader.Matches(pack.StudyAssessments["RAJ01"][0][1], "get /api/tickets/90", Lesson.RestApiCoreSubject));
    }

    static readonly HashSet<string> AsciiNoiseTokens = new(StringComparer.OrdinalIgnoreCase)
    {
        "the", "and", "for", "with", "into", "from", "that", "this", "true", "false",
        "var", "int", "new", "get", "set", "out", "ref", "in", "to", "of", "on", "at",
        "by", "as", "is", "or", "not"
    };

    [Fact]
    public void NoSkillOrActivityTitleLeaksExpectedAnswers()
    {
        var pack = Pack.Value;
        var failures = new List<string>();

        foreach (var (chapterId, variants) in pack.StudyAssessments)
        {
            for (var v = 0; v < variants.Length; v++)
            {
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    var skillNorm = Normalize(item.Skill ?? "");
                    if (string.IsNullOrEmpty(skillNorm)) continue;

                    var kind = item.EffectiveKind;
                    var promptNorm = Normalize(item.Prompt ?? "");
                    var promptAndCodeNorm = Normalize($"{item.Prompt ?? ""}\n{item.Code ?? ""}");

                    if (kind is "text" or "code-blank" or "code-fix")
                    {
                        var answers = new List<string> { item.Answer };
                        if (item.AcceptedAnswers is { Length: > 0 })
                            answers.AddRange(item.AcceptedAnswers);

                        foreach (var ans in answers)
                        {
                            var ansNorm = Normalize(ans);
                            if (ansNorm.Length >= 3 &&
                                (skillNorm.Equals(ansNorm, StringComparison.OrdinalIgnoreCase) || ContainsWholeToken(skillNorm, ansNorm)))
                            {
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) Skill '{item.Skill}' leaks answer '{ans}'.");
                                break;
                            }
                        }
                    }
                    else if (kind == "choice" && item.Options is { Length: > 0 })
                    {
                        var correctIdx = int.TryParse(item.Answer, NumberStyles.Integer, CultureInfo.InvariantCulture, out var parsedIdx)
                            ? parsedIdx
                            : -1;
                        var correctOpt = correctIdx >= 0 && correctIdx < item.Options.Length
                            ? item.Options[correctIdx]
                            : item.Answer;
                        var cleanCorrect = Normalize(correctOpt).Replace("`", "", StringComparison.Ordinal).Trim();
                        if (cleanCorrect.Length >= 4 && ContainsWholeToken(skillNorm, cleanCorrect))
                        {
                            var matchesDistractor = false;
                            for (var i = 0; i < item.Options.Length; i++)
                            {
                                if (i == correctIdx) continue;
                                var cleanDist = Normalize(item.Options[i]).Replace("`", "", StringComparison.Ordinal).Trim();
                                if (cleanDist.Length >= 3 && ContainsWholeToken(skillNorm, cleanDist))
                                {
                                    matchesDistractor = true;
                                    break;
                                }
                            }

                            if (!matchesDistractor)
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} (choice) Skill '{item.Skill}' uniquely matches correct option '{correctOpt}'.");
                        }
                    }

                    foreach (var tok in ExtractAsciiTokens(item.Skill ?? ""))
                    {
                        if (kind == "choice" && item.Options is { Length: > 0 })
                        {
                            if (ContainsWholeToken(promptAndCodeNorm, tok)) continue;
                            var correctIndices = ParseCorrectIndices(item.Options, [item.Answer ?? ""]);
                            if (MatchesOnlyCorrectOptions(item.Options, correctIndices, tok))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} (choice) Skill '{item.Skill}' leaks ASCII token '{tok}' into correct option.");
                        }
                        else if (kind == "multi-choice" && item.Options is { Length: > 0 })
                        {
                            if (ContainsWholeToken(promptAndCodeNorm, tok)) continue;
                            var rawAnswers = (item.Answer ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
                            var correctIndices = ParseCorrectIndices(item.Options, rawAnswers);
                            if (MatchesOnlyCorrectOptions(item.Options, correctIndices, tok))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} (multi-choice) Skill '{item.Skill}' leaks ASCII token '{tok}' into correct option(s).");
                        }
                        else if (kind is "code-fix" or "code-blank" or "text")
                        {
                            if (ContainsWholeToken(promptAndCodeNorm, tok)) continue;
                            var answers = new List<string> { item.Answer ?? "" };
                            if (item.AcceptedAnswers is { Length: > 0 })
                                answers.AddRange(item.AcceptedAnswers);
                            if (answers.Any(a => ContainsWholeToken(Normalize(a), tok)))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} ({kind}) Skill '{item.Skill}' leaks ASCII token '{tok}' into answer.");
                        }
                        else if (kind == "bug-line" && !string.IsNullOrWhiteSpace(item.Code))
                        {
                            if (ContainsWholeToken(promptNorm, tok)) continue;
                            if (LeaksUniqueBugLine(item.Code, item.Answer, tok))
                                failures.Add($"Assessment {chapterId}:v{v}:q{q} (bug-line) Skill '{item.Skill}' leaks ASCII token '{tok}' uniquely on buggy line.");
                        }
                    }
                }
            }
        }

        foreach (var lesson in pack.Lessons)
        {
            foreach (var act in lesson.Activities)
            {
                if (string.IsNullOrWhiteSpace(act.Title))
                    continue;

                var titleNorm = Normalize(act.Title);
                var actPromptNorm = Normalize(act.Prompt ?? "");
                var answers = new List<string>();
                if (!string.IsNullOrWhiteSpace(act.Solution)) answers.Add(act.Solution);
                if (act.Answers is { Length: > 0 }) answers.AddRange(act.Answers);
                if (act.AcceptedAnswers is { Length: > 0 }) answers.AddRange(act.AcceptedAnswers);

                if (act.Kind is "fill-blank" or "bug-line")
                {
                    foreach (var ans in answers)
                    {
                        var ansNorm = Normalize(ans);
                        if (ansNorm.Length >= 3 &&
                            (titleNorm.Equals(ansNorm, StringComparison.OrdinalIgnoreCase) || ContainsWholeToken(titleNorm, ansNorm)))
                        {
                            failures.Add($"Activity {lesson.Id}/{act.Id} ({act.Kind}) Title '{act.Title}' leaks answer '{ans}'.");
                            break;
                        }
                    }
                }

                if (act.Kind is not ("fill-blank" or "bug-line" or "choice"))
                    continue;

                foreach (var tok in ExtractAsciiTokens(act.Title))
                {
                    if (ContainsWholeToken(actPromptNorm, tok)) continue;

                    if (act.Kind == "fill-blank")
                    {
                        if (answers.Any(a => ContainsWholeToken(Normalize(a), tok)))
                            failures.Add($"Activity {lesson.Id}/{act.Id} (fill-blank) Title '{act.Title}' leaks ASCII token '{tok}' into answer.");
                    }
                    else if (act.Kind == "bug-line" && !string.IsNullOrWhiteSpace(act.Code))
                    {
                        if (LeaksUniqueBugLine(act.Code, act.Solution, tok))
                            failures.Add($"Activity {lesson.Id}/{act.Id} (bug-line) Title '{act.Title}' leaks ASCII token '{tok}' uniquely on buggy line.");
                    }
                    else if (act.Kind == "choice" && act.Options is { Length: > 0 })
                    {
                        var rawSelections = act.Answers is { Length: > 0 }
                            ? act.Answers
                            : (string.IsNullOrWhiteSpace(act.Solution) ? [] : new[] { act.Solution });
                        var correctIndices = ParseCorrectIndices(act.Options, rawSelections);
                        if (MatchesOnlyCorrectOptions(act.Options, correctIndices, tok))
                            failures.Add($"Activity {lesson.Id}/{act.Id} (choice) Title '{act.Title}' leaks ASCII token '{tok}' into correct option.");
                    }
                }
            }
        }

        Assert.True(failures.Count == 0, $"Skill/Title leak failures ({failures.Count}):\n" + string.Join("\n", failures.Take(30)));
    }

    static IReadOnlyList<string> ExtractAsciiTokens(string text)
    {
        var result = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (Match match in AsciiTokenRegex().Matches(text))
        {
            if (!AsciiNoiseTokens.Contains(match.Value))
                result.Add(match.Value);
        }
        return [.. result];
    }

    static HashSet<int> ParseCorrectIndices(string[] options, IEnumerable<string> rawAnswers)
    {
        var indices = new HashSet<int>();
        foreach (var raw in rawAnswers)
        {
            var trimmed = (raw ?? "").Trim();
            if (int.TryParse(trimmed, NumberStyles.Integer, CultureInfo.InvariantCulture, out var idx) &&
                idx >= 0 && idx < options.Length)
            {
                indices.Add(idx);
                continue;
            }
            for (var i = 0; i < options.Length; i++)
            {
                if (Normalize(options[i]).Equals(Normalize(trimmed), StringComparison.OrdinalIgnoreCase))
                    indices.Add(i);
            }
        }
        return indices;
    }

    static bool MatchesOnlyCorrectOptions(string[] options, HashSet<int> correctIndices, string token)
    {
        if (correctIndices.Count == 0) return false;
        var correctHit = false;
        var distractorHit = false;
        for (var i = 0; i < options.Length; i++)
        {
            if (!ContainsWholeToken(Normalize(options[i]), token)) continue;
            if (correctIndices.Contains(i)) correctHit = true;
            else distractorHit = true;
        }
        return correctHit && !distractorHit;
    }

    static bool LeaksUniqueBugLine(string code, string? rawBugLine, string token)
    {
        if (!int.TryParse((rawBugLine ?? "").Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var bugLine))
            return false;
        var lines = code.Replace("\r\n", "\n", StringComparison.Ordinal).Split('\n');
        if (bugLine < 1 || bugLine > lines.Length) return false;
        if (!ContainsWholeToken(Normalize(lines[bugLine - 1]), token)) return false;
        for (var i = 0; i < lines.Length; i++)
        {
            if (i + 1 != bugLine && ContainsWholeToken(Normalize(lines[i]), token))
                return false;
        }
        return true;
    }

    static bool IsBareYesNoPrompt(string prompt)
    {
        if (!prompt.Contains("آیا", StringComparison.Ordinal)) return false;
        return !ReasonOrDetailRegex().IsMatch(prompt);
    }

    static string Normalize(string text)
    {
        return Regex.Replace(NormalizeDigits(text).Trim(), @"\s+", " ");
    }

    static string NormalizeDigits(string text)
    {
        return text
            .Replace('۰', '0').Replace('۱', '1').Replace('۲', '2').Replace('۳', '3').Replace('۴', '4')
            .Replace('۵', '5').Replace('۶', '6').Replace('۷', '7').Replace('۸', '8').Replace('۹', '9')
            .Replace('،', ',');
    }

    static bool ContainsWholeToken(string haystack, string needle)
    {
        if (needle.Length < 3) return false;
        var idx = haystack.IndexOf(needle, StringComparison.OrdinalIgnoreCase);
        while (idx >= 0)
        {
            var leftOk = idx == 0 || !IsWordChar(haystack[idx - 1]);
            var rightIdx = idx + needle.Length;
            var rightOk = rightIdx == haystack.Length || !IsWordChar(haystack[rightIdx]);
            if (leftOk && rightOk) return true;
            idx = haystack.IndexOf(needle, idx + 1, StringComparison.OrdinalIgnoreCase);
        }
        return false;
    }

    static bool IsWordChar(char c) => char.IsLetterOrDigit(c) || c == '_';

    [GeneratedRegex(@"([A-Za-z_][A-Za-z0-9_.<>]*)\s*(?:\.\.\.|…)")]
    private static partial Regex EllipsisPrefixRegex();

    [GeneratedRegex(@"(?:یک گزینه|یک ورودی|یک مورد|فقط یک )")]
    private static partial Regex SingularChoiceCueRegex();

    [GeneratedRegex(@"(?:همهٔ|تمام|گزینه‌های درست|موارد درست|مواردی|هر دو|چند )")]
    private static partial Regex PluralChoiceCueRegex();

    [GeneratedRegex(@"(?:چرا|دلیل|توضیح|تفاوت|چه |کدام|چگونه|مثال|مورد نقض|ورودی نقض|ایراد|نام قید|نوع خطا|مقایسه|شمارش|بگو |در پاسخ،|اگر واقعاً|بنویس)")]
    private static partial Regex ReasonOrDetailRegex();

    [GeneratedRegex(@"\b(?:CSJ\d{2}|RAJ\d{2}|R\d{3}|GIT\d{2}|API\d{3}|SQL\d{3}|PG\d{2}|TSQL\d{2}|EF\d{2}|DAP\d{2}|AUTH\d{2}|DOC\d{2}|TST\d{2}|ARC\d{2})\b")]
    private static partial Regex LessonIdRegex();

    [GeneratedRegex(@"·\s*پوشش\s*(?:\r?\n|$)")]
    private static partial Regex TruncatedCoverageRegex();

    [GeneratedRegex(@"[\u0660-\u0669]")]
    private static partial Regex ArabicIndicDigitRegex();

    [GeneratedRegex(@"\([^)]*`[^)]*`،")]
    private static partial Regex UnclosedParenBeforeCommaRegex();

    [GeneratedRegex(@"(?<![\u0622-\u06CC])(?:خوندن|موندن|برگردوندن|جدان)(?=[\s.،؛:!؟»\r\n]|$)")]
    private static partial Regex ColloquialStemRegex();

    [GeneratedRegex(@"[A-Za-z_][A-Za-z0-9_]{2,}")]
    private static partial Regex AsciiTokenRegex();

    [GeneratedRegex(@"(?:سمی‌کالن پایانی ندارد|نوع گیومه|نتیجهٔ\s*Replace\s*را دور می‌ریزد|با\s+افزودن\s+`[^`]+`|مخفف\s+Search Argument-able|با پیشوند\s+TRY|نیاز به\s+`GO`\s+یا\s+`EXEC`|به دلیل نیاز خاص\s+`THROW`|در نوشتن نام کامل خطا دارد|آکولاد بسته)")]
    private static partial Regex DiagnosisSpoilerRegex();
}
