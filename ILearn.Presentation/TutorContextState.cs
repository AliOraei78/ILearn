using Microsoft.AspNetCore.Components;

namespace ILearn.Presentation;

public sealed class TutorContextState
{
    object? publisher;
    public TutorContext? Current { get; private set; }
    public bool IsOpen { get; private set; }
    internal ElementReference Launcher { get; private set; }
    public event Action? Changed;

    internal void Toggle(ElementReference launcher)
    {
        if (Current is null) return;
        Launcher = launcher;
        IsOpen = !IsOpen;
        Changed?.Invoke();
    }

    internal void Close()
    {
        if (!IsOpen) return;
        IsOpen = false;
        Changed?.Invoke();
    }

    internal void Set(object source, TutorContext context)
    {
        publisher = source;
        if (Current == context) return;
        Current = context;
        Changed?.Invoke();
    }

    internal void Clear(object source)
    {
        if (publisher != source) return;
        publisher = null;
        Current = null;
        IsOpen = false;
        Launcher = default;
        Changed?.Invoke();
    }
}
