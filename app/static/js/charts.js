// Small SVG charts: risk gauge and band donut.
import { pct, prefersReducedMotion, t } from "./util.js";
const SVG_NS = "http://www.w3.org/2000/svg";
function el(tag, attrs) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs))
        node.setAttribute(k, String(v));
    return node;
}
function arcPath(cx, cy, r, from, to) {
    // angles in [0, 1] along the upper semicircle, 0 = left, 1 = right
    const a0 = Math.PI * (1 - from);
    const a1 = Math.PI * (1 - to);
    const x0 = cx + r * Math.cos(a0);
    const y0 = cy - r * Math.sin(a0);
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy - r * Math.sin(a1);
    return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 0 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}
export function initGauges() {
    document.querySelectorAll("[data-gauge]").forEach((host) => {
        const p = Number(host.dataset.p);
        const high = Number(host.dataset.high);
        const medium = Number(host.dataset.medium);
        const svg = el("svg", { viewBox: "0 0 300 212", role: "img", "aria-label": `${t("gauge_label")}: ${pct(p)}` });
        const cx = 150;
        const cy = 150;
        const r = 118;
        svg.appendChild(el("path", { d: arcPath(cx, cy, r, 0, 1), class: "track", "stroke-width": 22, fill: "none", "stroke-linecap": "round" }));
        const zones = [
            [0, medium, "zone-low"],
            [medium, high, "zone-medium"],
            [high, 1, "zone-high"],
        ];
        zones.forEach(([a, b, cls]) => {
            svg.appendChild(el("path", { d: arcPath(cx, cy, r, a + 0.004, b - 0.004), class: cls, "stroke-width": 22, fill: "none", opacity: 0.9 }));
        });
        // threshold ticks
        [medium, high].forEach((v) => {
            const ang = Math.PI * (1 - v);
            svg.appendChild(el("line", {
                x1: cx + (r - 16) * Math.cos(ang), y1: cy - (r - 16) * Math.sin(ang),
                x2: cx + (r + 16) * Math.cos(ang), y2: cy - (r + 16) * Math.sin(ang),
                stroke: "var(--surface)", "stroke-width": 3,
            }));
        });
        const needle = el("line", { x1: cx, y1: cy, x2: cx, y2: cy - (r - 30), class: "needle" });
        needle.style.transform = "rotate(-90deg)";
        svg.appendChild(needle);
        svg.appendChild(el("circle", { cx, cy, r: 9, class: "hub" }));
        const value = el("text", { x: cx, y: cy + 44, "text-anchor": "middle", class: "value" });
        value.textContent = pct(p);
        svg.appendChild(value);
        const caption = el("text", { x: cx, y: cy + 62, "text-anchor": "middle", class: "caption" });
        caption.textContent = host.dataset.caption || "";
        svg.appendChild(caption);
        host.replaceChildren(svg);
        const angle = -90 + p * 180;
        if (prefersReducedMotion()) {
            needle.style.transform = `rotate(${angle}deg)`;
        }
        else {
            requestAnimationFrame(() => requestAnimationFrame(() => { needle.style.transform = `rotate(${angle}deg)`; }));
        }
    });
}
export function initDonuts() {
    document.querySelectorAll("svg[data-donut]").forEach((svg) => {
        const counts = JSON.parse(svg.dataset.donut || "{}");
        const total = Object.values(counts).reduce((a, b) => a + b, 0);
        if (!total)
            return;
        const r = 62;
        const circumference = 2 * Math.PI * r;
        let offset = 0;
        const anchor = svg.querySelector("text");
        ["high", "medium", "low"].forEach((band) => {
            const share = (counts[band] || 0) / total;
            if (share <= 0)
                return;
            const seg = el("circle", { cx: 84, cy: 84, r, class: `seg-${band}`, transform: "rotate(-90 84 84)" });
            const length = share * circumference;
            seg.setAttribute("stroke-dasharray", prefersReducedMotion() ? `${length} ${circumference}` : `0 ${circumference}`);
            seg.setAttribute("stroke-dashoffset", String(-offset));
            svg.insertBefore(seg, anchor);
            offset += length;
            if (!prefersReducedMotion()) {
                requestAnimationFrame(() => requestAnimationFrame(() => seg.setAttribute("stroke-dasharray", `${length} ${circumference}`)));
            }
        });
    });
}
