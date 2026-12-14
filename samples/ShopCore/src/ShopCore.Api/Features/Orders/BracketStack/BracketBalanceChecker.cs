namespace ShopCore.Api.Features.Orders.BracketStack;

public static class BracketBalanceChecker
{
    public static bool IsBalanced(string expression)
    {
        var stack = new Stack<char>();
        foreach (char ch in expression)
        {
            if (ch is '(' or '[' or '{')
            {
                stack.Push(ch);
            }
            else if (ch is ')' or ']' or '}')
            {
                if (stack.Count == 0) return false;
                char open = stack.Pop();
                if ((open, ch) is not (('(', ')') or ('[', ']') or ('{', '}'))) return false;
            }
        }
        return true;
    }
}
