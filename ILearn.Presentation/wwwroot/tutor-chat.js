export function setOpen(dialog, open) {
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
}

export function showTurn(transcript, before) {
    const anchor = before === null ? null : transcript.querySelector(`#tutor-turn-${before}`);
    if (anchor) {
        transcript.scrollTop += anchor.getBoundingClientRect().top - transcript.getBoundingClientRect().top;
        if (!transcript.contains(document.activeElement)) transcript.focus({ preventScroll: true });
    } else {
        transcript.scrollTop = transcript.scrollHeight;
    }
}
