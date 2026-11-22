using System.Text.Json;
using ILearn.Application.Learning;
namespace ILearn.Tests;
public class MiniGameTests
{
 static List<Lesson> Lessons => JsonSerializer.Deserialize<List<Lesson>>(CurriculumFixture.Read("lessons.json"))!;
 static Activity Game(string kind)=>Lessons.Single(l=>l.Id=="S08").Activities.Single(a=>a.Kind==kind);
 [Theory][InlineData("9:9",2)][InlineData("broken",0)][InlineData("0:9",-1)]
 public void CorruptDeductionMarksCannotAwardCompletion(string key,int value)
 {
  var activity=new Activity{Kind="deduction",Rows=["row"],Options=["choice"],Answers=["0:0"],Game=new()};
  var entry=new Entry();entry.GameState.Marks["0:0"]=1;entry.GameState.Marks[key]=value;
  Assert.False(MiniGames.ValidState(activity,entry.GameState,[]));
  LearningService.Check(activity,entry,[],0);
  Assert.False(entry.Complete);Assert.False(entry.NeedsReview);
  Assert.Contains("علامت‌های جدول معتبر نیستند",entry.Feedback);
 }
 [Fact]
 public void DeductionRequiresOneConfirmationInEveryRowBeforeGrading()
 {
  var activity = new Activity
  {
   Kind = "deduction", Rows = ["گزارش", "صف"], Options = ["الف", "ب"],
   Answers = ["0:0", "1:1"], Game = new()
  };
  var entry = new Entry();
  entry.GameState.Marks = new() { ["0:0"] = 1, ["0:1"] = 1 };
  LearningService.Check(activity, entry, [], 0);
  Assert.Contains("برای «گزارش» فقط یک گزینه", entry.Feedback);
  Assert.False(entry.NeedsReview);

  entry.GameState.Marks["0:1"] = 2;
  LearningService.Check(activity, entry, [], 0);
  Assert.Contains("برای «صف» یک گزینه", entry.Feedback);
  Assert.False(entry.NeedsReview);

  entry.GameState.Marks["1:0"] = 1;
  LearningService.Check(activity, entry, [], 0);
  Assert.Contains("1 از 2 تطبیق درست است", LearningService.CurrentFeedback(activity, entry));
  Assert.True(entry.NeedsReview);

  entry.GameState.Marks["1:0"] = 2;
  entry.GameState.Marks["1:1"] = 1;
  LearningService.Check(activity, entry, [], 0);
  Assert.True(entry.Complete);
  Assert.False(entry.NeedsReview);
 }
 [Fact] public void ChapterPreservesSixGamesAndAddsFocusedPractice(){var lesson=Lessons.Single(l=>l.Id=="S08");Assert.Equal(6,lesson.Activities.Count(a=>a.Game is not null));Assert.Equal(3,lesson.Activities.Count(a=>a.Kind=="workshop"));Assert.Equal(160,lesson.Activities.Sum(a=>a.Xp));}
 [Fact] public void GuessLimitAndDuplicates(){var a=Game("concept");var s=new MiniGameState();Assert.False(MiniGames.Record(a,s,-1));Assert.True(MiniGames.Record(a,s,0));Assert.False(MiniGames.Record(a,s,0));Assert.False(MiniGames.Check(a,s,[]));Assert.True(MiniGames.Record(a,s,2));Assert.True(MiniGames.Check(a,s,[]));Assert.False(MiniGames.Record(a,s,3));s=new();foreach(int i in new[]{0,1,3,4})Assert.True(MiniGames.Record(a,s,i));Assert.False(MiniGames.Record(a,s,2));}
 [Fact] public void ExperimentRequiresObservationAndCapsBudget(){var a=Game("experiment");var s=new MiniGameState();Assert.False(MiniGames.Check(a,s,a.Answers));foreach(int i in new[]{0,1,2})Assert.True(MiniGames.Record(a,s,i));Assert.False(MiniGames.Record(a,s,0));Assert.False(MiniGames.Record(a,s,3));Assert.True(MiniGames.Check(a,s,a.Answers));Assert.False(MiniGames.Check(a,s,["0"]));}
 [Fact]
 public void ExperimentCanRequireMoreEvidenceWithoutRemovingPreviousCredit()
 {
  var activity = Game("experiment");
  activity.Game!.MinimumObservations = 2;
  var entry = new Entry { Complete = true, Answers = [.. activity.Answers] };
  Assert.True(MiniGames.Record(activity, entry.GameState, 1));
  LearningService.Check(activity, entry, entry.Answers, 0);
  Assert.True(entry.FeedbackError);
  Assert.False(entry.NeedsReview);
  Assert.True(entry.Complete);
  Assert.False(MiniGames.Record(activity, entry.GameState, 1));
  Assert.True(MiniGames.Record(activity, entry.GameState, 0));
  LearningService.Check(activity, entry, entry.Answers, 0);
  Assert.False(entry.FeedbackError);
  Assert.True(entry.Complete);
 }
 [Fact]
 public void ExperimentEvidenceDependsOnWhichInputsWereTested()
 {
  var a = new Activity
  {
   Kind = "experiment", Options = ["قانون درست", "قانون نادرست", "قانون دیگر"], Answers = ["0"],
   Game = new()
   {
    Results = ["نتیجهٔ ۱", "نتیجهٔ ۲", "نتیجهٔ ۳"], ExperimentInputs = ["ورودی ۱", "ورودی ۲", "ورودی ۳"],
    MinimumObservations = 2, Limit = 2, RulesRuledOut = [[1], [2], []]
   }
  };
  Assert.True(MiniGames.ValidExperiment(a));
  var entry = new Entry { GameState = new() { History = [0, 2] } };
  Assert.Equal([1], MiniGames.RuledOutExperimentRules(a, entry.GameState));
  Assert.Null(MiniGames.ContradictingExperiment(a, entry.GameState, 2));
  LearningService.Check(a, entry, a.Answers, 0);
  Assert.Contains("چند قانون", entry.Feedback);
  Assert.False(entry.Complete);
  Assert.False(entry.NeedsReview);
  entry.GameState = new() { History = [1, 0] };
  Assert.False(MiniGames.Check(a, entry.GameState, ["1"]));
  entry.Answers = ["1"];
  LearningService.Check(a, entry, entry.Answers, 0);
  Assert.Contains("آزمایش 1، «ورودی ۱»", LearningService.CurrentFeedback(a, entry));
  Assert.True(entry.NeedsReview);
  LearningService.Check(a, entry, a.Answers, 0);
  Assert.True(entry.Complete);
  Assert.False(MiniGames.Check(a, new() { History = [0, 0] }, a.Answers));
  Assert.False(MiniGames.Check(a, new() { History = [0, 9] }, a.Answers));
  a.Options = [.. a.Options, "قانون چهارم"];
  a.Game.RulesRuledOut[2] = [3];
  Assert.False(MiniGames.ValidExperiment(a));
  a.Game.Limit = 3;
  Assert.True(MiniGames.ValidExperiment(a));
  a.Game.RulesRuledOut[0] = [0];
  Assert.False(MiniGames.ValidExperiment(a));
 }
 [Fact] public void BudgetAcceptsMultipleSolutions(){var a=Game("budget");Assert.True(MiniGames.Check(a,new(),["0","1"]));Assert.True(MiniGames.Check(a,new(),["2"]));Assert.False(MiniGames.Check(a,new(),["0"]));Assert.False(MiniGames.Check(a,new(),["3"]));Assert.False(MiniGames.Check(a,new(),["2","2"]));Assert.False(MiniGames.Check(a,new(),["wrong"]));}
 [Fact] public void MissionPathsAndBounds(){var a=Game("mission");var s=new MiniGameState();Assert.False(MiniGames.Check(a,s,[]));foreach(int i in new[]{0,0,0})Assert.True(MiniGames.Record(a,s,i));Assert.True(MiniGames.Check(a,s,[]));Assert.False(MiniGames.Record(a,s,0));s=new();Assert.True(MiniGames.Record(a,s,1));Assert.False(MiniGames.Check(a,s,[]));Assert.False(MiniGames.Record(a,s,0));s.History.Add(99);Assert.False(MiniGames.Check(a,s,[]));}
 [Fact] public void AssessmentAndDeductionRequireExactAnswers(){var a=Game("assessment");Assert.True(MiniGames.Check(a,new(),a.Answers));Assert.False(MiniGames.Check(a,new(),a.Answers.Skip(1)));a=Game("deduction");var s=new MiniGameState();foreach(var key in a.Answers)s.Marks[key]=1;Assert.True(MiniGames.Check(a,s,[]));s.Marks["0:0"]=1;Assert.False(MiniGames.Check(a,s,[]));}
 [Fact] public void RoundTripAndOldSaves(){var old=JsonSerializer.Deserialize<Entry>("{\"Draft\":\"old\",\"Complete\":true}")!;Assert.Empty(old.GameState.History);old.GameState.History.Add(2);old.GameState.Marks["0:2"]=1;var restored=JsonSerializer.Deserialize<Entry>(JsonSerializer.Serialize(old))!;Assert.Equal("old",restored.Draft);Assert.True(restored.Complete);Assert.Equal(2,restored.GameState.History.Single());Assert.Equal(1,restored.GameState.Marks["0:2"]);}
 [Fact] public void CompletionNeverDuplicatesXp(){var a=Game("concept");var e=new Entry();MiniGames.Record(a,e.GameState,2);var lesson=new Lesson{Id="S08",Activities=[a]};var p=new Progress();p.Entries["csharp/S08/"+a.Id]=e;LearningService.Check(a,e,[],0);LearningService.Check(a,e,[],0);Assert.Equal(10,LearningService.Xp([lesson],p));}
 [Theory][InlineData("concept")][InlineData("experiment")][InlineData("budget")][InlineData("mission")][InlineData("assessment")][InlineData("deduction")]
 public void RedisDataUsesSameRules(string kind){var a=JsonSerializer.Deserialize<Activity>(JsonSerializer.Serialize(Game(kind)))!;a.Title="Redis scenario";a.Code="";a.Prompt="سناریوی آموزشی Redis";a.Options=a.Options.Select((_,i)=>"Redis option "+i).ToArray();var s=new MiniGameState();if(kind=="concept")MiniGames.Record(a,s,int.Parse(a.Answers[0]));if(kind=="experiment")MiniGames.Record(a,s,0);if(kind=="mission")foreach(int i in new[]{0,0,0})MiniGames.Record(a,s,i);if(kind=="deduction")foreach(var key in a.Answers)s.Marks[key]=1;Assert.True(MiniGames.Check(a,s,a.Answers));}
 interface IReader {string Read();}
 interface IWriter {void Write(string text);}
 sealed class Store:IReader,IWriter {string value="";string IReader.Read()=>value;void IWriter.Write(string text)=>value=text;}
 interface IDefault {string Read()=>"default";}
 sealed class DefaultStore:IDefault {}
 interface IFactory<T> {static abstract T Create();}
 sealed class Factory:IFactory<Factory>{public static Factory Create()=>new();}
 static T Create<T>() where T:IFactory<T> => T.Create();
 [Fact] public void ReferenceExamplesCompileAndRun(){var store=new Store();((IWriter)store).Write("report");Assert.Equal("report",((IReader)store).Read());Assert.Equal("default",((IDefault)new DefaultStore()).Read());Assert.IsType<Factory>(Create<Factory>());}
}
