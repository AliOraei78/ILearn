export function localDate() {
    const now = new Date();
    return [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map(part => String(part).padStart(2, "0")).join("-");
}

const dialogPreviousFocus = new WeakMap();
const dialogBackdropControllers = new WeakMap();

function isOutsideDialogBox(dialog, x, y) {
    if (x === 0 && y === 0) return false;
    const rect = dialog.getBoundingClientRect();
    return x < rect.left || x > rect.right || y < rect.top || y > rect.bottom;
}

function isRestorableFocusTarget(element) {
    return element instanceof HTMLElement &&
        element !== document.body &&
        element !== document.documentElement &&
        element.tabIndex >= 0 &&
        isElementFocusableVisible(element);
}

export function showDialogModal(dialog, dotNetRef = null) {
    if (!(dialog instanceof HTMLDialogElement)) return;
    if (isRestorableFocusTarget(document.activeElement))
        dialogPreviousFocus.set(dialog, document.activeElement);

    if (dotNetRef) {
        dialogBackdropControllers.get(dialog)?.abort();
        const controller = new AbortController();
        const { signal } = controller;
        dialogBackdropControllers.set(dialog, controller);
        let backdropPointerDown = false;

        dialog.addEventListener("pointerdown", event => {
            backdropPointerDown = event.target === dialog && isOutsideDialogBox(dialog, event.clientX, event.clientY);
        }, { signal });

        dialog.addEventListener("click", event => {
            const shouldClose = backdropPointerDown && event.target === dialog &&
                event.detail > 0 && isOutsideDialogBox(dialog, event.clientX, event.clientY);
            backdropPointerDown = false;
            if (shouldClose) {
                dotNetRef.invokeMethodAsync("CloseFromBackdrop").catch(() => { });
            }
        }, { signal });
    }

    if (!dialog.open) {
        try { dialog.showModal(); } catch { }
    }
}

function isElementFocusableVisible(element) {
    if (!element || !element.isConnected || typeof element.focus !== "function") return false;
    if (element.getClientRects().length === 0) return false;
    return getComputedStyle(element).visibility !== "hidden";
}

export function closeDialogModal(dialog) {
    if (dialog) {
        dialogBackdropControllers.get(dialog)?.abort();
        dialogBackdropControllers.delete(dialog);
    }
    if (dialog instanceof HTMLDialogElement && dialog.open) {
        try { dialog.close(); } catch { }
    }
    const prev = dialog ? dialogPreviousFocus.get(dialog) : null;
    if (isRestorableFocusTarget(prev)) {
        try { prev.focus(); } catch { }
    } else {
        const fallback = [document.querySelector(".sidebar-toggle"), document.querySelector("main")]
            .find(el => isElementFocusableVisible(el));
        if (fallback) {
            if (!fallback.hasAttribute("tabindex") && fallback.tagName === "MAIN") {
                fallback.setAttribute("tabindex", "-1");
            }
            try { fallback.focus(); } catch { }
        }
    }
    if (dialog) dialogPreviousFocus.delete(dialog);
}

const dragControllers = new WeakMap();

export function detachPriorityDrag(list) {
    if (!(list instanceof Element)) return;
    const prev = dragControllers.get(list);
    if (prev) {
        prev.abort();
        dragControllers.delete(list);
    }
}

export function attachPriorityDrag(list, dotNetRef) {
    if (!(list instanceof Element) || !dotNetRef) return;
    detachPriorityDrag(list);
    const controller = new AbortController();
    const { signal } = controller;
    dragControllers.set(list, controller);

    list.addEventListener("pointerdown", event => {
        const handle = event.target instanceof Element ? event.target.closest("[data-drag-handle]") : null;
        if (!handle || !list.contains(handle)) return;
        if (event.pointerType === "mouse" && event.button !== 0) return;

        const row = handle.closest(".priority-row");
        if (!row) return;
        const rows = [...list.querySelectorAll(".priority-row")];
        const fromIndex = rows.indexOf(row);
        if (fromIndex < 0 || rows.length < 2) return;

        event.preventDefault();
        try { handle.setPointerCapture(event.pointerId); } catch { }

        const startY = event.clientY;
        const rects = rows.map(item => item.getBoundingClientRect());
        const startCenter = rects[fromIndex].top + rects[fromIndex].height / 2;
        let targetIndex = fromIndex;

        row.classList.add("is-dragging");
        list.classList.add("is-reordering");

        const clearIndicators = () => {
            for (const item of rows) item.classList.remove("is-drop-before", "is-drop-after");
        };

        const onMove = moveEvent => {
            if (moveEvent.pointerId !== event.pointerId) return;
            const dy = moveEvent.clientY - startY;
            row.style.transform = `translateY(${dy}px)`;

            const centerY = startCenter + dy;
            let nextIndex = 0;
            for (let i = 0; i < rects.length; i++) {
                if (i === fromIndex) continue;
                const mid = rects[i].top + rects[i].height / 2;
                if (centerY > mid) nextIndex++;
            }
            targetIndex = nextIndex;
            clearIndicators();
            if (targetIndex < fromIndex) rows[targetIndex].classList.add("is-drop-before");
            else if (targetIndex > fromIndex) rows[targetIndex].classList.add("is-drop-after");
        };

        const cleanup = (commit, endEvent) => {
            if (endEvent && endEvent.pointerId !== event.pointerId) return;
            window.removeEventListener("pointermove", onMove);
            window.removeEventListener("pointerup", onUp);
            window.removeEventListener("pointercancel", onCancel);
            try { if (handle.hasPointerCapture(event.pointerId)) handle.releasePointerCapture(event.pointerId); } catch { }
            row.style.transform = "";
            row.classList.remove("is-dragging");
            list.classList.remove("is-reordering");
            clearIndicators();
            if (commit && targetIndex !== fromIndex) {
                dotNetRef.invokeMethodAsync("ReorderPath", fromIndex, targetIndex).catch(() => { });
            }
        };

        const onUp = endEvent => cleanup(true, endEvent);
        const onCancel = endEvent => cleanup(false, endEvent);

        window.addEventListener("pointermove", onMove, { signal });
        window.addEventListener("pointerup", onUp, { signal });
        window.addEventListener("pointercancel", onCancel, { signal });
    }, { signal });
}
