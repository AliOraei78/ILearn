using System.Text.Json.Serialization;

namespace ILearn.Domain.Learning;
public sealed class MiniGame
{
 public string[] Features {get;set;}=[];
 public string[][] Traits {get;set;}=[];
 public string[] Results {get;set;}=[];
 public string[] ExperimentInputs {get;set;}=[];
 public int[][] RulesRuledOut {get;set;}=[];
 public int MinimumObservations {get;set;}=1;
 public int Limit {get;set;}=4;
 public int[] Costs {get;set;}=[];
 public string[][] Covers {get;set;}=[];
 public string[] Goals {get;set;}=[];
 public MissionNode[] Nodes {get;set;}=[];
}
public sealed class MissionNode
{
 public string Text {get;set;}="";
 public string[] Choices {get;set;}=[];
 public int[] Next {get;set;}=[];
 public bool Success {get;set;}
}
public sealed class MiniGameState
{
 [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
 public int? QuestionTarget { get; set; }
 public List<int> History {get;set;}=[];
 public Dictionary<string,int> Marks {get;set;}=[];
 public List<int[]> Trials {get;set;}=[];
 public int[] GroupCardOrder { get; set; } = [];
 public List<List<string>> Undo {get;set;}=[];
 public List<List<int>> PathUndo {get;set;}=[];
 public int Found {get;set;}=-1;
 public int Removed {get;set;}=-1;
}
public static class MiniGames
{
 public static bool ValidState(Activity a,MiniGameState s,IEnumerable<string> input)
 {
  if(a.Game is not {} g)return false;
  if(a.Kind=="mission")return s.History.Count<=g.Limit&&Node(a,s)>=0&&Node(a,s)<g.Nodes.Length;
  if(a.Kind is "concept" or "experiment")return s.History.Count<=g.Limit&&s.History.Distinct().Count()==s.History.Count&&s.History.All(i=>i>=0&&i<(a.Kind=="concept"?a.Options.Length:g.Results.Length));
  if(a.Kind=="budget")return BudgetPlan(a,input) is not null;
  if(a.Kind=="deduction")return s.Marks.All(pair=>pair.Value is >=0 and <=2&&pair.Key.Split(':') is [var r,var c]&&int.TryParse(r,out int row)&&int.TryParse(c,out int column)&&row>=0&&row<a.Rows.Length&&column>=0&&column<a.Options.Length);
  return a.Kind=="assessment";
 }
 public static int Node(Activity a, MiniGameState s)
 {
  int node=0;
  foreach(int choice in s.History) {
   if(node<0 || node>=a.Game!.Nodes.Length || choice<0 || choice>=a.Game.Nodes[node].Next.Length) return -1;
   node=a.Game.Nodes[node].Next[choice];
  }
  return node;
 }
 public static bool Record(Activity a, MiniGameState s,int value)
 {
  if(a.Game is null || s.History.Count>=a.Game.Limit) return false;
  if(a.Kind=="mission") {
   int node=Node(a,s);
   if(node<0 || node>=a.Game.Nodes.Length || value<0 || value>=a.Game.Nodes[node].Next.Length) return false;
  } else {
   int count=a.Kind=="concept"?a.Options.Length:a.Game.Results.Length;
   if(a.Kind is not ("concept" or "experiment") || value<0 || value>=count || s.History.Contains(value)) return false;
   if(a.Kind=="concept" && s.History.Any(i=>a.Answers.Contains(i.ToString()))) return false;
  }
  s.History.Add(value); return true;
 }

 public static bool HasExperimentEvidence(Activity activity, MiniGameState state)
 {
  var game = activity.Game!;
  if (state.History.Count < game.MinimumObservations) return false;
  if (!ValidState(activity, state, [])) return false;
  if (game.RulesRuledOut.Length == 0) return true;
  if (!state.History.All(index => index >= 0 && index < game.RulesRuledOut.Length)) return false;

  var ruledOut = RuledOutExperimentRules(activity, state);
  return Enumerable.Range(0, activity.Options.Length)
   .All(rule => activity.Answers.Contains(rule.ToString()) || ruledOut.Contains(rule));
 }

 public static HashSet<int> RuledOutExperimentRules(Activity activity, MiniGameState state) =>
  state.History.Where(index => index >= 0 && index < activity.Game!.RulesRuledOut.Length)
   .SelectMany(index => activity.Game!.RulesRuledOut[index]).ToHashSet();

 public static int? ContradictingExperiment(Activity activity, MiniGameState state, int rule)
 {
  var observations = activity.Game!.RulesRuledOut;
  foreach (var index in state.History)
   if (index >= 0 && index < observations.Length && observations[index].Contains(rule))
    return index;
  return null;
 }

 public static bool ValidExperiment(Activity activity)
 {
  if (activity.Game is not { } game ||
      game.MinimumObservations < 1 ||
      game.MinimumObservations > Math.Min(game.Limit, game.Results.Length)) return false;
  if (game.ExperimentInputs.Length > 0 &&
      (game.ExperimentInputs.Length != game.Results.Length || game.ExperimentInputs.Any(string.IsNullOrWhiteSpace) ||
       game.ExperimentInputs.Distinct().Count() != game.Results.Length)) return false;
  if (game.RulesRuledOut.Length == 0) return true;

  if (game.RulesRuledOut.Length != game.Results.Length ||
      game.ExperimentInputs.Length != game.Results.Length ||
      game.RulesRuledOut.SelectMany(rules => rules).Any(rule =>
       rule < 0 || rule >= activity.Options.Length || activity.Answers.Contains(rule.ToString()))) return false;

  var trial = new MiniGameState();
  return CanCollectEvidence(0);

  bool CanCollectEvidence(int nextInput)
  {
   if (HasExperimentEvidence(activity, trial)) return true;
   if (trial.History.Count == game.Limit) return false;
   for (var index = nextInput; index < game.Results.Length; index++)
   {
    trial.History.Add(index);
    if (CanCollectEvidence(index + 1)) return true;
    trial.History.RemoveAt(trial.History.Count - 1);
   }
   return false;
  }
 }

 public static (long Spent, string[] Uncovered)? BudgetPlan(Activity activity, IEnumerable<string> input)
 {
  if(activity.Game is not { } game || !Puzzles.Numbers(input, out var selected) ||
     selected.Distinct().Count() != selected.Length ||
     selected.Any(i => i < 0 || i >= activity.Options.Length || i >= game.Costs.Length || i >= game.Covers.Length))
   return null;

  var covered = selected.SelectMany(i => game.Covers[i]).ToHashSet();
  return (selected.Sum(i => (long)game.Costs[i]), game.Goals.Where(goal => !covered.Contains(goal)).ToArray());
 }

 public static string[] ConfirmedMatches(MiniGameState state) =>
  state.Marks.Where(mark => mark.Value == 1).Select(mark => mark.Key).ToArray();

 public static bool Check(Activity a,MiniGameState s,IEnumerable<string> input)
 {
  var values=input.ToArray(); var g=a.Game;
  if(a.Kind=="budget")
   return g is not null && values.Length > 0 && BudgetPlan(a,values) is { } budget &&
          budget.Spent <= g.Limit && budget.Uncovered.Length == 0;
  if(g is null || !ValidState(a,s,values)) return false;
  switch(a.Kind) {
   case "concept": return s.History.Count<=g.Limit && s.History.Distinct().Count()==s.History.Count && s.History.All(i=>i>=0&&i<a.Options.Length) && s.History.Any(i=>a.Answers.Contains(i.ToString()));
   case "experiment": return HasExperimentEvidence(a, s) && a.Check(values);
   case "mission": int node=Node(a,s); return s.History.Count<=g.Limit && node>=0 && node<g.Nodes.Length && g.Nodes[node].Success;
   case "deduction": return a.Check(ConfirmedMatches(s));
   case "assessment": return a.Check(values);
   default: return false;
  }
 }
}
