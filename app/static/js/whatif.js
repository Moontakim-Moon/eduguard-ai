// What-if simulator: change a few modifiable inputs and see the simulated risk (nothing is saved).
import { bandBadge, debounce, digits, pct, postJSON, t } from "./util.js";
export function initWhatIf() {
    var _a;
    const form = document.querySelector("form[data-whatif]");
    if (!form)
        return;
    const baseEl = form.querySelector("[data-whatif-inputs]");
    if (!baseEl || !baseEl.textContent)
        return;
    const base = JSON.parse(baseEl.textContent);
    const baseP = Number(form.dataset.baseP);
    const url = form.dataset.url || "";
    const pEl = form.querySelector("[data-whatif-p]");
    const bandEl = form.querySelector("[data-whatif-band]");
    const deltaEl = form.querySelector("[data-whatif-delta]");
    const approved = form.querySelector('input[name="units_approved"]');
    const grade = form.querySelector('input[name="grade"]');
    const initial = new Map();
    form.querySelectorAll("input").forEach((i) => initial.set(i, i.type === "checkbox" ? i.checked : i.value));
    const outputs = () => {
        form.querySelectorAll("output[data-out]").forEach((out) => {
            const input = form.querySelector(`input[name="${out.dataset.out}"]`);
            if (!input)
                return;
            const value = Number(input.value);
            out.textContent = digits(out.dataset.out === "grade" ? (input.disabled ? "0.0" : value.toFixed(1)) : String(value));
        });
    };
    const collect = () => {
        const inputs = { ...base };
        form.querySelectorAll("input[name]").forEach((i) => {
            if (i.type === "checkbox")
                inputs[i.name] = i.checked ? 1 : 0;
            else if (!i.disabled)
                inputs[i.name] = Number(i.value);
        });
        if (inputs.units_approved === 0)
            inputs.grade = 0;
        return inputs;
    };
    const run = debounce(async () => {
        try {
            const result = await postJSON(url, { inputs: collect() });
            if (pEl)
                pEl.textContent = pct(result.p_dropout);
            if (bandEl)
                bandEl.innerHTML = bandBadge(result.risk_band);
            if (deltaEl) {
                const delta = result.p_dropout - baseP;
                if (Math.abs(delta) < 0.0005) {
                    deltaEl.className = "small";
                    deltaEl.textContent = t("whatif_same");
                }
                else {
                    deltaEl.className = `small ${delta > 0 ? "delta-up" : "delta-down"}`;
                    deltaEl.textContent = t(delta > 0 ? "whatif_up" : "whatif_down", { d: pct(Math.abs(delta), 1) });
                }
            }
        }
        catch {
            if (deltaEl) {
                deltaEl.className = "small";
                deltaEl.textContent = t("whatif_error");
            }
        }
    }, 180);
    form.addEventListener("input", (e) => {
        const target = e.target;
        if (target === approved && grade) {
            const zero = Number(approved.value) === 0;
            grade.disabled = zero;
        }
        outputs();
        run();
    });
    (_a = form.querySelector("[data-whatif-reset]")) === null || _a === void 0 ? void 0 : _a.addEventListener("click", () => {
        initial.forEach((value, input) => {
            if (input.type === "checkbox")
                input.checked = value;
            else
                input.value = value;
        });
        if (approved && grade)
            grade.disabled = Number(approved.value) === 0;
        outputs();
        run();
    });
    form.addEventListener("submit", (e) => e.preventDefault());
}
