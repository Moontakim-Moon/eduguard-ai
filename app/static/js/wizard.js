// Three-step assessment form with live validation and derived-feature preview.
import { digits, pct, t } from "./util.js";
function num(form, name) {
    const input = form.elements.namedItem(name);
    if (!input || input.value.trim() === "")
        return null;
    const value = Number(input.value.replace(",", "."));
    return Number.isFinite(value) ? value : null;
}
function fieldOf(control) {
    return control.closest(".field");
}
function setError(form, key, message) {
    var _a;
    const field = form.querySelector(`[data-field="${key}"]`) || fieldOf(form.querySelector(`#${key}`));
    if (!field)
        return;
    (_a = field.querySelector(".error[data-client]")) === null || _a === void 0 ? void 0 : _a.remove();
    const control = field.querySelector("input, select, textarea");
    if (message) {
        field.classList.add("has-error");
        const p = document.createElement("p");
        p.className = "error";
        p.dataset.client = "1";
        p.id = `${key}-cerror`;
        p.textContent = message;
        field.appendChild(p);
        control === null || control === void 0 ? void 0 : control.setAttribute("aria-invalid", "true");
        control === null || control === void 0 ? void 0 : control.setAttribute("aria-describedby", `${key}-hint ${key}-cerror`);
    }
    else if (!field.querySelector(".error:not([data-client])")) {
        field.classList.remove("has-error");
        control === null || control === void 0 ? void 0 : control.removeAttribute("aria-invalid");
    }
}
function validatePanel(form, panel) {
    let firstInvalid = null;
    const seen = new Set();
    panel.querySelectorAll("input[name], select[name]").forEach((control) => {
        const name = control.name;
        if (seen.has(name) || name === "csrf_token")
            return;
        seen.add(name);
        let message = null;
        if (control instanceof HTMLInputElement && control.type === "radio") {
            const checked = form.querySelector(`input[name="${name}"]:checked`);
            if (!checked)
                message = t("errors.required");
        }
        else if (control.required && control.value.trim() === "") {
            message = t("errors.required");
        }
        else if (control instanceof HTMLInputElement && control.type === "number" && !control.checkValidity()) {
            message = control.validity.stepMismatch ? t("errors.whole_number") : t("errors.out_of_range");
        }
        setError(form, name, message);
        if (message && !firstInvalid)
            firstInvalid = control;
    });
    if (panel.dataset.step === "3") {
        const enrolled = num(form, "units_enrolled");
        const checks = [];
        if (enrolled !== null) {
            for (const key of ["units_approved", "units_credited", "units_without_evaluations"]) {
                const v = num(form, key);
                if (v !== null)
                    checks.push([key, v > enrolled, t("errors.more_than_enrolled")]);
            }
        }
        const approved = num(form, "units_approved");
        const grade = num(form, "grade");
        if (approved !== null && grade !== null) {
            if (approved === 0 && grade !== 0)
                checks.push(["grade", true, t("errors.grade_without_approved")]);
            if (approved > 0 && grade < 9.5)
                checks.push(["grade", true, t("errors.grade_below_pass")]);
        }
        checks.forEach(([key, bad, msg]) => {
            if (bad) {
                setError(form, key, msg);
                if (!firstInvalid)
                    firstInvalid = form.querySelector(`#${key}`);
            }
        });
    }
    if (firstInvalid) {
        firstInvalid.focus();
        return false;
    }
    return true;
}
function updateDerived(form) {
    const enrolled = num(form, "units_enrolled");
    const approved = num(form, "units_approved");
    const without = num(form, "units_without_evaluations");
    const ratioEl = form.querySelector("[data-derived-ratio]");
    const shareEl = form.querySelector("[data-derived-share]");
    const noneEl = form.querySelector("[data-derived-none]");
    if (!ratioEl || !shareEl || !noneEl)
        return;
    if (enrolled === null) {
        ratioEl.textContent = shareEl.textContent = noneEl.textContent = "—";
        return;
    }
    ratioEl.textContent = enrolled > 0 && approved !== null ? pct(approved / enrolled) : enrolled === 0 ? digits("0%") : "—";
    shareEl.textContent = enrolled > 0 && without !== null ? pct(without / enrolled) : enrolled === 0 ? digits("0%") : "—";
    noneEl.textContent = enrolled === 0 ? t("yes") : t("no");
}
export function initWizard() {
    const form = document.querySelector("form[data-wizard]");
    if (!form)
        return;
    const panels = Array.from(form.querySelectorAll(".wizard-panel"));
    const steps = Array.from(form.querySelectorAll("[data-wizard-steps] li"));
    const prev = form.querySelector("[data-wizard-prev]");
    const next = form.querySelector("[data-wizard-next]");
    const submit = form.querySelector("[data-wizard-submit]");
    if (!prev || !next || !submit || panels.length !== 3)
        return;
    // Start on the first step that has a server-side error
    let current = 0;
    const errorPanel = panels.findIndex((p) => p.querySelector(".has-error"));
    if (errorPanel >= 0)
        current = errorPanel;
    const show = (index, focus) => {
        current = index;
        panels.forEach((p, i) => { p.hidden = i !== index; });
        steps.forEach((s, i) => {
            s.toggleAttribute("aria-current", i === index);
            if (i === index)
                s.setAttribute("aria-current", "step");
            s.classList.toggle("done", i < index);
        });
        prev.hidden = index === 0;
        next.hidden = index === panels.length - 1;
        submit.hidden = index !== panels.length - 1;
        if (focus) {
            const heading = panels[index].querySelector("h2");
            if (heading) {
                heading.tabIndex = -1;
                heading.focus();
            }
            panels[index].scrollIntoView({ block: "start", behavior: "smooth" });
        }
    };
    next.addEventListener("click", () => {
        if (validatePanel(form, panels[current]))
            show(current + 1, true);
    });
    prev.addEventListener("click", () => show(current - 1, true));
    form.addEventListener("submit", (e) => {
        for (let i = 0; i < panels.length; i++) {
            if (!validatePanel(form, panels[i])) {
                e.preventDefault();
                show(i, false);
                validatePanel(form, panels[i]);
                return;
            }
        }
    });
    form.addEventListener("input", (e) => {
        const target = e.target;
        if (target.name)
            setError(form, target.name, null);
        updateDerived(form);
    });
    form.addEventListener("change", (e) => {
        const target = e.target;
        if (target.name)
            setError(form, target.name, null);
    });
    document.querySelectorAll("[data-error-link]").forEach((link) => {
        link.addEventListener("click", (e) => {
            const key = link.dataset.errorLink || "";
            const control = form.querySelector(`#${key}, [name="${key}"]`);
            const panelIndex = panels.findIndex((p) => control && p.contains(control));
            if (panelIndex >= 0) {
                e.preventDefault();
                show(panelIndex, false);
                control === null || control === void 0 ? void 0 : control.focus();
            }
        });
    });
    updateDerived(form);
    show(current, false);
}
