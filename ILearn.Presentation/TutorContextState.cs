using Microsoft.AspNetCore.Components;

namespace ILearn.Presentation;

public sealed class TutorContextState
{
    object? publisher;
    public TutorContext? Current { get; private set; }
    public bool IsOpen { get; private set; }
    public bool IsMinimized { get; private set; }
    public bool IsSending { get; private set; }
    public bool HasUnreadReply { get; private set; }
    public string? ActiveThreadTitle { get; private set; }
    internal ElementReference Launcher { get; private set; }
    public event Action? Changed;

    internal void SetActiveThreadTitle(string? title)
    {
        if (ActiveThreadTitle == title) return;
        ActiveThreadTitle = title;
        Changed?.Invoke();
    }

    internal void SetSending(bool sending)
    {
        if (IsSending == sending) return;
        IsSending = sending;
        Changed?.Invoke();
    }

    internal void MarkUnreadReply()
    {
        if (IsOpen || HasUnreadReply) return;
        HasUnreadReply = true;
        Changed?.Invoke();
    }

    internal void Toggle(ElementReference launcher)
    {
        if (Current is null) return;
        Launcher = launcher;
        if (IsMinimized)
        {
            IsMinimized = false;
            IsOpen = true;
            HasUnreadReply = false;
        }
        else
        {
            IsOpen = !IsOpen;
            if (IsOpen) HasUnreadReply = false;
        }
        Changed?.Invoke();
    }

    internal void Minimize()
    {
        if (!IsOpen) return;
        IsOpen = false;
        IsMinimized = true;
        Changed?.Invoke();
    }

    internal void Restore()
    {
        if (Current is null) return;
        IsMinimized = false;
        IsOpen = true;
        HasUnreadReply = false;
        Changed?.Invoke();
    }

    internal void Close()
    {
        if (!IsOpen && !IsMinimized && !HasUnreadReply) return;
        IsOpen = false;
        IsMinimized = false;
        HasUnreadReply = false;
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
        IsMinimized = false;
        IsSending = false;
        HasUnreadReply = false;
        Launcher = default;
        Changed?.Invoke();
    }
}
