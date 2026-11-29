// Shared helpers: translations, number formatting, CSRF-aware fetch, toasts.
let data = { lang: "en", strings: {} };
export function loadI18n() {
    const el = document.getElementById("i18n-data");
    if (el && el.textContent) {
        try {
            data = JSON.parse(el.textContent);
        }
        catch {
            /* keep defaults */
        }
    }
}
export function lang() {
    return data.lang;
}
const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];
export function digits(value) {
    const text = String(value);
    return data.lang === "bn" ? text.replace(/[0-9]/g, (d) => BN_DIGITS[Number(d)]) : text;
}
export function pct(value, decimals = 0) {
    return digits(`${(value * 100).toFixed(decimals)}%`);
}
export function t(key, params = {}) {
    let node = data.strings;
    for (const part of key.split(".")) {
        if (node && typeof node === "object" && part in node) {
            node = node[part];
        }
        else {
            node = undefined;
            break;
        }
    }
    let text = typeof node === "string" ? node : key;
    for (const [name, value] of Object.entries(params)) {
        text = text.split(`{${name}}`).join(typeof value === "number" ? digits(value) : value);
    }
    return text;
}
export function csrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : "";
}
export async function postJSON(url, body) {
    const response = await fetch(url, {
        method: "POST",
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrfToken(),
            "X-Requested-With": "fetch",
        },
        body: JSON.stringify(body),
    });
    const payload = (await response.json().catch(() => ({})));
    if (!response.ok) {
        const error = new Error(payload.error || String(response.status));
        error.payload = payload;
        throw error;
    }
    return payload;
}
export function escapeHtml(value) {
    return value.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
export function prefersReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
export function icon(name) {
    return `<svg class="icon" aria-hidden="true"><use href="#${name}"/></svg>`;
}
export function bandBadge(band) {
    return `<span class="band band-${band}">${icon(`i-risk-${band}`)}${escapeHtml(t(`bands.${band}`))}</span>`;
}
export function toast(message, kind = "info") {
    const region = document.querySelector("[data-toasts]");
    if (!region)
        return;
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    el.setAttribute("data-toast", "");
    const iconName = kind === "success" ? "i-check" : kind === "info" ? "i-info" : "i-alert";
    el.innerHTML = `${icon(iconName)}<span>${escapeHtml(message)}</span><button type="button" aria-label="${escapeHtml(t("dismiss"))}" data-toast-close>${icon("i-x")}</button>`;
    region.appendChild(el);
    wireToast(el);
}
export function wireToast(el) {
    var _a;
    const remove = () => {
        el.classList.add("leaving");
        window.setTimeout(() => el.remove(), prefersReducedMotion() ? 0 : 260);
    };
    (_a = el.querySelector("[data-toast-close]")) === null || _a === void 0 ? void 0 : _a.addEventListener("click", remove);
    window.setTimeout(remove, 6000);
}
export function debounce(fn, wait) {
    let timer;
    return (...args) => {
        window.clearTimeout(timer);
        timer = window.setTimeout(() => fn(...args), wait);
    };
}
export function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
