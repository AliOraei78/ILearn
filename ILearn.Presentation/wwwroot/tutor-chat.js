const STORAGE_KEY = "ilearn.tutorPanel.v1";
const panelControllers = new WeakMap();
const scrollState = new WeakMap();

function readSavedState() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return { mode: "compact" };
        const parsed = JSON.parse(raw);
        const mode = parsed && ["compact", "wide", "fullscreen"].includes(parsed.mode) ? parsed.mode : "compact";
        const width = Number.isFinite(parsed?.width) ? parsed.width : null;
        const height = Number.isFinite(parsed?.height) ? parsed.height : null;
        return { mode, width, height };
    } catch {
        return { mode: "compact" };
    }
}

function writeSavedState(state) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch { }
}

function clampDimensions(dialog, width, height) {
    if (!dialog || window.innerWidth < 760) {
        clearCustomDimensions(dialog);
        return;
    }
    const maxW = Math.max(360, window.innerWidth - 24);
    const maxH = Math.max(360, window.innerHeight - 24);
    if (Number.isFinite(width)) dialog.style.width = `${Math.round(Math.min(maxW, Math.max(360, width)))}px`;
    if (Number.isFinite(height)) dialog.style.height = `${Math.round(Math.min(maxH, Math.max(360, height)))}px`;
}

function clearCustomDimensions(dialog) {
    if (!dialog) return;
    dialog.style.width = "";
    dialog.style.height = "";
}

function resizeTextarea(textarea) {
    if (!(textarea instanceof HTMLTextAreaElement)) return;
    textarea.style.height = "auto";
    const cap = Math.max(110, Math.round(window.innerHeight * 0.24));
    textarea.style.height = `${Math.min(cap, Math.max(48, textarea.scrollHeight))}px`;
}

function isOutsideDialog(dialog, x, y) {
    if (x === 0 && y === 0) return false;
    const rect = dialog.getBoundingClientRect();
    return x < rect.left || x > rect.right || y < rect.top || y > rect.bottom;
}

export function setOpen(dialog, open) {
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
}

export function scrollToBottom(transcript) {
    if (!transcript) return;
    transcript.scrollTop = transcript.scrollHeight;
    scrollState.get(transcript)?.reset();
}

export function showTurn(transcript, before) {
    if (!transcript) return;
    const anchor = before === null ? null : transcript.querySelector(`#tutor-turn-${before}`);
    if (anchor) {
        transcript.scrollTop += anchor.getBoundingClientRect().top - transcript.getBoundingClientRect().top;
        if (!transcript.contains(document.activeElement)) transcript.focus({ preventScroll: true });
        scrollState.get(transcript)?.update();
    } else {
        scrollToBottom(transcript);
    }
}

export function isSplitHistory(dialog) {
    if (!dialog) return false;
    return window.innerWidth >= 760 && (dialog.classList.contains("tutor-mode-wide") || dialog.classList.contains("tutor-mode-fullscreen"));
}

export function focusElement(el, select = false) {
    if (!(el instanceof HTMLElement)) return;
    try {
        el.focus({ preventScroll: true });
        if (select && el instanceof HTMLInputElement) el.select();
    } catch { }
}

export function initPanel(dialog, dotNetRef) {
    const saved = readSavedState();
    const tzOffsetMinutes = new Date().getTimezoneOffset();
    if (!(dialog instanceof Element)) return { mode: saved.mode, tzOffsetMinutes };

    disposePanel(dialog);
    const controller = new AbortController();
    const { signal } = controller;
    panelControllers.set(dialog, controller);

    if (saved.mode !== "fullscreen" && saved.width && saved.height) {
        clampDimensions(dialog, saved.width, saved.height);
    } else {
        clearCustomDimensions(dialog);
    }

    const existingComposer = dialog.querySelector("#tutor-question");
    if (existingComposer instanceof HTMLTextAreaElement && existingComposer.value) {
        resizeTextarea(existingComposer);
    }

    window.addEventListener("resize", () => {
        if (!dialog.isConnected) {
            disposePanel(dialog);
            return;
        }
        const current = readSavedState();
        if (current.mode === "fullscreen" || window.innerWidth < 760) {
            clearCustomDimensions(dialog);
        } else if (current.width && current.height) {
            clampDimensions(dialog, current.width, current.height);
        }
        const composer = dialog.querySelector("#tutor-question");
        if (composer instanceof HTMLTextAreaElement && composer.value) {
            resizeTextarea(composer);
        }
        const transcript = dialog.querySelector(".tutor-transcript");
        if (transcript) scrollState.get(transcript)?.update();
    }, { signal });

    dialog.addEventListener("input", event => {
        if (event.target instanceof HTMLTextAreaElement && event.target.id === "tutor-question") {
            resizeTextarea(event.target);
        }
    }, { signal });

    dialog.addEventListener("cancel", event => {
        event.preventDefault();
        dotNetRef?.invokeMethodAsync("CancelFromDialog").catch(() => { });
    }, { signal });

    dialog.addEventListener("keydown", event => {
        if (event.key === "Escape" && event.target instanceof Element &&
            event.target.closest(".tutor-rename-form, .tutor-delete-confirm")) {
            event.preventDefault();
            event.stopPropagation();
            dotNetRef?.invokeMethodAsync("CancelInlineAction").catch(() => { });
            return;
        }

        const textarea = event.target instanceof HTMLTextAreaElement && event.target.id === "tutor-question"
            ? event.target
            : null;
        if (!textarea) return;

        const isEnter = event.key === "Enter" || event.code === "NumpadEnter";
        if (!isEnter || event.shiftKey || event.altKey || event.isComposing || event.keyCode === 229) return;

        event.preventDefault();
        if (textarea.readOnly || textarea.disabled ||
            textarea.dataset.sending === "true" || textarea.dataset.busy === "true" ||
            textarea.dataset.submitting === "true") return;

        const value = textarea.value;
        if (!value.trim() || !dotNetRef) return;
        textarea.dataset.submitting = "true";
        dotNetRef.invokeMethodAsync("SubmitFromComposer", value)
            .catch(() => { })
            .finally(() => { delete textarea.dataset.submitting; });
    }, { signal });

    let backdropPointerDown = false;

    dialog.addEventListener("pointerdown", event => {
        if (event.target === dialog && isOutsideDialog(dialog, event.clientX, event.clientY)) {
            backdropPointerDown = true;
            return;
        }
        backdropPointerDown = false;

        const handle = event.target instanceof Element ? event.target.closest("[data-resize-handle]") : null;
        if (!handle || !dialog.contains(handle)) return;
        if (event.pointerType === "mouse" && event.button !== 0) return;
        if (dialog.classList.contains("tutor-mode-fullscreen") || window.innerWidth < 760) return;

        event.preventDefault();
        try { handle.setPointerCapture(event.pointerId); } catch { }

        const startRect = dialog.getBoundingClientRect();
        const startX = event.clientX;
        const startY = event.clientY;
        const isRtl = getComputedStyle(dialog).direction === "rtl";
        let finalWidth = startRect.width;
        let finalHeight = startRect.height;

        const onMove = moveEvent => {
            if (moveEvent.pointerId !== event.pointerId) return;
            // Modal <dialog> stays viewport-centered, so horizontal drag grows symmetrically on both edges.
            const dx = isRtl ? (startX - moveEvent.clientX) * 2 : (moveEvent.clientX - startX) * 2;
            const dy = (moveEvent.clientY - startY) * 2;
            finalWidth = Math.min(window.innerWidth - 24, Math.max(360, startRect.width + dx));
            finalHeight = Math.min(window.innerHeight - 24, Math.max(360, startRect.height + dy));
            dialog.style.width = `${Math.round(finalWidth)}px`;
            dialog.style.height = `${Math.round(finalHeight)}px`;
        };

        const cleanup = (commit, endEvent) => {
            if (endEvent && endEvent.pointerId !== event.pointerId) return;
            window.removeEventListener("pointermove", onMove);
            window.removeEventListener("pointerup", onUp);
            window.removeEventListener("pointercancel", onCancel);
            try { if (handle.hasPointerCapture(event.pointerId)) handle.releasePointerCapture(event.pointerId); } catch { }
            if (commit) {
                const state = readSavedState();
                writeSavedState({ ...state, width: Math.round(finalWidth), height: Math.round(finalHeight) });
            }
        };

        const onUp = endEvent => cleanup(true, endEvent);
        const onCancel = endEvent => cleanup(false, endEvent);
        window.addEventListener("pointermove", onMove, { signal });
        window.addEventListener("pointerup", onUp, { signal });
        window.addEventListener("pointercancel", onCancel, { signal });
    }, { signal });

    dialog.addEventListener("click", event => {
        const shouldClose = backdropPointerDown && event.target === dialog &&
            event.detail > 0 && isOutsideDialog(dialog, event.clientX, event.clientY);
        backdropPointerDown = false;
        if (shouldClose) {
            dotNetRef?.invokeMethodAsync("CloseFromBackdrop").catch(() => { });
        }
    }, { signal });

    return { mode: saved.mode, tzOffsetMinutes };
}

export function disposePanel(dialog) {
    if (!dialog) return;
    const prev = panelControllers.get(dialog);
    if (prev) {
        prev.abort();
        panelControllers.delete(dialog);
    }
    const transcript = dialog instanceof Element ? dialog.querySelector(".tutor-transcript") : null;
    if (transcript) {
        const sc = scrollState.get(transcript);
        if (sc) {
            sc.controller.abort();
            scrollState.delete(transcript);
        }
    }
}

export function applySizeMode(dialog, mode, resetCustom) {
    const prev = readSavedState();
    const next = { ...prev, mode };
    if (resetCustom) {
        delete next.width;
        delete next.height;
    }
    writeSavedState(next);
    if (!(dialog instanceof Element)) return;
    if (mode === "fullscreen" || resetCustom || window.innerWidth < 760) {
        clearCustomDimensions(dialog);
    } else if (next.width && next.height) {
        clampDimensions(dialog, next.width, next.height);
    }
    const transcript = dialog.querySelector(".tutor-transcript");
    if (transcript) scrollState.get(transcript)?.update();
}

export function wireComposer(textarea) {
    if (textarea instanceof HTMLTextAreaElement && textarea.value) {
        resizeTextarea(textarea);
    }
}

export function resetComposerHeight(textarea, clearValue = false) {
    if (!(textarea instanceof HTMLTextAreaElement)) return;
    if (clearValue) textarea.value = "";
    textarea.style.height = "";
    if (!clearValue && textarea.value) {
        resizeTextarea(textarea);
    }
}

export function watchScroll(transcript, dotNetRef) {
    if (!(transcript instanceof Element) || !dotNetRef) return;
    const prev = scrollState.get(transcript);
    if (prev) prev.controller.abort();

    const controller = new AbortController();
    let lastVisible = false;

    const notify = visible => {
        if (visible !== lastVisible) {
            lastVisible = visible;
            dotNetRef.invokeMethodAsync("SetScrollBottomVisible", visible).catch(() => { });
        }
    };

    const update = () => {
        const distance = transcript.scrollHeight - transcript.scrollTop - transcript.clientHeight;
        if (!lastVisible && distance > 140) notify(true);
        else if (lastVisible && distance < 48) notify(false);
    };

    const reset = () => {
        notify(false);
    };

    scrollState.set(transcript, { controller, update, reset });
    transcript.addEventListener("scroll", update, { passive: true, signal: controller.signal });
}

export async function copyText(text) {
    try {
        if (navigator.clipboard?.writeText) {
            await navigator.clipboard.writeText(text);
            return true;
        }
    } catch { }
    try {
        const helper = document.createElement("textarea");
        helper.value = text;
        helper.setAttribute("readonly", "");
        helper.style.position = "fixed";
        helper.style.opacity = "0";
        document.body.appendChild(helper);
        helper.select();
        const copied = document.execCommand("copy");
        helper.remove();
        return copied;
    } catch {
        return false;
    }
}
