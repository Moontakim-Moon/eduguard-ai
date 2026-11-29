// Interface behaviour: navigation, menus, theme, reveal animations, dialogs, busy states.
import { csrfToken, prefersReducedMotion, t, toast, wireToast } from "./util.js";
const NEXT_THEME = { system: "light", light: "dark", dark: "system" };
export function initNavigation() {
    const toggle = document.querySelector("[data-nav-toggle]");
    const nav = document.getElementById("main-nav");
    if (toggle && nav) {
        toggle.addEventListener("click", () => {
            const open = !nav.classList.contains("open");
            nav.classList.toggle("open", open);
            toggle.setAttribute("aria-expanded", String(open));
        });
        nav.addEventListener("click", (e) => {
            if (e.target.closest("a")) {
                nav.classList.remove("open");
                toggle.setAttribute("aria-expanded", "false");
            }
        });
    }
    const menuButton = document.querySelector("[data-menu-button]");
    const menu = document.getElementById("user-menu");
    if (menuButton && menu) {
        const close = () => {
            menu.classList.remove("open");
            menuButton.setAttribute("aria-expanded", "false");
        };
        menuButton.addEventListener("click", (e) => {
            var _a;
            e.stopPropagation();
            const open = !menu.classList.contains("open");
            menu.classList.toggle("open", open);
            menuButton.setAttribute("aria-expanded", String(open));
            if (open)
                (_a = menu.querySelector("a, button")) === null || _a === void 0 ? void 0 : _a.focus();
        });
        document.addEventListener("click", (e) => {
            if (!menu.contains(e.target))
                close();
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && menu.classList.contains("open")) {
                close();
                menuButton.focus();
            }
        });
    }
}
export function initTheme() {
    const form = document.querySelector("[data-theme-form]");
    const button = document.querySelector("[data-theme-toggle]");
    if (!form || !button)
        return;
    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const next = button.value;
        document.documentElement.setAttribute("data-theme", next);
        button.value = NEXT_THEME[next];
        const label = `${t("theme_toggle")} (${t(`theme.${next}`)})`;
        button.setAttribute("aria-label", label);
        button.title = label;
        document.dispatchEvent(new CustomEvent("themechange"));
        const body = new FormData();
        body.set("theme", next);
        body.set("csrf_token", csrfToken());
        try {
            await fetch(form.action, { method: "POST", body, credentials: "same-origin", headers: { "X-Requested-With": "fetch" } });
        }
        catch {
            toast(t("network_error"), "error");
        }
    });
}
export function initToasts() {
    document.querySelectorAll("[data-toast]").forEach(wireToast);
}
export function initReveal() {
    const items = document.querySelectorAll(".reveal");
    if (prefersReducedMotion() || !("IntersectionObserver" in window)) {
        items.forEach((el) => el.classList.add("is-visible"));
        return;
    }
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-visible");
                observer.unobserve(entry.target);
            }
        });
    }, { rootMargin: "0px 0px -40px 0px", threshold: 0.05 });
    items.forEach((el, i) => {
        el.style.transitionDelay = `${Math.min(i % 6, 5) * 50}ms`;
        observer.observe(el);
    });
}
/** Elements carry their size as data attributes so no inline styles are needed (strict CSP). */
export function initSizes() {
    requestAnimationFrame(() => {
        document.querySelectorAll("[data-width]").forEach((el) => {
            el.style.width = `${el.dataset.width}%`;
        });
        document.querySelectorAll("[data-height]").forEach((el) => {
            el.style.height = `${el.dataset.height}%`;
        });
    });
}
function buildDialog(title, body, ok, danger) {
    const dialog = document.createElement("dialog");
    dialog.setAttribute("aria-labelledby", "confirm-title");
    dialog.innerHTML = `
    <div class="dialog-body"><h2 id="confirm-title"></h2><p class="muted mb-0"></p></div>
    <div class="dialog-foot">
      <button class="btn" type="button" value="cancel"></button>
      <button class="btn ${danger ? "btn-danger" : "btn-primary"}" type="button" value="ok"></button>
    </div>`;
    dialog.querySelector("h2").textContent = title;
    dialog.querySelector("p").textContent = body;
    dialog.querySelector('[value="cancel"]').textContent = t("cancel");
    dialog.querySelector('[value="ok"]').textContent = ok;
    document.body.appendChild(dialog);
    return dialog;
}
export function confirmDialog(title, body, ok, danger = true) {
    return new Promise((resolve) => {
        var _a, _b;
        if (typeof HTMLDialogElement === "undefined") {
            resolve(window.confirm(`${title}\n\n${body}`));
            return;
        }
        const dialog = buildDialog(title, body, ok, danger);
        const finish = (value) => {
            dialog.close();
            dialog.remove();
            resolve(value);
        };
        (_a = dialog.querySelector('[value="cancel"]')) === null || _a === void 0 ? void 0 : _a.addEventListener("click", () => finish(false));
        (_b = dialog.querySelector('[value="ok"]')) === null || _b === void 0 ? void 0 : _b.addEventListener("click", () => finish(true));
        dialog.addEventListener("cancel", (e) => {
            e.preventDefault();
            finish(false);
        });
        dialog.showModal();
        dialog.querySelector('[value="cancel"]').focus();
    });
}
export function initConfirmForms() {
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", async (e) => {
            if (form.dataset.confirmed === "1")
                return;
            e.preventDefault();
            if (!form.reportValidity())
                return;
            const ok = await confirmDialog(form.dataset.confirmTitle || "", form.dataset.confirmBody || "", form.dataset.confirmOk || t("confirm"));
            if (ok) {
                form.dataset.confirmed = "1";
                form.requestSubmit();
            }
        });
    });
}
export function initBusyForms() {
    document.querySelectorAll("form[data-busy-form]").forEach((form) => {
        form.addEventListener("submit", () => {
            window.setTimeout(() => {
                form.querySelectorAll('button[type="submit"]').forEach((b) => {
                    b.setAttribute("aria-busy", "true");
                    b.disabled = true;
                    b.insertAdjacentHTML("afterbegin", '<span class="spinner" aria-hidden="true"></span>');
                });
            }, 0);
        });
    });
}
export function initMisc() {
    document.querySelectorAll("[data-copy]").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(btn.dataset.copy || "");
                toast(t("copied"), "success");
            }
            catch {
                toast(t("copy_failed"), "error");
            }
        });
    });
    document.querySelectorAll("[data-print]").forEach((btn) => btn.addEventListener("click", () => window.print()));
    document.querySelectorAll("select[data-autosubmit]").forEach((sel) => {
        sel.addEventListener("change", () => { var _a; return (_a = sel.form) === null || _a === void 0 ? void 0 : _a.requestSubmit(); });
    });
    const summary = document.querySelector("[data-error-summary]");
    if (summary)
        summary.focus();
}
