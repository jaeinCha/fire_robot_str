// Build the 5-minute talk: node presentation/build_slides.js
// Assets come from presentation/make_assets.py (run that first).
const path = require("path");
const pptxgen = require("pptxgenjs");
// applyTheme writes THEME's colors into the deck; set PPTX_APPLY_THEME to the pptx skill's
// scripts/apply_theme.js. Without it the deck still builds with Office's default palette.
let applyTheme = null;
try { ({ applyTheme } = require(process.env.PPTX_APPLY_THEME)); }
catch (e) { console.warn("PPTX_APPLY_THEME not set or not found: theme colors not applied"); }

const A = (f) => path.join(__dirname, "assets", f);
const OUT = path.join(__dirname, "slides.pptx");

const THEME = {
  name: "Ember",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2328", lt1: "FFFFFF", dk2: "4A505A", lt2: "F3F1EE",
    accent1: "C8441B", accent2: "1757AC", accent3: "6B7280",
    accent4: "E9A23B", accent5: "2B7A78", accent6: "8C2F39",
    hlink: "1757AC", folHlink: "6B7280",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.author = "Jaein Cha";
pres.title = "Stochastic Thermal Response of a Robot in a Fire Environment";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---- layouts -------------------------------------------------------------
pres.defineSlideMaster({
  title: "DARK_TITLE",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.35, w: 8.6, h: 1.6,
        fontSize: 36, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.15, w: 8.6, h: 1.5,
        fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
        fontSize: 28, bold: true, color: C.text1, valign: "middle" }, text: "" } },
    { text: { text: "J. Cha  ·  NERS 590  ·  Fall 2026", options: { x: 0.5, y: 5.2, w: 5, h: 0.3,
        fontSize: 10, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});
pres.defineSlideMaster({
  title: "DARK_CLOSING",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
        fontSize: 28, bold: true, color: C.background1, valign: "middle" }, text: "" } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: "B8BCC4", align: "right" },
});

// ---- helpers -------------------------------------------------------------
// "T_s", "tau_{th}", "t_{f,det}" -> text runs with real subscripts
function sub(str, opts = {}) {
  const runs = [];
  const re = /_(\{[^}]*\}|[A-Za-z0-9η]+)/g;
  let last = 0, m;
  while ((m = re.exec(str))) {
    if (m.index > last) runs.push({ text: str.slice(last, m.index), options: { ...opts } });
    runs.push({ text: m[1].replace(/[{}]/g, ""), options: { ...opts, subscript: true } });
    last = re.lastIndex;
  }
  if (last < str.length) runs.push({ text: str.slice(last), options: { ...opts } });
  return runs;
}
// paragraphs: [[str, opts], ...] -> runs with breakLine at each paragraph end
// Paragraph-level options (bullet, indent, align) go on the first run only: pptxgenjs starts a
// new paragraph at every run that carries them, which would split lines at each subscript.
const PARA_KEYS = ["bullet", "indentLevel", "align", "paraSpaceBefore", "paraSpaceAfter"];
function paras(list, paraDefaults = {}) {
  const out = [];
  list.forEach(([str, opts0 = {}], i) => {
    const opts = { ...paraDefaults, ...opts0 };
    const runOpts = Object.fromEntries(Object.entries(opts).filter(([k]) => !PARA_KEYS.includes(k)));
    const paraOpts = Object.fromEntries(Object.entries(opts).filter(([k]) => PARA_KEYS.includes(k)));
    const r = sub(str, runOpts);
    r[0].options = { ...r[0].options, ...paraOpts };
    if (!paraOpts.bullet) r[0].options.bullet = false;
    if (i < list.length - 1) r[r.length - 1].options.breakLine = true;
    out.push(...r);
  });
  return out;
}

function statCard(slide, { x, y, w, h, big, label, name }) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    fill: { color: C.background2 }, line: { type: "none" }, objectName: `${name} card` });
  slide.addText(sub(big), { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: h * 0.5, fontSize: 30, bold: true,
    color: C.accent1, fontFace: THEME.headFontFace, valign: "bottom", margin: 0,
    isTextBox: true, objectName: `${name} value` });
  slide.addText(sub(label), { x: x + 0.2, y: y + h * 0.55, w: w - 0.4, h: h * 0.4, fontSize: 13,
    color: C.text2, valign: "top", margin: 0, isTextBox: true, objectName: `${name} label` });
}

function caption(slide, text, y = 4.85) {
  slide.addText(text, { x: 0.5, y, w: 9.0, h: 0.3, fontSize: 10, italic: true,
    color: C.accent3, margin: 0, isTextBox: true, objectName: "source note" });
}

// ---- 1. title ------------------------------------------------------------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Introduction" });
s.addText("Stochastic Thermal Response of a Robot in a Fire Environment", { placeholder: "title" });
s.addText([
  { text: "Jaein Cha", options: { bold: true, breakLine: true } },
  { text: "Department of Robotics, University of Michigan", options: { breakLine: true } },
  { text: "NERS 590 · Stochastic Dynamics of Complex Systems · December 2026",
    options: { color: C.accent4 } },
], { placeholder: "body" });
s.addNotes(
  "(~15 s) I'm Jaein Cha from Robotics. My project asks how long a robot can stay inside a fire " +
  "when the heat it receives is random rather than steady.");

// ---- 2. problem and model ------------------------------------------------
pres.addSection({ title: "Model" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Model" });
s.addText("How long can a robot stay in a fire?", { placeholder: "title" });
// network sketch: fire -> shell -> electronics
const nodes = [
  { x: 0.5, label: [["Fire flux"], ["q̄ + η(t)"]], fill: C.accent1, txt: C.background1 },
  { x: 2.35, label: [["Shell"], ["T_s"]], fill: C.background2, txt: C.text1 },
  { x: 4.2, label: [["Electronics"], ["T_e ≥ 52 °C: fail"]], fill: C.background2, txt: C.text1 },
];
nodes.forEach((n, i) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: n.x, y: 1.3, w: 1.55, h: 0.95, rectRadius: 0.08,
    fill: { color: n.fill }, line: { type: "none" }, objectName: `node ${i + 1}` });
  s.addText(paras(n.label), { x: n.x, y: 1.3, w: 1.55, h: 0.95, fontSize: 13, bold: true,
    color: n.txt, align: "center", valign: "middle", margin: 2, isTextBox: true,
    objectName: `node ${i + 1} label` });
});
[[2.05, "A_s"], [3.9, "R"]].forEach(([x, lab], i) => {
  s.addShape(pres.shapes.LINE, { x, y: 1.775, w: 0.3, h: 0, line: { color: C.text2, width: 1.5,
    endArrowType: "triangle" }, objectName: `arrow ${i + 1}` });
});
s.addImage({ path: A("eq_model.png"), x: 0.5, y: 2.55, w: 5.25, h: 5.25 / 2.845,
  altText: "Model equations: two-node thermal network driven by an Ornstein-Uhlenbeck heat flux",
  objectName: "model equations" });
// parameter card
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.2, y: 1.3, w: 3.3, h: 3.35, rectRadius: 0.08,
  fill: { color: C.background2 }, line: { type: "none" }, objectName: "parameter card" });
s.addText(paras([
  ["Base case (live-fire training)", { bold: true, color: C.text1 }],
  ["q̄ = 2.4, σ = 1.4 kW/m²", { bullet: true }],
  ["T_g = 150 °C hot gas", { bullet: true }],
  ["T_{crit} = 52 °C battery limit", { bullet: true }],
  ["τ_η swept 1 s – 1 h (not measured)", { bullet: true }],
  ["Linear Itô SDE → exact Gaussian solution", { bold: true, color: C.accent1 }],
], { paraSpaceAfter: 6 }), { x: 6.4, y: 1.45, w: 2.95, h: 3.1, fontSize: 14, color: C.text2, valign: "top", margin: 0, isTextBox: true, objectName: "parameter list" });
caption(s, "Flux: Willi et al., Fire Technol. 52, 1667 (2016), Table 4 · Limit: Bandhauer et al., " +
  "J. Electrochem. Soc. 158, R1 (2011), Table I");
s.addNotes(
  "(~60 s) The robot is two thermal masses: an aluminum shell that faces the fire, and the " +
  "electronics inside, connected by a thermal resistance. The fire's heat flux is a mean plus an " +
  "Ornstein-Uhlenbeck fluctuation with size sigma and correlation time tau-eta. The mean and spread " +
  "come from heat-flux measurements on firefighters in live-fire training, 2.4 plus or minus 1.4 " +
  "kilowatts per square meter. Failure is the electronics reaching 52 degrees, the upper operating " +
  "target for lithium-ion packs. Nobody has measured tau-eta, so I sweep it from one second to an " +
  "hour. Because the system is a linear Ito SDE with additive noise, the Fokker-Planck solution is " +
  "exactly Gaussian, which gives me an exact reference for the simulation.\n\n" +
  "Sources (not read aloud):\n" +
  "Flux mean and std: Willi, Horn, Madrzykowski, \"Characterizing a Firefighter's Immediate Thermal " +
  "Environment in Live-Fire Training Scenarios,\" Fire Technology 52, 1667 (2016), Table 4. " +
  "DOI: 10.1007/s10694-015-0555-1\n" +
  "52 C limit: Bandhauer, Garimella, Fuller, \"A Critical Review of Thermal Issues in Lithium-Ion " +
  "Batteries,\" J. Electrochem. Soc. 158, R1 (2011), Table I. DOI: 10.1149/1.3515880");

// ---- 3. validation -------------------------------------------------------
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Simulation matches the exact solution", { placeholder: "title" });
s.addImage({ path: A("fig1_paths.png"), x: 0.5, y: 1.2, w: 5.5, h: 5.5 / 1.478,
  altText: "Sample paths of electronics temperature with exact mean and two-standard-deviation band",
  objectName: "figure 1" });
statCard(s, { x: 6.4, y: 1.25, w: 3.1, h: 1.05, big: "4 / 4", label: "validation checks pass",
  name: "checks" });
statCard(s, { x: 6.4, y: 2.5, w: 3.1, h: 1.05, big: "1.00", label: "observed weak order of Euler–Maruyama",
  name: "order" });
statCard(s, { x: 6.4, y: 3.75, w: 3.1, h: 1.05, big: "12.4 min", label: "deterministic failure time t_{f,det}",
  name: "tdet" });
s.addNotes(
  "(~45 s) I simulate ten thousand paths with Euler-Maruyama. Gray lines are sample paths, the " +
  "blue band is the exact mean plus or minus two standard deviations, and the dashed line is the " +
  "steady-heat curve. Four checks pass: the zero-noise limit, mean and variance against the exact " +
  "moments, the noise statistics, and convergence at the expected weak order of one. With steady " +
  "heat the electronics hit 52 degrees at 12.4 minutes.");

// ---- 4. coin flip --------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("The steady-heat prediction is a coin flip", { placeholder: "title" });
s.addImage({ path: A("fig3_survival.png"), x: 0.5, y: 1.2, w: 5.4, h: 5.4 / 1.428,
  altText: "Survival curves for correlation times from 1 second to 1 hour, all crossing one half at the deterministic failure time",
  objectName: "figure 3" });
statCard(s, { x: 6.3, y: 1.25, w: 3.2, h: 1.3, big: "≥ ½",
  label: "chance of failing before t_{f,det}, for any noise level", name: "half" });
s.addText(paras([
  ["Linear model + zero-mean noise ⇒ mean T_e is exactly the deterministic curve", { bullet: true }],
  ["Spread grows with τ_η: std of t_f from 0.1 to 2.6 min", { bullet: true }],
], { paraSpaceAfter: 8 }), { x: 6.3, y: 2.8, w: 3.2, h: 2.0, fontSize: 14, color: C.text2, valign: "top", margin: 0, isTextBox: true, objectName: "coin flip notes" });
s.addNotes(
  "(~60 s) These are survival curves: the probability the robot is still working at time t. " +
  "Every curve passes through one half at the deterministic failure time. That's exact, not a " +
  "coincidence: because the model is linear and the noise has zero mean, the mean temperature is " +
  "the deterministic curve, so at that moment the temperature is a Gaussian centered on the limit. " +
  "Half the robots are already past it. So the usual single number is a median, not a safe " +
  "estimate. What tau-eta changes is the width: fast flicker gives a sharp drop, slow drifts " +
  "spread failures over several minutes.");

// ---- 5. risk map ---------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText(sub("Risk is set by τ_η / τ_{th}"), { placeholder: "title" });
s.addImage({ path: A("fig4_risk.png"), x: 0.5, y: 1.1, w: 3.95, h: 3.95 / 1.024,
  altText: "Heatmaps of pull-back margin and probability of failing 20 percent early over noise size and correlation time ratio",
  objectName: "figure 4" });
statCard(s, { x: 4.9, y: 1.25, w: 2.2, h: 1.3, big: "≈ 2%", label: "pull-back margin, fast flicker",
  name: "fast" });
statCard(s, { x: 7.3, y: 1.25, w: 2.2, h: 1.3, big: "26%", label: "pull-back margin, slow drift",
  name: "slow" });
s.addText(paras([
  ["Robot = low-pass filter, τ_{th} = 61 min", { bold: true, color: C.text1 }],
  ["Flicker (τ_η ≪ τ_{th}) is averaged out", { bullet: true }],
  ["Slow drift (τ_η → τ_{th}) reaches the electronics", { bullet: true }],
  ["Same σ: harmless as flicker, costly as drift", { bullet: true }],
], { paraSpaceAfter: 6 }), { x: 4.9, y: 2.8, w: 4.6, h: 2.0, fontSize: 14, color: C.text2, valign: "top", margin: 0, isTextBox: true, objectName: "risk notes" });
s.addNotes(
  "(~70 s) Here is the operational answer across noise size and the ratio of tau-eta to the " +
  "robot's slowest thermal time constant, 61 minutes. The top panel is the pull-back margin: how " +
  "much earlier than the deterministic time the robot must leave to survive with 95 percent " +
  "probability. For fast flicker it's about 2 percent; when the fluctuation time approaches the " +
  "robot's time constant it reaches 26 percent. The bottom panel is the chance of failing 20 " +
  "percent early, which is essentially zero until tau-eta is about a hundredth of tau-th. The robot " +
  "acts as a low-pass filter, so the same noise amplitude is harmless as flicker and costly as a slow drift.");

// ---- 6. takeaways --------------------------------------------------------
pres.addSection({ title: "Conclusion" });
s = pres.addSlide({ masterName: "DARK_CLOSING", sectionTitle: "Conclusion" });
s.addText("Takeaways", { placeholder: "title" });
const points = [
  ["1", "A single failure time is a median: the robot fails before it half the time"],
  ["2", "The safety margin is set by τ_η / τ_{th}, from ≈2% for flicker to 26% for slow drift"],
  ["3", "A survival curve turns one margin into a risk level an operator can choose"],
];
points.forEach(([n, t], i) => {
  const y = 1.3 + i * 0.85;
  s.addShape(pres.shapes.OVAL, { x: 0.5, y, w: 0.55, h: 0.55, fill: { color: C.accent1 },
    line: { type: "none" }, objectName: `point ${n} marker` });
  s.addText(n, { x: 0.5, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1,
    align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `point ${n} number` });
  s.addText(sub(t), { x: 1.3, y: y - 0.05, w: 8.2, h: 0.65, fontSize: 18, color: C.background1,
    valign: "middle", margin: 0, isTextBox: true, objectName: `point ${n} text` });
});
s.addText([
  { text: "Limits: ", options: { bold: true, color: C.accent4 } },
  { text: "correlation time τ not measured; Gaussian flux can go negative (4%); no surface radiation (conservative).",
    options: { breakLine: true } },
  { text: "Next: ", options: { bold: true, color: C.accent4 } },
  { text: "onboard estimation and risk-aware retreat planning.", options: { breakLine: true } },
  { text: "Code: github.com/jaeinCha/fire_robot_str", options: { color: "B8BCC4" } },
], { x: 0.5, y: 3.95, w: 9.0, h: 1.15, fontSize: 14, color: C.background2, valign: "top",
  paraSpaceAfter: 4, margin: 0, isTextBox: true, objectName: "limits and next steps" });
s.addNotes(
  "(~40 s) Three takeaways. First, a single predicted failure time is a median, so the robot " +
  "fails before it half the time. Second, how much margin you need depends on the fire's " +
  "correlation time relative to the robot's thermal time constant. Third, a survival curve lets " +
  "an operator pick a risk level instead of a fixed margin. The main limitation is that the " +
  "correlation time hasn't been measured; next steps are onboard estimation and risk-aware " +
  "retreat planning. Thank you.");

// ---- write ---------------------------------------------------------------
// pptxgenjs writes an <a:pPr> before every run of a multi-run paragraph (e.g. around subscripts);
// OOXML allows one, as the paragraph's first child. Keep the first (it carries the bullet).
async function fixParagraphProps(file) {
  const fs = require("fs");
  const JSZip = require("jszip");
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const pPr = /<a:pPr\b(?:[^>]*\/>|[^>]*>[\s\S]*?<\/a:pPr>)/g;
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
    const xml = await zip.file(name).async("string");
    const fixed = xml.replace(/<a:p>([\s\S]*?)<\/a:p>/g, (para, body) => {
      let seen = false;
      return "<a:p>" + body.replace(pPr, (m) => (seen ? "" : ((seen = true), m))) + "</a:p>";
    });
    zip.file(name, fixed);
  }
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await fixParagraphProps(OUT);
  if (applyTheme) await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
