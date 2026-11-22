using System.Text.Json;
using System.Text.RegularExpressions;
using ILearn.Application.Learning;

namespace ILearn.Tests;

public class CSharpV2Tests
{
    static string Root => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../"));
    static List<Lesson> Lessons => JsonSerializer.Deserialize<List<Lesson>>(CurriculumFixture.Read("csharp-v2.json"))!;
    static Activity Puzzle(string id) => Lessons.Single(l=>l.Id==id).Activities.Single(a=>a.Puzzle is not null);
    static string[] Strings(IEnumerable<int> values)=>values.Select(i=>i.ToString()).ToArray();

    [Fact]
    public void EveryUnitMatchesTheRoadmapAndHasItsTeachingAndIndependentPractice()
    {
        var lessons=Lessons;
        Assert.Equal(Enumerable.Range(1,123).Select(i=>$"R{i:000}"),lessons.Select(l=>l.Id));
        Assert.Equal(Enumerable.Range(1,11),lessons.Select(l=>l.Phase).Distinct());
        var rows=Regex.Matches(File.ReadAllText(Path.Combine(Root,"csharp-mastery-roadmap.md")),@"(?m)^\| (R\d{3}) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|\r?$").Take(123).ToArray();
        Assert.Equal(123,rows.Length);
        foreach(var (lesson,row) in lessons.Zip(rows))
        {
            Assert.Equal(row.Groups[1].Value,lesson.Id);Assert.Equal(row.Groups[2].Value,lesson.Title);
            Assert.Equal(row.Groups[4].Value.Replace("`",""),lesson.Topics);Assert.Equal(row.Groups[5].Value,lesson.Objective);
            Assert.Equal(Regex.Matches(row.Groups[3].Value,@"R\d{3}").Select(m=>m.Value),lesson.Prerequisites);
            Assert.All(lesson.Prerequisites,id=>Assert.True(string.CompareOrdinal(id,lesson.Id)<0));
            Assert.True(lesson.Summary.Length>200,lesson.Id);Assert.NotEmpty(lesson.Example);Assert.NotEmpty(lesson.ExampleOutput);
            Assert.True(lesson.Activities.Count(a=>!a.IsAi)>=3,lesson.Id);
            Assert.Equal(lesson.Activities.Count,lesson.Activities.Select(a=>a.Id).Distinct().Count());
            Assert.Contains(lesson.Activities,a=>a.Kind=="workshop");
            foreach(var a in lesson.Activities)
            {
                Assert.NotEmpty(a.Prompt);Assert.NotEmpty(a.Solution);Assert.NotEmpty(a.Explanation);Assert.NotEmpty(a.Hint);
                foreach(var file in a.ReferenceFiles){Assert.False(Path.IsPathRooted(file.Key));Assert.DoesNotContain("..",file.Key.Split('/'));Assert.NotEmpty(file.Value);}
                if(a.Puzzle is not null)Puzzles.Validate(a);
                else if(!a.IsAi && a.Kind!="mission")Assert.NotEmpty(a.Answers);
                if(a.Kind=="workshop"){Assert.NotEmpty(a.SolutionCode);Assert.Equal("code",a.AnswerFormat);}
            }
        }
        Assert.Equal(Puzzles.Kinds.Order(),lessons.SelectMany(l=>l.Activities).Where(a=>a.Puzzle is not null).Select(a=>a.Kind).Distinct().Order());
        Assert.Equal(25,lessons.SelectMany(l=>l.Activities).Select(a=>a.Kind).Distinct().Count());
    }

    [Fact]
    public void EveryActivityCanBeCompletedReplayedAndRoundTrippedWithoutAwardingOldWorkToNewUnits()
    {
        var lessons=Lessons;var progress=new Progress();
        progress.Entries["csharp/S08/assessment"]=new Entry {Complete=true};
        Assert.False(progress.HasStarted("R028"));
        foreach(var lesson in lessons)
        {
            LearningService.Start(progress,lesson.Id);
            foreach(var activity in lesson.Activities)
            {
                var entry=Solve(activity);progress.Entries[$"csharp/{lesson.Id}/{activity.Id}"]=entry;
                if(activity.IsAi)LearningService.Complete(entry);
                else
                {
                    LearningService.Check(activity,entry,entry.Answers,activity.Clues.Length);
                    LearningService.Check(activity,entry,entry.Answers,activity.Clues.Length);
                }
                Assert.True(entry.Complete,lesson.Id+"/"+activity.Id+": "+entry.Feedback);Assert.False(entry.NeedsReview);
                var restored=JsonSerializer.Deserialize<Entry>(JsonSerializer.Serialize(entry))!;
                if(activity.Puzzle is not null)Assert.True(Puzzles.Check(activity,restored.GameState,restored.Answers),lesson.Id);
            }
        }
        var expected=lessons.Sum(l=>l.Activities.Sum(a=>a.Xp));
        Assert.Equal(expected,LearningService.Xp(lessons,progress));
        var legacy=new Lesson {Id="S08",Activities=[new Activity{Id="assessment"}]};
        Assert.Equal(expected+10,LearningService.Xp(lessons.Append(legacy),progress));
        Assert.Equal(expected,LearningService.Xp(lessons,JsonSerializer.Deserialize<Progress>(JsonSerializer.Serialize(progress))!));
    }

    [Fact]
    public void UnsolvedAndCorruptPuzzleStatesNeverComplete()
    {
        foreach(var a in Lessons.SelectMany(l=>l.Activities).Where(a=>a.Puzzle is not null))
        {
            Assert.False(Puzzles.Check(a,new(),[]),a.Title);
            Assert.False(Puzzles.Check(a,new(),["invalid"]),a.Title);
            Assert.False(Puzzles.Check(a,new(){History=[-1,9999]},["9999"]),a.Title);
        }
    }

    [Fact]
    public void CounterexamplesRequireAnObservedCurrentInputAndAcceptDifferentWitnesses()
    {
        var a=Puzzle("R004");var s=new MiniGameState();
        Assert.False(Puzzles.Check(a,s,["1"]));Assert.False(Puzzles.Try(a,s,["99"]));
        Assert.True(Puzzles.Try(a,s,["0"]));Assert.False(Puzzles.Check(a,s,["0"]));
        Assert.True(Puzzles.Try(a,s,["1"]));Assert.True(Puzzles.Check(a,s,["1"]));
        Assert.True(Puzzles.Try(a,s,["2"]));Assert.True(Puzzles.Check(a,s,["2"]));
        Assert.False(Puzzles.Try(a,s,["2"]));Assert.Equal(3,s.Trials.Count);
        s.Trials.Add([2]);Assert.False(Puzzles.Check(a,s,["2"]));
    }

    [Fact]
    public void RepairBudgetCountsChangedPositionsAndAcceptsEveryPassingConfiguration()
    {
        var a=new Activity {Kind="repair",Options=["old","fix","other fix"],Rows=["first","second"],Puzzle=new(){Initial=[0,0],Limit=1,Tests=["contract"],Cases=[new(){Input=[1,0],Passed=[true]},new(){Input=[2,0],Passed=[true]},new(){Input=[1,1],Passed=[true]}]}};
        Puzzles.Validate(a);Assert.Equal(1,Puzzles.RepairCost(a,["1","0"]));Assert.Equal(0,Puzzles.RepairCost(a,["0","0"]));
        var entry = new Entry();
        var first = new[] { "1", "0" };
        var second = new[] { "2", "0" };
        var overBudget = new[] { "1", "1" };
        Assert.True(Puzzles.Try(a, entry.GameState, first));
        Assert.True(Puzzles.Check(a, entry.GameState, first));
        LearningService.Check(a, entry, second, 0);
        Assert.False(entry.Complete);
        Assert.False(entry.NeedsReview);
        Assert.Contains("همین نسخه", entry.Feedback);

        Assert.True(Puzzles.Try(a, entry.GameState, overBudget));
        LearningService.Check(a, entry, overBudget, 0);
        Assert.False(entry.Complete);
        Assert.True(entry.NeedsReview);
        Assert.Contains("حداکثر 1 جایگاه", LearningService.CurrentFeedback(a, entry));

        Assert.True(Puzzles.Try(a, entry.GameState, second));
        LearningService.Check(a, entry, second, 0);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);
        Assert.False(Puzzles.Check(a, entry.GameState, ["1"]));
    }

    [Fact]
    public void SimulationRejectsInvalidActionsAndReplaysHistory()
    {
        var activity = Puzzle("R003");
        var state = new MiniGameState();
        Assert.False(Puzzles.Record(activity, state, -1));
        Assert.True(Puzzles.Record(activity, state, 2));
        Assert.False(Puzzles.Check(activity, state, []));
        Assert.All(Enumerable.Range(0, activity.Options.Length), move => Assert.False(Puzzles.Record(activity, state, move)));

        state.History.Clear();
        foreach (var move in new[] { 3, 1, 2, 0 })
            Assert.True(Puzzles.Record(activity, state, move));
        Assert.True(Puzzles.Check(activity, state, []));
        Assert.True(Puzzles.Check(activity, new() { History = [3, 0, 0, 2, 0] }, []));
        state.History.RemoveAt(3);
        Assert.False(Puzzles.Check(activity, state, []));
        state.History.Add(999);
        Assert.False(Puzzles.Check(activity, state, []));
    }

    [Fact]
    public void PipelineAcceptsDifferentOrdersAndRejectsInvalidRepeatedOrOverlongPaths()
    {
        var a=Puzzle("R063");
        Assert.True(Puzzles.Check(a,new(){History=[0,1]},[]));Assert.True(Puzzles.Check(a,new(){History=[1,0]},[]));
        Assert.False(Puzzles.Check(a,new(){History=[0,0,1]},[]));Assert.False(Puzzles.Check(a,new(){History=[2,0,1]},[]));
        Assert.False(Puzzles.Check(a,new(){History=[0,1,0,1]},[]));
    }

    [Fact]
    public void GroupsLockSolvedCardsAndIncompleteOrRepeatedTrialsSpendNoQuota()
    {
        var a=Puzzle("R005");var s=new MiniGameState();var first=a.Puzzle!.Groups[0];
        Assert.False(Puzzles.Try(a,s,Strings(first.Take(2))));Assert.Empty(s.Trials);
        Assert.True(Puzzles.Try(a,s,Strings(first)));Assert.False(Puzzles.Try(a,s,Strings(first.Reverse())));
        Assert.Equal(0,Puzzles.GroupErrors(a,s));Assert.False(Puzzles.Try(a,s,["0","0","0"]));
        Assert.True(Puzzles.Try(a,s,Strings(a.Puzzle.Groups[1])));Assert.True(Puzzles.Check(a,s,[]));
    }

    [Fact]
    public void SubmittingAGroupRoundInProgressDoesNotFlagThePlayerForReview()
    {
        var activity = Puzzle("R005");
        var entry = new Entry();
        var groups = activity.Puzzle!.Groups;
        var incorrect = groups[0].Take(2).Append(groups[1][0]).ToArray();

        Assert.True(Puzzles.Try(activity, entry.GameState, Strings(incorrect)));
        Assert.True(Puzzles.WasGroupTried(entry.GameState, incorrect.Reverse()));
        Assert.False(Puzzles.Try(activity, entry.GameState, Strings(incorrect.Reverse())));
        Assert.Equal(1, Puzzles.GroupErrors(activity, entry.GameState));
        Assert.True(Puzzles.Try(activity, entry.GameState, Strings(groups[0])));

        LearningService.Check(activity, entry, [], 0);
        Assert.False(entry.NeedsReview);
        Assert.False(entry.FeedbackError);
        Assert.False(entry.Complete);
        Assert.Contains("گروه‌های باقی‌مانده", entry.Feedback);

        Assert.True(Puzzles.Try(activity, entry.GameState, Strings(groups[1])));
        LearningService.Check(activity, entry, [], 0);
        Assert.True(entry.Complete);
    }

    [Fact]
    public void QuestionsKeepFinalGuessAvailableAtQuotaAndDoNotChargeRepeatedQuestions()
    {
        var a=Puzzle("R015");var s=new MiniGameState();
        Assert.True(Puzzles.Record(a,s,0));Assert.False(Puzzles.Record(a,s,0));Assert.True(Puzzles.Record(a,s,2));
        Assert.False(Puzzles.Record(a,s,1));Assert.Equal(2,s.History.Count);
        Assert.True(Puzzles.Check(a,s,["2"]));Assert.False(Puzzles.Check(a,s,["0"]));
    }

    [Fact]
    public void ContradictionRequiresMinimalDiscoveryAndValidRemoval()
    {
        var a=Puzzle("R029");var s=new MiniGameState();
        Assert.False(Puzzles.FindConflict(a,s,["0","1","2"]));Assert.False(Puzzles.FindConflict(a,s,["0","2"]));
        Assert.True(Puzzles.FindConflict(a,s,["1","0"]));Assert.False(Puzzles.Check(a,s,[]));
        s.Removed=0;Assert.True(Puzzles.Check(a,s,[]));s.Removed=1;Assert.True(Puzzles.Check(a,s,[]));s.Removed=2;Assert.False(Puzzles.Check(a,s,[]));
    }

    [Fact]
    public void ArgumentsRequireRelevantEvidenceAndAnalogiesRespectDirection()
    {
        var a=Puzzle("R028");Assert.True(Puzzles.Check(a,new(),["0","2","4"]));Assert.False(Puzzles.Check(a,new(),["0","2","5"]));
        a=Puzzle("R026");Assert.True(Puzzles.Check(a,new(),["0","2","3"]));Assert.False(Puzzles.Check(a,new(),["0","3","2"]));
    }

    [Fact]
    public void ArgumentGamesAcceptDifferentWitnessesAndExplainRejectedChains()
    {
        var restApi = JsonSerializer.Deserialize<List<Lesson>>(CurriculumFixture.Read("rest-api.json"))!;
        foreach (var lesson in Lessons.Concat(restApi))
        foreach (var activity in lesson.Activities.Where(activity => activity.Kind == "argument"))
        {
            var puzzle = activity.Puzzle!;
            var accepted = puzzle.Cases.Where(item => item.Success).ToArray();
            var rejected = puzzle.Cases.Where(item => !item.Success).ToArray();
            Assert.True(accepted.Select(item => item.Input[1]).Distinct().Count() >= 2, lesson.Id);
            Assert.True(rejected.Length >= 2, lesson.Id);
            var entry = new Entry { Answers = Strings(accepted[0].Input.Take(2)).ToList() };
            LearningService.Check(activity, entry, entry.Answers, 0);
            Assert.False(entry.NeedsReview);
            Assert.False(entry.Complete);
            foreach (var attempt in rejected)
            {
                Assert.False(string.IsNullOrWhiteSpace(attempt.Reason));
                entry.Answers = Strings(attempt.Input).ToList();
                LearningService.Check(activity, entry, entry.Answers, 0);
                var restored = JsonSerializer.Deserialize<Entry>(JsonSerializer.Serialize(entry))!;
                Assert.Equal("هنوز درست نیست. " + attempt.Reason, LearningService.CurrentFeedback(activity, restored));
                Assert.True(restored.NeedsReview);
                Assert.False(restored.Complete);
            }
            var progress = new Progress { Entries = { [lesson.ActivityKey(activity.Id)] = entry } };
            foreach (var attempt in accepted)
            {
                entry.Answers = Strings(attempt.Input).ToList();
                LearningService.Check(activity, entry, entry.Answers, 0);
                Assert.True(entry.Complete);
                Assert.False(entry.NeedsReview);
                Assert.Equal(10, LearningService.Xp([lesson], progress));
            }
        }
    }

    [Theory]
    [InlineData("R020", new[] { "0", "1", "2" }, new[] { "3", "2" }, new[] { "4", "2" })]
    [InlineData("R091", new[] { "0", "1", "2" }, new[] { "3", "1" }, new[] { "3", "4" })]
    public void BudgetScenariosAcceptAlternativePlansWithinTheLimit(string lesson, string[] original, string[] alternative, string[] overBudget)
    {
        var activity = Lessons.Single(item => item.Id == lesson).Activities.Single(item => item.Kind == "budget");
        Assert.True(MiniGames.Check(activity, new(), original));
        Assert.True(MiniGames.Check(activity, new(), alternative));
        Assert.False(MiniGames.Check(activity, new(), alternative.Take(1)));
        Assert.False(MiniGames.Check(activity, new(), overBudget));
    }

    [Fact]
    public void RepairTrialsKeepObservedVersionsWithoutCompletingTheGameOrAcceptingCorruptHistory()
    {
        var a=Puzzle("R002");var state=new MiniGameState();
        Assert.False(Puzzles.Try(a,state,[]));Assert.False(Puzzles.Try(a,state,["999"]));Assert.Empty(state.Trials);
        Assert.True(Puzzles.Try(a,state,["0"]));Assert.False(Puzzles.Try(a,state,["0"]));
        Assert.False(Puzzles.Check(a,state,["0"]));Assert.Single(state.Trials);
        Assert.True(Puzzles.Try(a,state,["1"]));Assert.Equal(2,state.Trials.Count);
        Assert.True(Puzzles.Check(a,state,["1"]));Assert.False(Puzzles.Check(a,new(),["1"]));
        var failed = new Entry { GameState = state };
        LearningService.Check(a, failed, ["0"], 0);
        Assert.False(failed.Complete);
        Assert.Contains("تست‌های ردشده", LearningService.CurrentFeedback(a, failed));
        var saved=JsonSerializer.Deserialize<MiniGameState>(JsonSerializer.Serialize(state))!;
        Assert.True(Puzzles.ValidState(a,saved));Assert.Equal([0],saved.Trials[0]);Assert.Equal([1],saved.Trials[1]);
        saved.Trials.Add([999]);Assert.False(Puzzles.ValidState(a,saved));Assert.False(Puzzles.Check(a,saved,["1"]));
        saved.Trials=[new[]{0},new[]{0}];Assert.False(Puzzles.ValidState(a,saved));
    }

    [Fact]
    public void ConstraintOrderAcceptsAllTopologicalOrdersAndRefusesCyclesAndDuplicates()
    {
        var beginner = Puzzle("R001");
        Assert.True(Puzzles.Check(beginner, new(), ["0", "1", "2", "3", "4"]));
        Assert.True(Puzzles.Check(beginner, new(), ["1", "0", "2", "3", "4"]));
        Assert.False(Puzzles.Check(beginner, new(), ["0", "2", "1", "3", "4"]));
        var a=Puzzle("R016");Assert.True(Puzzles.Check(a,new(),["0","1","2","3","4"]));Assert.True(Puzzles.Check(a,new(),["1","2","0","3","4"]));
        Assert.False(Puzzles.Check(a,new(),["0","1","2","4","3"]));Assert.False(Puzzles.Check(a,new(),["0","1","2","3","3"]));
        a.Puzzle!.Edges=[[0,1],[1,0]];Assert.Throws<InvalidDataException>(()=>Puzzles.Validate(a));
    }

    [Fact]
    public void ConstraintFeedbackCountsViolationsAfterSubmissionAndRejectsMissingCards()
    {
        var activity = Puzzle("R016");
        var entry = new Entry();
        LearningService.Check(activity, entry, ["0", "1", "2", "3", "3"], 0);
        Assert.Contains("دقیقاً یک بار", entry.Feedback);
        Assert.False(entry.NeedsReview);

        entry.Answers = ["0", "1", "2", "4", "3"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        var feedback = LearningService.CurrentFeedback(activity, entry);
        Assert.Contains("1 وابستگی", feedback);
        Assert.Contains($"«{activity.Options[3]}» را پیش از «{activity.Options[4]}»", feedback);
        entry.Feedback = "در این چینش 1 وابستگی رعایت نشده.";
        Assert.Equal(feedback, LearningService.CurrentFeedback(activity, entry));
        Assert.True(entry.NeedsReview);
        Assert.False(entry.Complete);

        LearningService.Check(activity, entry, ["1", "2", "0", "3", "4"], 0);
        Assert.True(entry.Complete);
        Assert.False(entry.NeedsReview);
    }

    [Fact]
    public void DominoNeedsRequiredCardsAndDoesNotAllowRepeatedCards()
    {
        var a=Puzzle("R047");a.Puzzle!.Edges=[..a.Puzzle.Edges,[0,3]];
        Assert.False(Puzzles.Check(a,new(){History=[3]},[]));Assert.True(Puzzles.Check(a,new(){History=[1,2,3]},[]));
        Assert.False(Puzzles.Check(a,new(){History=[1,1,2,3]},[]));Assert.False(Puzzles.Record(a,new(),3+99));
    }

    [Fact]
    public void SpectrumAcceptsRangeEndpointsAfterTrialAndEnforcesStepAndQuota()
    {
        var a=Puzzle("R010");
        a.Puzzle!.Low = 11;
        a.Puzzle.High = 13;
        foreach(int value in new[]{11,12,13}) {var s=new MiniGameState();Assert.True(Puzzles.Try(a,s,[value.ToString()]));Assert.True(Puzzles.Check(a,s,[value.ToString()]));}
        Assert.False(Puzzles.Check(a,new(),["12"]));var state=new MiniGameState();
        foreach(int value in new[]{0,1,2,3})Assert.True(Puzzles.Try(a,state,[value.ToString()]));
        Assert.False(Puzzles.Try(a,state,["12"]));Assert.False(Puzzles.Check(a,state,["12"]));
        a.Puzzle!.Step=2;Assert.False(Puzzles.Try(a,new(),["11"]));Assert.False(Puzzles.Try(a,new(),["99"]));
    }

    [Theory]
    [InlineData("12", false)]
    [InlineData("13", true)]
    [InlineData("14", false)]
    public void CountingReadsUntilTheEndMarkerRequiresTheExactCount(string value, bool correct)
    {
        var activity = Puzzle("R010");
        var state = new MiniGameState();

        Assert.True(Puzzles.Try(activity, state, [value]));
        Assert.Equal(correct, Puzzles.Check(activity, state, [value]));
    }

    [Fact]
    public void OldAndNewRoundStateSurvivesJsonWithoutLosingDraftOrCompletion()
    {
        var old=JsonSerializer.Deserialize<Entry>("""{"Draft":"old","Complete":true,"GameState":{"History":[0]}}""")!;
        Assert.Empty(old.GameState.Trials);Assert.Empty(old.GameState.PathUndo);Assert.Equal(-1,old.GameState.Found);
        old.GameState.Trials.Add([1]);old.GameState.Undo.Add(["2"]);old.GameState.PathUndo.Add([0,1]);old.GameState.Found=0;old.GameState.Removed=1;
        var restored=JsonSerializer.Deserialize<Entry>(JsonSerializer.Serialize(old))!;Assert.True(restored.Complete);Assert.Equal("old",restored.Draft);
        Assert.Equal(1,restored.GameState.Trials[0][0]);Assert.Equal("2",restored.GameState.Undo[0][0]);Assert.Equal(new[]{0,1},restored.GameState.PathUndo[0]);Assert.Equal(1,restored.GameState.Removed);
    }

    [Fact]
    public void SchemaContradictionNeedsAllThreeClaimsWithoutAnUnstatedAssumption()
    {
        var activity=Puzzle("R072");
        foreach(var pair in new[]{new[]{0,1},new[]{0,2},new[]{1,2}})
            Assert.False(Puzzles.FindConflict(activity,new(),Strings(pair)));
        foreach(var removal in Enumerable.Range(0,3))
        {
            var state=new MiniGameState();
            Assert.True(Puzzles.FindConflict(activity,state,["0","1","2"]));
            state.Removed=removal;
            Assert.True(Puzzles.Check(activity,state,[]));
        }
    }

    [Fact]
    public void QuestionRoundsRewardChoosingDiscriminatingClues()
    {
        foreach (var activity in Lessons.SelectMany(l => l.Activities).Where(a => a.Kind == "questions"))
        {
            var puzzle = activity.Puzzle!;
            Assert.InRange(puzzle.Questions.Length, puzzle.Limit + 1, 16);
            var fullRounds = QuestionSets(puzzle).Where(set => set.Length == puzzle.Limit).ToArray();
            Assert.NotEmpty(puzzle.QuestionAlternatives);
            var state = new MiniGameState();
            foreach (var target in puzzle.QuestionAlternatives.Keys.Order().Prepend(puzzle.Target))
            {
                Assert.Equal(target, Puzzles.QuestionTarget(puzzle, state));
                Assert.Contains(fullRounds, set => Puzzles.MatchingQuestionOptions(puzzle, set, target) == 1);
                Assert.Contains(fullRounds, set => Puzzles.MatchingQuestionOptions(puzzle, set, target) > 1);
                Assert.All(Enumerable.Range(0, puzzle.Questions.Length), clue =>
                    Assert.True(Puzzles.MatchingQuestionOptions(puzzle, [clue], target) > 1, activity.Title));
                state.QuestionTarget = Puzzles.NextQuestionTarget(puzzle, state);
            }
            Assert.Equal(puzzle.Target, Puzzles.QuestionTarget(puzzle, state));
        }
    }

    static IEnumerable<int[]> QuestionSets(Puzzle puzzle)
    {
        var indices = Enumerable.Range(0, puzzle.Questions.Length).ToArray();
        return Enumerable.Range(0, 1 << indices.Length)
            .Where(mask => System.Numerics.BitOperations.PopCount((uint)mask) <= puzzle.Limit)
            .Select(mask => indices.Where(clue => (mask & (1 << clue)) != 0).ToArray());
    }

    [Fact]
    public void CorrectGuessNeedsEnoughCluesToExcludeTheOtherCandidates()
    {
        var activity = Puzzle("R015");
        var state = new MiniGameState();
        var answer = new[] { activity.Puzzle!.Target.ToString() };
        Assert.Equal(4, Puzzles.MatchingQuestionOptions(activity.Puzzle, state.History));
        Assert.Null(Puzzles.ContradictingQuestion(activity.Puzzle, state.History, 1));
        Assert.False(Puzzles.Check(activity, state, answer));
        Assert.True(Puzzles.Record(activity, state, 0));
        Assert.True(Puzzles.Record(activity, state, 1));
        Assert.Equal(2, Puzzles.MatchingQuestionOptions(activity.Puzzle, state.History));
        Assert.False(Puzzles.Check(activity, state, answer));
        Assert.NotNull(Puzzles.Missing(activity, state, answer));
        state.History.Clear();
        Assert.True(Puzzles.Record(activity, state, 0));
        Assert.True(Puzzles.Record(activity, state, 2));
        Assert.Equal(1, Puzzles.MatchingQuestionOptions(activity.Puzzle, state.History));
        Assert.Equal(2, Puzzles.ContradictingQuestion(activity.Puzzle, state.History, 1));
        Assert.Null(Puzzles.ContradictingQuestion(activity.Puzzle, state.History, activity.Puzzle.Target));
        Assert.Null(Puzzles.ContradictingQuestion(activity.Puzzle, state.History, -1));
        Assert.True(Puzzles.Check(activity, state, answer));
    }

    [Fact]
    public void QuestionReplayGradesAndExplainsTheSavedTarget()
    {
        var activity = Puzzle("R015");
        var lesson = Lessons.Single(item => item.Id == "R015");
        var puzzle = activity.Puzzle!;
        var entry = JsonSerializer.Deserialize<Entry>("""{"Complete":true,"GameState":{"History":[]}}""")!;
        Assert.Equal(puzzle.Target, Puzzles.QuestionTarget(puzzle, entry.GameState));
        Assert.Same(activity, LearningService.ReferenceActivity(activity, entry));

        entry.GameState.QuestionTarget = Puzzles.NextQuestionTarget(puzzle, entry.GameState);
        Assert.True(Puzzles.Record(activity, entry.GameState, 2));
        entry = JsonSerializer.Deserialize<Entry>(JsonSerializer.Serialize(entry))!;
        Assert.Equal(3, entry.GameState.QuestionTarget);
        Assert.True(Puzzles.Record(activity, entry.GameState, 1));
        entry.Answers = ["2"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.Contains($"«{puzzle.Questions[2]}» «خیر» بود", LearningService.CurrentFeedback(activity, entry));
        Assert.True(entry.Complete);
        Assert.True(entry.NeedsReview);

        entry.Answers = ["3"];
        LearningService.Check(activity, entry, entry.Answers, 0);
        Assert.False(entry.NeedsReview);
        Assert.Equal("درست بود. " + puzzle.QuestionAlternatives[3], LearningService.CurrentFeedback(activity, entry));
        Assert.Contains(activity.Options[3], LearningService.ReferenceActivity(activity, entry).Solution);
        Assert.DoesNotContain(activity.Options[3], activity.Solution);
        var progress = new Progress { Entries = { [lesson.ActivityKey(activity.Id)] = entry } };
        Assert.Equal(activity.Xp, LearningService.Xp([lesson], progress));

        entry.GameState.QuestionTarget = 1;
        Assert.False(Puzzles.ValidState(activity, entry.GameState));
        Assert.False(Puzzles.Check(activity, entry.GameState, entry.Answers));
        Assert.NotNull(Puzzles.Missing(activity, entry.GameState, entry.Answers));
    }

    [Fact]
    public void LoopSimulationKeepsPartialSumsAndAcceptsBothWaysToReachTheTarget()
    {
        var activity = Puzzle("R008");
        var state = new MiniGameState();
        foreach (var move in new[] { 0, 0, 0, 0 })
            Assert.True(Puzzles.Record(activity, state, move));
        Assert.Equal("i = 5 · sum = 10", activity.Puzzle!.States[Puzzles.State(activity, state.History)]);
        Assert.False(Puzzles.Check(activity, state, []));
        Assert.False(Puzzles.Record(activity, state, 1));

        foreach (var route in new[] { new[] { 0, 1, 1, 0 }, new[] { 1, 0, 0, 1 } })
        {
            state = new MiniGameState();
            foreach (var move in route) Assert.True(Puzzles.Record(activity, state, move));
            Assert.True(Puzzles.Check(activity, state, []));
        }
    }

    [Theory]
    [InlineData("R041", new[] { 1 }, 2, new[] { 0 })]
    [InlineData("R041", new[] { 2 }, 3, new[] { 0 })]
    [InlineData("R090", new[] { 1 }, 3, new[] { 0, 1 })]
    [InlineData("R090", new[] { 1 }, 3, new[] { 2, 0 })]
    [InlineData("R102", new[] { 1 }, 4, new[] { 0, 0, 1 })]
    [InlineData("R102", new[] { 0, 1 }, 5, new[] { 0, 0, 1 })]
    public void SimulationsAllowPlausibleMistakesAndKeepSuccessfulRoutes(string lessonId, int[] mistake, int consequence, int[] solution)
    {
        var activity = Puzzle(lessonId);
        var state = new MiniGameState();
        foreach (var move in mistake) Assert.True(Puzzles.Record(activity, state, move));
        Assert.Equal(consequence, Puzzles.State(activity, state.History));
        Assert.False(Puzzles.Check(activity, state, []));

        state.History.Clear();
        foreach (var move in solution) Assert.True(Puzzles.Record(activity, state, move));
        Assert.True(Puzzles.Check(activity, state, []));
    }

    [Fact]
    public void NewConstraintRoundsAlwaysStartUnsolved()
    {
        foreach (var activity in Lessons.SelectMany(lesson => lesson.Activities).Where(activity => activity.Kind == "constraints"))
        {
            for (var i = 0; i < 10; i++)
            {
                var order = Puzzles.NewOrder(activity);
                Assert.Equal(Enumerable.Range(0, activity.Options.Length), order.Order());
                Assert.False(Puzzles.Check(activity, new(), order.Select(card => card.ToString())));
            }
        }
    }

    [Fact]
    public void EveryRepairSelectionHasOneDefinedTestResultAndChoiceLabelsAreDistinct()
    {
        foreach(var activity in Lessons.SelectMany(l=>l.Activities))
        {
            Assert.Equal(activity.Options.Length,activity.Options.Distinct().Count());
            if(activity.Kind!="repair")continue;
            Assert.Equal((int)Math.Pow(activity.Options.Length,activity.Rows.Length),activity.Puzzle!.Cases.Length);
            Assert.Equal(activity.Puzzle.Cases.Length,activity.Puzzle.Cases.Select(c=>string.Join(",",c.Input)).Distinct().Count());
        }
    }

    [Fact]
    public void AnalogyFeedbackExplainsTheRelationshipBeingTested()
    {
        var activity=Puzzle("R011");var entry=Solve(activity);
        LearningService.Check(activity,entry,entry.Answers,0);
        Assert.Contains("پارامتر",entry.Feedback);Assert.Contains("آرگومان",entry.Feedback);
        Assert.DoesNotContain("overload",entry.Feedback);
    }

    internal static Entry Solve(Activity a)
    {
        var entry=new Entry {Draft=a.SolutionCode.Length>0?a.SolutionCode:a.Solution,Answers=a.Answers.ToList()};var s=entry.GameState;
        if(a.Puzzle is { } p)
        {
            switch(a.Kind)
            {
                case "counterexample":entry.Answers=Strings(p.Cases.First(c=>c.Success).Input).ToList();Puzzles.Try(a,s,entry.Answers);break;
                case "repair":entry.Answers=Strings(p.Cases.First(c=>c.Passed.All(x=>x)&&Puzzles.RepairCost(a,Strings(c.Input))<=p.Limit).Input).ToList();Puzzles.Try(a,s,entry.Answers);break;
                case "simulation":case "pipeline":case "domino":
                    var queue=new Queue<List<int>>();queue.Enqueue([]);bool found=false;
                    while(queue.TryDequeue(out var path))
                    {
                        if(Puzzles.Check(a,new(){History=path},[])){s.History=path;found=true;break;}
                        if(path.Count>=p.Limit)continue;
                        for(int i=0;i<a.Options.Length;i++) {var candidate=new MiniGameState{History=path.ToList()};if(Puzzles.Record(a,candidate,i))queue.Enqueue(candidate.History);}
                    }
                    Assert.True(found,a.Title);break;
                case "groups":foreach(var group in p.Groups)Assert.True(Puzzles.Try(a,s,Strings(group)));entry.Answers=[];break;
                case "questions":
                    var evidence = QuestionSets(p).First(set => Puzzles.MatchingQuestionOptions(p, set) == 1);
                    foreach (var clue in evidence) Assert.True(Puzzles.Record(a, s, clue));
                    entry.Answers = [p.Target.ToString()];
                    break;
                case "contradiction":Puzzles.FindConflict(a,s,Strings(p.Cases[0].Input));s.Removed=p.Cases[0].Removals[0];entry.Answers=[];break;
                case "argument":case "analogy":entry.Answers=Strings(p.Cases.First(c=>c.Success).Input).ToList();break;
                case "constraints":
                    var order=new List<int>();while(order.Count<a.Options.Length)order.Add(Enumerable.Range(0,a.Options.Length).First(i=>!order.Contains(i)&&p.Edges.All(e=>e[1]!=i||order.Contains(e[0]))));entry.Answers=Strings(order).ToList();break;
                case "spectrum":int value=p.Min+(int)Math.Ceiling((p.Low-p.Min)/(double)p.Step)*p.Step;entry.Answers=[value.ToString()];Puzzles.Try(a,s,entry.Answers);break;
            }
        }
        if(a.Kind=="concept")MiniGames.Record(a,s,int.Parse(a.Answers[0]));
        if (a.Kind == "experiment")
        {
            var game = a.Game!;
            if (game.RulesRuledOut.Length == 0)
            {
                for (int i = 0; i < game.MinimumObservations; i++) Assert.True(MiniGames.Record(a, s, i));
            }
            else
            {
                Assert.InRange(game.Results.Length, 1, 16);
                s.History = Enumerable.Range(1, (1 << game.Results.Length) - 1)
                    .Select(mask => Enumerable.Range(0, game.Results.Length).Where(i => (mask & (1 << i)) != 0).ToList())
                    .First(history => history.Count <= game.Limit &&
                        MiniGames.HasExperimentEvidence(a, new() { History = history }));
            }
        }
        if(a.Kind=="deduction")foreach(var answer in a.Answers)s.Marks[answer]=1;
        if(a.Kind=="mission")
        {
            var queue=new Queue<List<int>>();queue.Enqueue([]);bool found=false;
            while(queue.TryDequeue(out var path))
            {
                var candidate=new MiniGameState{History=path};int node=MiniGames.Node(a,candidate);
                if(a.Game!.Nodes[node].Success){s.History=path;found=true;break;}
                if(path.Count<a.Game.Limit)for(int i=0;i<a.Game.Nodes[node].Next.Length;i++)queue.Enqueue([..path,i]);
            }
            Assert.True(found,a.Title);
        }
        return entry;
    }
}
