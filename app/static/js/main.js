// Entry point: initialise only the features present on the current page.
import { initActions } from "./actions.js";
import { initDonuts, initGauges } from "./charts.js";
import { initCohort3D } from "./cohort3d.js";
import { initBusyForms, initConfirmForms, initMisc, initNavigation, initReveal, initSizes, initTheme, initToasts } from "./ui.js";
import { loadI18n } from "./util.js";
import { initWhatIf } from "./whatif.js";
import { initWizard } from "./wizard.js";
function boot() {
    document.documentElement.classList.remove("no-js");
    loadI18n();
    const steps = [
        initNavigation, initTheme, initToasts, initReveal, initSizes, initConfirmForms, initBusyForms, initMisc,
        initGauges, initDonuts, initWizard, initWhatIf, initActions, initCohort3D,
    ];
    for (const step of steps) {
        try {
            step();
        }
        catch (err) {
            // One failing widget must not break the rest of the page
            console.error("EduGuard UI init failed:", err);
        }
    }
}
if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", boot);
else
    boot();
