// Shared helpers: translations, number formatting, CSRF-aware fetch, toasts.

interface I18nData {
  lang: "en" | "bn";
  strings: Record<string, unknown>;
}

let data: I18nData = { lang: "en", strings: {} };

export function loadI18n(): void {
  const el = document.getElementById("i18n-data");
  if (el && el.textContent) {
    try {
      data = JSON.parse(el.textContent) as I18nData;
    } catch {
      /* keep defaults */
    }
  }
}

export function lang(): "en" | "bn" {
  return data.lang;
}

const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];

export function digits(value: string | number): string {
  const text = String(value);
  return data.lang === "bn" ? text.replace(/[0-9]/g, (d) => BN_DIGITS[Number(d)]) : text;
}

export function pct(value: number, decimals = 0): string {
  return digits(`${(value * 100).toFixed(decimals)}%`);
}

export function t(key: string, params: Record<string, string | number> = {}): string {
  let node: unknown = data.strings;
  for (const part of key.split(".")) {
    if (node && typeof node === "object" && part in (node as Record<string, unknown>)) {
      node = (node as Record<string, unknown>)[part];
    } else {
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

export function csrfToken(): string {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="csrf-token"]');
  return meta ? meta.content : "";
}

export async function postJSON<T>(url: string, body: unknown): Promise<T> {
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
  const payload = (await response.json().catch(() => ({}))) as T & { error?: string };
  if (!response.ok) {
    const error = new Error(payload.error || String(response.status)) as Error & { payload?: unknown };
    error.payload = payload;
    throw error;
  }
  return payload;
}

export function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] as string));
}

export function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function icon(name: string): string {
  return `<svg class="icon" aria-hidden="true"><use href="#${name}"/></svg>`;
}

export function bandBadge(band: string): string {
  return `<span class="band band-${band}">${icon(`i-risk-${band}`)}${escapeHtml(t(`bands.${band}`))}</span>`;
}

export function toast(message: string, kind: "success" | "error" | "info" | "warning" = "info"): void {
  const region = document.querySelector<HTMLElement>("[data-toasts]");
  if (!region) return;
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.setAttribute("data-toast", "");
  const iconName = kind === "success" ? "i-check" : kind === "info" ? "i-info" : "i-alert";
  el.innerHTML = `${icon(iconName)}<span>${escapeHtml(message)}</span><button type="button" aria-label="${escapeHtml(
    t("dismiss"),
  )}" data-toast-close>${icon("i-x")}</button>`;
  region.appendChild(el);
  wireToast(el);
}

export function wireToast(el: HTMLElement): void {
  const remove = (): void => {
    el.classList.add("leaving");
    window.setTimeout(() => el.remove(), prefersReducedMotion() ? 0 : 260);
  };
  el.querySelector("[data-toast-close]")?.addEventListener("click", remove);
  window.setTimeout(remove, 6000);
}

export function debounce<A extends unknown[]>(fn: (...args: A) => void, wait: number): (...args: A) => void {
  let timer: number | undefined;
  return (...args: A) => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => fn(...args), wait);
  };
}

export function cssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
