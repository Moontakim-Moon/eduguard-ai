// Support plan: add, complete and remove follow-up actions on an assessment.
import { confirmDialog } from "./ui.js";
import { digits, escapeHtml, icon, postJSON, t, toast } from "./util.js";

interface Action {
  id: number;
  action_key: string;
  note: string;
  status: "planned" | "done";
  due_date: string | null;
}

function renderAction(action: Action, label: string): HTMLElement {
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

export function initActions(): void {
  const list = document.querySelector<HTMLElement>("[data-action-list]");
  if (!list) return;

  const add = async (url: string, payload: Record<string, string>): Promise<void> => {
    try {
      const result = await postJSON<{ action: Action; label: string }>(url, payload);
      list.querySelector("[data-action-empty]")?.remove();
      const item = renderAction(result.action, result.label);
      list.appendChild(item);
      toast(t("action_added"), "success");
    } catch {
      toast(t("network_error"), "error");
    }
  };

  list.addEventListener("change", async (e) => {
    const box = e.target as HTMLInputElement;
    if (!box.matches("[data-action-toggle]")) return;
    const item = box.closest<HTMLElement>(".action-item");
    try {
      await postJSON(box.dataset.url || "", { done: box.checked });
      item?.classList.toggle("done", box.checked);
      toast(t("action_updated"), "success");
    } catch {
      box.checked = !box.checked;
      toast(t("network_error"), "error");
    }
  });

  list.addEventListener("click", async (e) => {
    const button = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-action-delete]");
    if (!button) return;
    const ok = await confirmDialog(t("delete_action_title"), t("delete_action_body"), t("delete"));
    if (!ok) return;
    try {
      await postJSON(button.dataset.url || "", {});
      button.closest(".action-item")?.remove();
      if (!list.querySelector(".action-item")) {
        const p = document.createElement("p");
        p.className = "muted small";
        p.dataset.actionEmpty = "";
        p.textContent = list.dataset.emptyText || "";
        list.appendChild(p);
      }
      toast(t("action_removed"), "success");
    } catch {
      toast(t("network_error"), "error");
    }
  });

  // Suggestion buttons open a dialog for an optional note and due date
  const dialog = document.querySelector<HTMLDialogElement>("[data-action-dialog]");
  let pending: { url: string; key: string } | null = null;
  document.querySelectorAll<HTMLButtonElement>("[data-add-action]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pending = { url: btn.dataset.url || "", key: btn.dataset.addAction || "" };
      if (dialog && typeof dialog.showModal === "function") {
        const title = dialog.querySelector<HTMLElement>("[data-action-dialog-title]");
        const suggestionTitle = btn.closest(".suggestion")?.querySelector("h3")?.textContent || "";
        if (title) title.textContent = suggestionTitle;
        dialog.querySelector<HTMLFormElement>("form")?.reset();
        dialog.showModal();
        dialog.querySelector<HTMLInputElement>("input")?.focus();
      } else {
        void add(pending.url, { action_key: pending.key, note: "", due_date: "" });
      }
    });
  });
  if (dialog) {
    dialog.querySelector("[data-dialog-cancel]")?.addEventListener("click", () => dialog.close());
    dialog.querySelector("[data-dialog-ok]")?.addEventListener("click", () => {
      if (!pending) return;
      const form = dialog.querySelector<HTMLFormElement>("form");
      const data = new FormData(form || undefined);
      dialog.close();
      void add(pending.url, { action_key: pending.key, note: String(data.get("note") || ""), due_date: String(data.get("due_date") || "") });
    });
  }

  const custom = document.querySelector<HTMLFormElement>("form[data-custom-action]");
  custom?.addEventListener("submit", (e) => {
    e.preventDefault();
    const data = new FormData(custom);
    const note = String(data.get("note") || "").trim();
    if (!note) {
      custom.querySelector<HTMLInputElement>('input[name="note"]')?.focus();
      return;
    }
    void add(custom.dataset.url || "", { action_key: "custom", note, due_date: String(data.get("due_date") || "") }).then(() => custom.reset());
  });
}
