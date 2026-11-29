// Support plan: add, complete and remove follow-up actions on an assessment.
import { confirmDialog } from "./ui.js";
import { digits, escapeHtml, icon, postJSON, t, toast } from "./util.js";
function renderAction(action, label) {
    const item = document.createElement("div");
    item.className = `action-item${action.status === "done" ? " done" : ""}`;
    item.dataset.actionId = String(action.id);
    const meta = [action.note ? escapeHtml(action.note) : "", action.due_date ? escapeHtml(t("due", { d: digits(action.due_date) })) : escapeHtml(t("no_due"))]
        .filter(Boolean)
        .join(" · ");
    item.innerHTML = `
    <input type="checkbox" aria-label="${escapeHtml(t("mark_done"))}" data-action-toggle data-url="/api/actions/${action.id}/status" ${action.status === "done" ? "checked" : ""}>
    <div><div class="action-title">${escapeHtml(label)}</div><div class="meta">${meta}</div></div>
    <div class="actions"><button class="icon-btn" type="button" aria-label="${escapeHtml(t("delete"))}" data-action-delete data-url="/api/actions/${action.id}/delete">${icon("i-trash")}</button></div>`;
    return item;
}
export function initActions() {
    var _a, _b;
    const list = document.querySelector("[data-action-list]");
    if (!list)
        return;
    const add = async (url, payload) => {
        var _a;
        try {
            const result = await postJSON(url, payload);
            (_a = list.querySelector("[data-action-empty]")) === null || _a === void 0 ? void 0 : _a.remove();
            const item = renderAction(result.action, result.label);
            list.appendChild(item);
            toast(t("action_added"), "success");
        }
        catch {
            toast(t("network_error"), "error");
        }
    };
    list.addEventListener("change", async (e) => {
        const box = e.target;
        if (!box.matches("[data-action-toggle]"))
            return;
        const item = box.closest(".action-item");
        try {
            await postJSON(box.dataset.url || "", { done: box.checked });
            item === null || item === void 0 ? void 0 : item.classList.toggle("done", box.checked);
            toast(t("action_updated"), "success");
        }
        catch {
            box.checked = !box.checked;
            toast(t("network_error"), "error");
        }
    });
    list.addEventListener("click", async (e) => {
        var _a;
        const button = e.target.closest("[data-action-delete]");
        if (!button)
            return;
        const ok = await confirmDialog(t("delete_action_title"), t("delete_action_body"), t("delete"));
        if (!ok)
            return;
        try {
            await postJSON(button.dataset.url || "", {});
            (_a = button.closest(".action-item")) === null || _a === void 0 ? void 0 : _a.remove();
            if (!list.querySelector(".action-item")) {
                const p = document.createElement("p");
                p.className = "muted small";
                p.dataset.actionEmpty = "";
                p.textContent = list.dataset.emptyText || "";
                list.appendChild(p);
            }
            toast(t("action_removed"), "success");
        }
        catch {
            toast(t("network_error"), "error");
        }
    });
    // Suggestion buttons open a dialog for an optional note and due date
    const dialog = document.querySelector("[data-action-dialog]");
    let pending = null;
    document.querySelectorAll("[data-add-action]").forEach((btn) => {
        btn.addEventListener("click", () => {
            var _a, _b, _c, _d;
            pending = { url: btn.dataset.url || "", key: btn.dataset.addAction || "" };
            if (dialog && typeof dialog.showModal === "function") {
                const title = dialog.querySelector("[data-action-dialog-title]");
                const suggestionTitle = ((_b = (_a = btn.closest(".suggestion")) === null || _a === void 0 ? void 0 : _a.querySelector("h3")) === null || _b === void 0 ? void 0 : _b.textContent) || "";
                if (title)
                    title.textContent = suggestionTitle;
                (_c = dialog.querySelector("form")) === null || _c === void 0 ? void 0 : _c.reset();
                dialog.showModal();
                (_d = dialog.querySelector("input")) === null || _d === void 0 ? void 0 : _d.focus();
            }
            else {
                void add(pending.url, { action_key: pending.key, note: "", due_date: "" });
            }
        });
    });
    if (dialog) {
        (_a = dialog.querySelector("[data-dialog-cancel]")) === null || _a === void 0 ? void 0 : _a.addEventListener("click", () => dialog.close());
        (_b = dialog.querySelector("[data-dialog-ok]")) === null || _b === void 0 ? void 0 : _b.addEventListener("click", () => {
            if (!pending)
                return;
            const form = dialog.querySelector("form");
            const data = new FormData(form || undefined);
            dialog.close();
            void add(pending.url, { action_key: pending.key, note: String(data.get("note") || ""), due_date: String(data.get("due_date") || "") });
        });
    }
    const custom = document.querySelector("form[data-custom-action]");
    custom === null || custom === void 0 ? void 0 : custom.addEventListener("submit", (e) => {
        var _a;
        e.preventDefault();
        const data = new FormData(custom);
        const note = String(data.get("note") || "").trim();
        if (!note) {
            (_a = custom.querySelector('input[name="note"]')) === null || _a === void 0 ? void 0 : _a.focus();
            return;
        }
        void add(custom.dataset.url || "", { action_key: "custom", note, due_date: String(data.get("due_date") || "") }).then(() => custom.reset());
    });
}
