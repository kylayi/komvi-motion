// Membuat presentation/presentasi.pptx dengan gaya template BTN (krem + hijau, judul serif,
// banner miring, kartu berheader hijau, navigasi bagian di footer).
// Pemakaian: npm install pptxgenjs react-icons react react-dom sharp && node presentation/make_slides.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const lu = require("react-icons/lu");

const HERE = __dirname;
const ROOT = path.dirname(HERE);
const RES = path.join(ROOT, "results");
const A = path.join(HERE, "assets");

// ------------------------------------------------------------------ palet & tema
const COL = {
  cream: "FAF6EC", card: "FFFDF7", tint: "E9F0DC", tint2: "DCE8C8",
  green: "2F5D32", mid: "5E8C4A", sage: "A9C98B", ink: "1F2A1C", muted: "5A6655",
  line: "C9D6B5", warn: "C8643B",
};
const THEME = {
  name: "Komvi Motion (BTN style)", headFontFace: "Cambria", bodyFontFace: "Cambria",
  colors: { dk1: COL.ink, lt1: "FFFFFF", dk2: COL.green, lt2: COL.cream, accent1: COL.green,
    accent2: COL.mid, accent3: COL.sage, accent4: COL.warn, accent5: "C9A227", accent6: COL.muted,
    hlink: "1F5E8C", folHlink: "5A6655" },
};
const FONT = "Cambria";
const W = 13.333, H = 7.5;
const NAV = ["Pendahuluan", "Data & Metode", "Hasil", "Analisis", "Kesimpulan"];
let TOTAL = 0;

async function icon(name, color = "FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(lu[name], { color: "#" + color, size, strokeWidth: 1.8 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

function csv(file) {
  const split = (line) => {  // CSV sederhana dengan dukungan kolom ber-kutip
    const out = []; let cur = "", q = false;
    for (const ch of line.replace(/\r$/, "")) {
      if (ch === '"') q = !q;
      else if (ch === "," && !q) { out.push(cur); cur = ""; }
      else cur += ch;
    }
    out.push(cur);
    return out;
  };
  const [head, ...rows] = fs.readFileSync(file, "utf8").trim().split("\n");
  const keys = split(head);
  return rows.map((r) => Object.fromEntries(split(r).map((v, i) => [keys[i], v])));
}
const fmt = (v, d = 3) => Number(v).toFixed(d).replace(".", ",");

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "P02 Motion Detection & Object Tracking";
  pres.author = "Kelompok Komvi Motion";
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
  const C = pres.SchemeColor;
  const I = {};
  for (const n of ["LuScanEye", "LuZap", "LuSun", "LuEyeOff", "LuUsers", "LuTarget", "LuVideo", "LuLayers",
    "LuSquareDashed", "LuRoute", "LuGauge", "LuCircleCheck", "LuCpu", "LuLightbulb", "LuTriangleAlert",
    "LuPlay", "LuActivity", "LuWaypoints", "LuMoon", "LuPause", "LuCrosshair", "LuSlidersHorizontal",
    "LuBrain", "LuListChecks", "LuGraduationCap", "LuFootprints", "LuGitCompare", "LuTrendingUp",
    "LuDatabase", "LuClipboardCheck", "LuFilm", "LuTimer", "LuChartColumn", "LuSparkles"]) {
    I[n] = await icon(n, "FFFFFF");
    I[n + "_g"] = await icon(n, COL.green);
  }

  // -------------------------------------------------------------- layouts
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: COL.cream },
    objects: [
      { line: { x: 6.0, y: 0.72, w: 6.85, h: 0, line: { color: COL.green, width: 1 } } },
      { image: { data: I.LuScanEye_g, x: 10.25, y: 0.2, w: 0.42, h: 0.42, objectName: "brand icon" } },
      { text: { text: "Komvi Motion", options: { x: 10.72, y: 0.16, w: 2.2, h: 0.5, fontFace: FONT, fontSize: 19, bold: true, color: COL.green, margin: 0 } } },
      { rect: { x: 0.48, y: 0.98, w: 0.08, h: 0.78, fill: { color: COL.mid }, line: { color: COL.mid } } },
      { line: { x: 0.45, y: 6.93, w: 12.43, h: 0, line: { color: COL.green, width: 0.75 } } },
    ],
  });
  pres.defineSlideMaster({
    title: "COVER",
    background: { color: COL.cream },
    objects: [
      { line: { x: 8.7, y: 0.85, w: 4.15, h: 0, line: { color: COL.green, width: 1 } } },
      { image: { data: I.LuScanEye_g, x: 10.25, y: 0.3, w: 0.46, h: 0.46 } },
      { text: { text: "Komvi Motion", options: { x: 10.76, y: 0.26, w: 2.2, h: 0.55, fontFace: FONT, fontSize: 20, bold: true, color: COL.green, margin: 0 } } },
    ],
  });

  const slides = [];
  function content(section, sectionLabel, title) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
    s.addShape(pres.shapes.PARALLELOGRAM, { x: -0.5, y: 0.22, w: 6.6, h: 0.5, fill: { color: COL.green }, line: { color: COL.green }, objectName: "banner" });
    s.addText(sectionLabel.toUpperCase(), { x: 0.45, y: 0.22, w: 5.5, h: 0.5, fontFace: FONT, fontSize: 14, bold: true, color: "FFFFFF", charSpacing: 1, margin: 0, valign: "middle", isTextBox: true });
    s.addText(title, { x: 0.72, y: 0.92, w: 12.1, h: 0.9, fontFace: FONT, fontSize: 24, bold: true, color: COL.ink, valign: "middle", margin: 0, isTextBox: true });
    slides.push({ s, section });
    return s;
  }
  function footer(s, section, idx) {
    const active = NAV.indexOf(section);
    s.addShape(pres.shapes.PENTAGON, { x: 0.45, y: 7.03, w: 1.95, h: 0.34, fill: { color: COL.green }, line: { color: COL.green } });
    s.addText(NAV[active], { x: 0.5, y: 7.03, w: 1.75, h: 0.34, fontFace: FONT, fontSize: 11, bold: true, color: "FFFFFF", margin: 0, valign: "middle", isTextBox: true });
    const rest = NAV.filter((_, i) => i !== active).join("  |  ");
    s.addText("|  " + rest, { x: 2.55, y: 7.03, w: 7.5, h: 0.34, fontFace: FONT, fontSize: 11, color: COL.muted, margin: 0, valign: "middle", isTextBox: true });
    s.addShape(pres.shapes.LINE, { x: 11.75, y: 7.02, w: 0, h: 0.36, line: { color: COL.green, width: 0.75 } });
    s.addText(`${String(idx).padStart(2, "0")} / ${String(TOTAL).padStart(2, "0")}`, { x: 11.85, y: 7.03, w: 1.05, h: 0.34, fontFace: FONT, fontSize: 14, bold: true, color: COL.green, margin: 0, align: "right", valign: "middle", isTextBox: true });
  }
  function card(s, x, y, w, h, opts = {}) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: opts.fill || COL.card }, line: { color: COL.line, width: 0.75 },
      shadow: { type: "outer", color: "7A8A6A", opacity: 0.18, blur: 4, offset: 1.5, angle: 90 }, objectName: opts.name || "card" });
  }
  function pill(s, x, y, w, h, text, ic, sub) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: h / 2, fill: { color: COL.green }, line: { color: COL.green } });
    let tx = x + 0.2;
    if (ic) { s.addImage({ data: I[ic], x: x + 0.18, y: y + (h - 0.36) / 2, w: 0.36, h: 0.36 }); tx = x + 0.68; }
    const runs = [{ text, options: { bold: true, fontSize: 15, color: "FFFFFF", breakLine: !!sub } }];
    if (sub) runs.push({ text: sub, options: { fontSize: 11, color: "E9F0DC" } });
    s.addText(runs, { x: tx, y, w: w - (tx - x) - 0.1, h, fontFace: FONT, margin: 0, valign: "middle", isTextBox: true });
  }
  function iconCircle(s, ic, x, y, d = 0.62, fill = COL.tint2) {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
    s.addImage({ data: I[ic + "_g"], x: x + d * 0.2, y: y + d * 0.2, w: d * 0.6, h: d * 0.6 });
  }
  function checks(s, items, x, y, w, h, fs = 14) {
    const rows = items.length;
    const rh = h / rows;
    items.forEach((t, i) => {
      s.addImage({ data: I.LuCircleCheck_g, x, y: y + i * rh + (rh - 0.24) / 2 - 0.02, w: 0.24, h: 0.24 });
      s.addText(t, { x: x + 0.34, y: y + i * rh, w: w - 0.34, h: rh, fontFace: FONT, fontSize: fs, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
    });
  }
  function keyBanner(s, text, y = 6.28, ic = "LuTarget") {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.45, y, w: 12.43, h: 0.52, rectRadius: 0.26, fill: { color: COL.tint }, line: { color: COL.tint2 } });
    s.addImage({ data: I[ic + "_g"], x: 0.75, y: y + 0.1, w: 0.32, h: 0.32 });
    s.addText(text, { x: 1.2, y, w: 11.5, h: 0.52, fontFace: FONT, fontSize: 15, italic: true, bold: true, color: COL.green, margin: 0, valign: "middle", isTextBox: true });
  }
  function photo(s, file, x, y, w, h) {
    s.addImage({ path: file, x, y, w, h, rounding: false, sizing: { type: "cover", w, h }, objectName: path.basename(file) });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: COL.green, width: 1.25 } });
  }

  const M = csv(path.join(RES, "metrics.csv"));
  const get = (v, d, t) => M.find((r) => r.video.startsWith(v) && r.detector === d && r.tracker === t);
  const vids = ["v01", "v02", "v03", "v04", "v05", "v06", "v07", "v08", "v09", "v10"];
  TOTAL = 14;
  const chartBase = {
    catAxisLabelColor: COL.ink, valAxisLabelColor: COL.muted, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "D9DFCF", size: 0.5 }, catGridLine: { style: "none" },
    legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: COL.ink, titleFontFace: "+mn-lt", titleColor: COL.green, titleFontSize: 13,
    dataLabelFontFace: "+mn-lt", dataLabelFontSize: 9, dataLabelColor: COL.ink,
  };

  // ============================================================ 1. COVER
  pres.addSection({ title: "Pendahuluan" });
  {
    const s = pres.addSlide({ masterName: "COVER", sectionTitle: "Pendahuluan" });
    s.addShape(pres.shapes.PARALLELOGRAM, { x: -0.5, y: 0.3, w: 9.3, h: 0.55, fill: { color: COL.green }, line: { color: COL.green }, objectName: "banner" });
    s.addText("FINAL PROJECT COMPUTER VISION  •  P02  •  UNIVERSITAS PENDIDIKAN INDONESIA", { x: 0.45, y: 0.3, w: 8.4, h: 0.55, fontFace: FONT, fontSize: 14, bold: true, color: "FFFFFF", margin: 0, valign: "middle", isTextBox: true });
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.25, w: 0.1, h: 2.25, fill: { color: COL.mid }, line: { color: COL.mid } });
    s.addText([{ text: "Motion Detection", options: { breakLine: true } }, { text: "& Object Tracking" }], { x: 0.8, y: 1.15, w: 6.6, h: 1.6, fontFace: FONT, fontSize: 40, bold: true, color: COL.green, margin: 0, valign: "top", isTextBox: true });
    s.addText("Frame Differencing vs MOG2 • Centroid vs Lucas–Kanade", { x: 0.8, y: 2.8, w: 6.6, h: 0.45, fontFace: FONT, fontSize: 18, bold: true, color: COL.ink, margin: 0, isTextBox: true });
    s.addText("Deteksi dan pelacakan orang pada 10 video kamera statis", { x: 0.8, y: 3.25, w: 6.6, h: 0.4, fontFace: FONT, fontSize: 15, italic: true, color: COL.muted, margin: 0, isTextBox: true });
    card(s, 0.8, 3.9, 6.1, 1.95, { fill: COL.tint });
    s.addText("Disusun oleh", { x: 1.05, y: 4.0, w: 3, h: 0.35, fontFace: FONT, fontSize: 13, bold: true, color: COL.green, margin: 0, isTextBox: true });
    const names = [["2402756", "Aulia Aufa Zahron"], ["2402730", "Kaylla Asyifa"], ["2402905", "Muhammad Nur Kahfi"], ["2400867", "Reifana Muhamad Al Kindi"]];
    s.addTable(names.map(([n, m]) => [{ text: n, options: { bold: true, color: COL.green } }, { text: m }]), { x: 1.05, y: 4.38, w: 5.6, colW: [1.25, 4.35], rowH: 0.34, fontFace: FONT, fontSize: 14, color: COL.ink, border: { type: "none" }, margin: 0.02 });
    photo(s, path.join(A, "v06.jpg"), 7.35, 1.2, 5.5, 3.09);
    photo(s, path.join(A, "v10.jpg"), 7.35, 4.42, 2.68, 1.51);
    photo(s, path.join(A, "v08.jpg"), 10.17, 4.42, 2.68, 1.51);
    // strip statistik
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.45, y: 6.25, w: 9.3, h: 0.85, rectRadius: 0.42, fill: { color: COL.card }, line: { color: COL.line } });
    const stats = [["LuFilm", "10 video uji"], ["LuLayers", "40 eksperimen"], ["LuSquareDashed", "1.978 bbox GT"], ["LuGauge", "135–414 FPS"]];
    stats.forEach(([ic, t], i) => {
      const x = 0.75 + i * 2.27;
      s.addImage({ data: I[ic + "_g"], x, y: 6.45, w: 0.44, h: 0.44 });
      s.addText(t, { x: x + 0.54, y: 6.25, w: 1.65, h: 0.85, fontFace: FONT, fontSize: 14, bold: true, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
      if (i) s.addShape(pres.shapes.LINE, { x: x - 0.17, y: 6.43, w: 0, h: 0.5, line: { color: COL.line, width: 1 } });
    });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.95, y: 6.25, w: 2.93, h: 0.85, rectRadius: 0.42, fill: { color: COL.green }, line: { color: COL.green } });
    s.addImage({ data: I.LuGraduationCap, x: 10.2, y: 6.45, w: 0.44, h: 0.44 });
    s.addText([{ text: "Computer Vision", options: { breakLine: true, italic: true, fontSize: 12 } }, { text: "29 November 2026", options: { bold: true, fontSize: 15 } }], { x: 10.75, y: 6.25, w: 2.05, h: 0.85, fontFace: FONT, color: "FFFFFF", margin: 0, valign: "middle", isTextBox: true });
    s.addNotes("Pembukaan: perkenalkan kelompok dan topik P02 — deteksi gerakan dan pelacakan objek. Dua perbandingan utama: Frame Differencing vs MOG2, dan Centroid vs Centroid + Lucas-Kanade.");
  }

  // ============================================================ 2. LATAR & TUJUAN
  {
    const s = content("Pendahuluan", "Pendahuluan (Latar Belakang & Tujuan)", "Metode klasik ringan dan real-time, tetapi seberapa tangguh di kondisi lapangan?");
    s.addText("Pada kamera statis, objek bergerak dapat dipisahkan dari latar hanya dari perubahan piksel. Tantangannya ada pada kondisi nyata:", { x: 0.72, y: 1.95, w: 6.4, h: 0.75, fontFace: FONT, fontSize: 15, color: COL.ink, margin: 0, isTextBox: true });
    const ch = [["LuZap", "Kecepatan", "jalan pelan, cepat, lari (62–355 px/s)"], ["LuSun", "Pencahayaan", "lampu redup & lampu dimatikan/dinyalakan"], ["LuEyeOff", "Occlusion", "orang lewat di belakang penghalang"], ["LuUsers", "Multi-objek & diam", "berpapasan, menempel, berhenti 3 detik"]];
    ch.forEach(([ic, t, d], i) => {
      const y = 2.85 + i * 0.83;
      card(s, 0.72, y, 6.4, 0.7);
      iconCircle(s, ic, 0.85, y + 0.07, 0.56);
      s.addText([{ text: t + "  ", options: { bold: true, color: COL.green } }, { text: d, options: { color: COL.ink } }], { x: 1.55, y, w: 5.45, h: 0.7, fontFace: FONT, fontSize: 14, margin: 0, valign: "middle", isTextBox: true });
    });
    card(s, 7.45, 1.95, 5.43, 4.15);
    pill(s, 7.45, 1.95, 5.43, 0.62, "Tujuan Eksperimen", "LuTarget");
    checks(s, ["Bandingkan Frame Differencing vs MOG2 untuk deteksi gerakan & bounding box",
      "Bandingkan Centroid vs Centroid + Lucas–Kanade untuk tracking",
      "Ukur lintasan dan kecepatan objek (pixel/detik)",
      "Evaluasi kuantitatif: P/R/F1, error posisi, ID switch, FPS"], 7.7, 2.7, 4.95, 3.25, 14);
    keyBanner(s, "Pertanyaan utama: metode mana paling tangguh untuk tiap kondisi, dan mengapa?");
    s.addNotes("Latar belakang dan tujuan. Kami menguji empat tantangan: kecepatan, cahaya, occlusion, multi-objek/objek diam.");
  }

  // ============================================================ 3. DATASET
  pres.addSection({ title: "Data & Metode" });
  {
    const s = content("Data & Metode", "Data (10 Video Rekaman Sendiri)", "Sepuluh skenario mewakili variasi kecepatan, arah, multi-objek, occlusion, dan cahaya");
    const lab = [["v01", "Baseline", "jalan santai"], ["v02", "Kecepatan", "jalan cepat"], ["v03", "Kecepatan tinggi", "lari"], ["v04", "Perubahan arah", "putar balik"], ["v05", "Objek diam", "berhenti ±3 s"],
      ["v06", "Multi-objek", "2 orang berpapasan"], ["v07", "Objek menempel", "2 orang beriringan"], ["v08", "Occlusion", "di belakang tiang"], ["v09", "Cahaya rendah", "lampu redup"], ["v10", "Perubahan cahaya", "lampu mati/nyala"]];
    lab.forEach(([v, a, d], i) => {
      const cx = 0.45 + (i % 5) * 2.5, cy = 1.95 + Math.floor(i / 5) * 2.12;
      card(s, cx, cy, 2.38, 1.98);
      s.addImage({ path: path.join(A, v + ".jpg"), x: cx + 0.08, y: cy + 0.08, w: 2.22, h: 1.25, sizing: { type: "cover", w: 2.22, h: 1.25 } });
      s.addText([{ text: `${v} · ${a}`, options: { bold: true, color: COL.green, breakLine: true } }, { text: d, options: { color: COL.muted, fontSize: 11 } }], { x: cx + 0.12, y: cy + 1.36, w: 2.2, h: 0.58, fontFace: FONT, fontSize: 12.5, margin: 0, valign: "middle", isTextBox: true });
    });
    keyBanner(s, "30 fps • 720p–4K diproses di 640×360 • 2.591 frame • GT 1.978 bbox (semi-otomatis + keyframe manual)", 6.28, "LuDatabase");
    s.addNotes("Dataset: 10 video rekaman sendiri. Ground truth dibuat semi-otomatis dari background plate median lalu dicek visual; segmen sulit dilabel manual tiap 8–10 frame.");
  }

  // ============================================================ 4. PIPELINE
  {
    const s = content("Data & Metode", "Metode (Pipeline Sistem)", "Dari frame mentah menjadi lintasan, kecepatan, dan metrik dalam enam tahap");
    const steps = [["LuFilm", "Ekstraksi frame", "cv2.VideoCapture, resize 640×360, ROI dinding"], ["LuActivity", "Deteksi gerakan", "Frame Differencing atau MOG2"], ["LuLayers", "Morfologi", "opening 3×3, closing 25×25, dilasi"],
      ["LuSquareDashed", "Bounding box", "findContours, luas ≥ 1.500 px, gabung potongan"], ["LuWaypoints", "Tracking", "Centroid (T1) / Centroid + LK (T2)"], ["LuChartColumn", "Evaluasi", "lintasan, px/s, P/R/F1, FPS"]];
    steps.forEach(([ic, t, d], i) => {
      const x = 0.45 + i * 2.1, y = 2.1;
      card(s, x, y, 1.85, 2.75);
      s.addShape(pres.shapes.OVAL, { x: x + 0.53, y: y + 0.25, w: 0.8, h: 0.8, fill: { color: COL.green }, line: { color: COL.green } });
      s.addImage({ data: I[ic], x: x + 0.71, y: y + 0.43, w: 0.44, h: 0.44 });
      s.addText(String(i + 1), { x: x + 0.12, y: y + 0.12, w: 0.35, h: 0.35, fontFace: FONT, fontSize: 14, bold: true, color: COL.mid, margin: 0, isTextBox: true });
      s.addText(t, { x: x + 0.1, y: y + 1.15, w: 1.65, h: 0.45, fontFace: FONT, fontSize: 15, bold: true, color: COL.green, align: "center", margin: 0, valign: "middle", isTextBox: true });
      s.addText(d, { x: x + 0.12, y: y + 1.62, w: 1.61, h: 1.05, fontFace: FONT, fontSize: 12, color: COL.ink, align: "center", margin: 0, valign: "top", isTextBox: true });
      if (i < 5) s.addImage({ data: I.LuPlay_g, x: x + 1.88, y: y + 1.25, w: 0.2, h: 0.2 });
    });
    card(s, 0.45, 5.1, 12.43, 0.95, { fill: COL.tint });
    s.addText([{ text: "Eksperimen: ", options: { bold: true, color: COL.green } }, { text: "2 detektor × 2 tracker × 10 video = 40 run.  " }, { text: "Uji sensitivitas: ", options: { bold: true, color: COL.green } }, { text: "threshold & jarak frame FD, varThreshold & history MOG2, jarak asosiasi tracker." }],
      { x: 0.75, y: 5.1, w: 11.9, h: 0.95, fontFace: FONT, fontSize: 14, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
    keyBanner(s, "Satu pipeline, dua titik perbandingan: tahap 2 (detektor) dan tahap 5 (tracker)", 6.28, "LuGitCompare");
  }

  // ============================================================ 5. METODE 2x2
  {
    const s = content("Data & Metode", "Metode (Deteksi & Tracking)", "Dua detektor dan dua tracker yang dibandingkan");
    const boxes = [
      ["LuActivity", "Frame Differencing", "tanpa model latar", ["|G_t − G_(t−2)| > T, T = 25, blur 5×5", "cepat beradaptasi pada perubahan global", "objek diam menjadi tak terlihat"]],
      ["LuBrain", "MOG2", "Gaussian mixture per piksel", ["history 300, varThreshold 32", "bayangan (nilai 127) dibuang", "tahan objek diam & noise, rentan ghost"]],
      ["LuCrosshair", "T1 · Centroid", "nearest centroid", ["asosiasi greedy jarak ≤ 90 px", "track dihapus setelah 5 frame hilang", "sederhana dan paling cepat"]],
      ["LuWaypoints", "T2 · Centroid + LK", "optical flow Lucas–Kanade", ["titik Shi–Tomasi di dalam bbox", "prediksi posisi saat deteksi hilang", "track bertahan hingga 20 frame"]],
    ];
    boxes.forEach(([ic, t, sub, items], i) => {
      const x = 0.45 + (i % 2) * 6.3, y = 1.95 + Math.floor(i / 2) * 2.2;
      card(s, x, y, 6.13, 2.05);
      pill(s, x, y, 3.2, 0.62, t, ic);
      s.addText(sub, { x: x + 3.35, y, w: 2.65, h: 0.62, fontFace: FONT, fontSize: 13, italic: true, color: COL.muted, margin: 0, valign: "middle", isTextBox: true });
      checks(s, items, x + 0.3, y + 0.75, 5.6, 1.2, 14);
    });
    keyBanner(s, "Kecepatan: v = ‖c_t − c_(t−1)‖ × fps  [pixel/detik], dihaluskan moving average 9 frame", 6.4, "LuTimer");
  }

  // ============================================================ 6. EVALUASI
  {
    const s = content("Data & Metode", "Metode (Ground Truth & Metrik)", "Evaluasi kuantitatif terhadap anotasi bounding box per frame");
    card(s, 0.45, 1.95, 5.0, 4.15);
    pill(s, 0.45, 1.95, 5.0, 0.62, "Ground Truth", "LuClipboardCheck");
    checks(s, ["Background plate median seluruh video (beda dari detektor yang diuji)", "Verifikasi visual tiap video (lembar kontak)", "Segmen sulit dilabel manual tiap 8–10 frame + interpolasi", "Occlusion: bbox amodal (seluruh tubuh)"], 0.7, 2.7, 4.6, 3.25, 13.5);
    const rows = [["Metrik", "Definisi"], ["Precision / Recall / F1", "cocok bila IoU ≥ 0,3 dengan GT"], ["Position error", "jarak centroid track–GT (px)"], ["Track recall", "proporsi objek GT yang diikuti track"],
      ["ID switch", "pergantian ID pada satu objek GT"], ["Speed error", "|v_track − v_GT| (px/s)"], ["FPS", "frame / waktu deteksi + tracking"]];
    s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: i === 0 ? { bold: true, color: "FFFFFF", fill: { color: COL.green }, align: "center" } : { color: COL.ink, bold: j === 0, fill: { color: i % 2 ? COL.card : COL.tint } } }))),
      { x: 5.75, y: 1.95, w: 7.13, colW: [2.6, 4.53], rowH: 0.55, fontFace: FONT, fontSize: 14, valign: "middle", border: { type: "solid", color: COL.line, pt: 0.75 } });
    keyBanner(s, "IoU 0,3 dipakai karena bbox gerakan cenderung lebih longgar daripada bbox objek", 6.28, "LuSquareDashed");
  }

  // ============================================================ 7. HASIL RINGKAS
  pres.addSection({ title: "Hasil" });
  {
    const s = content("Hasil", "Hasil (Ringkasan 40 Eksperimen)", "F1 kedua detektor setara; perbedaannya ada pada presisi posisi, identitas, dan kecepatan");
    const big = [["0,865", "F1 deteksi MOG2", "FD 0,862"], ["15,2 px", "error posisi FD + Centroid", "MOG2 18,3 px"], ["0,914", "track recall MOG2 + LK", "Centroid 0,870"], ["414 FPS", "FD + Centroid", "semua ≥ 135 FPS"]];
    big.forEach(([v, l, sub], i) => {
      const x = 0.45 + i * 3.15;
      card(s, x, 1.95, 2.98, 1.6, { fill: COL.tint });
      s.addText(v, { x, y: 2.0, w: 2.98, h: 0.8, fontFace: FONT, fontSize: 34, bold: true, color: COL.green, align: "center", margin: 0, valign: "middle", isTextBox: true });
      s.addText([{ text: l, options: { bold: true, breakLine: true } }, { text: sub, options: { color: COL.muted, fontSize: 11 } }], { x: x + 0.1, y: 2.8, w: 2.78, h: 0.7, fontFace: FONT, fontSize: 13, color: COL.ink, align: "center", margin: 0, valign: "middle", isTextBox: true });
    });
    const S = csv(path.join(RES, "metrics_summary.csv"));
    const hdr = ["Detektor", "Tracker", "Precision", "Recall", "F1", "Pos. err (px)", "Track recall", "ID switch", "FPS"];
    const body = S.map((r) => [r.detector, r.tracker, fmt(r.micro_precision), fmt(r.micro_recall), fmt(r.micro_f1), fmt(r.mean_position_error, 1), fmt(r.mean_track_recall), fmt(r.mean_id_switches, 1), fmt(r.mean_fps, 0)]);
    s.addTable([hdr.map((c) => ({ text: c, options: { bold: true, color: "FFFFFF", fill: { color: COL.green } } })), ...body.map((r, i) => r.map((c, j) => ({ text: c, options: { fill: { color: i % 2 ? COL.tint : COL.card }, bold: j < 2 } })))],
      { x: 0.45, y: 3.8, w: 12.43, colW: [1.5, 1.7, 1.25, 1.2, 1.1, 1.5, 1.5, 1.33, 1.35], rowH: 0.43, fontFace: FONT, fontSize: 13, color: COL.ink, align: "center", valign: "middle", border: { type: "solid", color: COL.line, pt: 0.75 } });
    keyBanner(s, "Tracker tidak mengubah deteksi: P/R/F1 sama untuk detektor yang sama", 6.28, "LuSparkles");
  }

  // ============================================================ 8. FD vs MOG2
  {
    const s = content("Hasil", "Hasil (Frame Differencing vs MOG2)", "FD unggul saat objek terus bergerak; MOG2 unggul saat objek diam dan cahaya redup");
    card(s, 0.45, 1.95, 7.9, 4.15);
    s.addChart(pres.charts.BAR, [
      { name: "FrameDiff", labels: vids, values: vids.map((v) => +get(v, "FrameDiff", "Centroid").f1) },
      { name: "MOG2", labels: vids, values: vids.map((v) => +get(v, "MOG2", "Centroid").f1) },
    ], { x: 0.6, y: 2.05, w: 7.6, h: 3.95, barDir: "col", barGapWidthPct: 60, chartColors: [COL.green, COL.sage], showLegend: true, legendPos: "t",
      showTitle: true, title: "F1 deteksi per video (IoU ≥ 0,3)", valAxisMinVal: 0.4, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", ...chartBase });
    card(s, 8.6, 1.95, 4.28, 2.0);
    pill(s, 8.6, 1.95, 4.28, 0.55, "FD unggul", "LuActivity");
    checks(s, ["v01 baseline: 0,98 vs 0,93", "v04 putar balik: 0,95 vs 0,89", "v07 menempel: 0,83 vs 0,73"], 8.8, 2.55, 3.95, 1.3, 13);
    card(s, 8.6, 4.1, 4.28, 2.0);
    pill(s, 8.6, 4.1, 4.28, 0.55, "MOG2 unggul", "LuBrain");
    checks(s, ["v05 berhenti: 0,91 vs 0,77", "v09 redup: 0,83 vs 0,51", "v10 lampu berubah: 0,86 vs 0,85"], 8.8, 4.7, 3.95, 1.3, 13);
    keyBanner(s, "MOG2 rentan auto-exposure & ghost; FD kehilangan objek diam dan berkontras rendah", 6.28, "LuTriangleAlert");
  }

  // ============================================================ 9. Centroid vs LK
  {
    const s = content("Hasil", "Hasil (Centroid vs Centroid + Lucas–Kanade)", "Optical flow menjaga track tetap hidup saat deteksi hilang sesaat");
    card(s, 0.45, 1.95, 7.9, 4.15);
    s.addChart(pres.charts.BAR, [
      { name: "MOG2 + Centroid", labels: vids, values: vids.map((v) => +get(v, "MOG2", "Centroid").track_recall) },
      { name: "MOG2 + Centroid+LK", labels: vids, values: vids.map((v) => +get(v, "MOG2", "Centroid+LK").track_recall) },
    ], { x: 0.6, y: 2.05, w: 7.6, h: 3.95, barDir: "col", barGapWidthPct: 60, chartColors: [COL.sage, COL.green], showLegend: true, legendPos: "t",
      showTitle: true, title: "Track recall per video", valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", ...chartBase });
    const st = [["+0,044", "track recall rata² MOG2", "0,870 → 0,914"], ["+0,14", "track recall v09 redup", "0,80 → 0,94"], ["−34%", "FPS MOG2", "204 → 135 FPS"]];
    st.forEach(([v, l, sub], i) => {
      const y = 1.95 + i * 1.12;
      card(s, 8.6, y, 4.28, 1.0, { fill: COL.tint });
      s.addText(v, { x: 8.7, y, w: 1.5, h: 1.0, fontFace: FONT, fontSize: 26, bold: true, color: i === 2 ? COL.warn : COL.green, margin: 0, valign: "middle", align: "center", isTextBox: true });
      s.addText([{ text: l, options: { bold: true, breakLine: true } }, { text: sub, options: { color: COL.muted, fontSize: 12 } }], { x: 10.3, y, w: 2.5, h: 1.0, fontFace: FONT, fontSize: 13, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
    });
    card(s, 8.6, 5.31, 4.28, 0.79);
    s.addImage({ data: I.LuTriangleAlert_g, x: 8.75, y: 5.5, w: 0.38, h: 0.38 });
    s.addText("v06 berpapasan: ID switch MOG2 naik 4 → 8", { x: 9.25, y: 5.31, w: 3.55, h: 0.79, fontFace: FONT, fontSize: 13, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
    keyBanner(s, "Flow tanpa model penampilan tidak menyelesaikan ID tertukar pada objek yang bersilangan", 6.28, "LuWaypoints");
  }

  // ============================================================ 10. LINTASAN & KECEPATAN
  {
    const s = content("Hasil", "Hasil (Lintasan & Kecepatan)", "Urutan kecepatan pelan < cepat < lari tertangkap dalam ±15% dari GT");
    card(s, 0.45, 1.95, 7.2, 4.15);
    s.addImage({ path: path.join(RES, "plots", "v04_bolak_balik_position_speed.png"), x: 0.6, y: 2.03, w: 6.9, h: 3.99, sizing: { type: "contain", w: 6.9, h: 3.99 } });
    const rows = [["Video", "GT", "FD+C", "MOG2+LK"], ["v01 pelan", "62", "71", "68"], ["v02 cepat", "187", "179", "184"], ["v03 lari", "355", "307", "330"], ["v09 redup", "113", "531", "136"]];
    s.addText("Median kecepatan (pixel/detik)", { x: 7.95, y: 1.95, w: 4.9, h: 0.4, fontFace: FONT, fontSize: 14, bold: true, color: COL.green, margin: 0, isTextBox: true });
    s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: i === 0 ? { bold: true, color: "FFFFFF", fill: { color: COL.green } } : { fill: { color: i % 2 ? COL.card : COL.tint }, bold: j === 0, color: (i === 4 && j === 2) ? COL.warn : COL.ink } }))),
      { x: 7.95, y: 2.4, w: 4.93, colW: [1.53, 1.0, 1.1, 1.3], rowH: 0.45, fontFace: FONT, fontSize: 14, align: "center", valign: "middle", border: { type: "solid", color: COL.line, pt: 0.75 } });
    card(s, 7.95, 4.8, 4.93, 1.3, { fill: COL.tint });
    s.addText([{ text: "Grafik v04: ", options: { bold: true, color: COL.green } }, { text: "posisi-x naik, berhenti di tepi kanan (t ≈ 5 s), lalu turun. Lonjakan kecepatan muncul saat bbox terpotong tepi frame." }],
      { x: 8.15, y: 4.8, w: 4.6, h: 1.3, fontFace: FONT, fontSize: 13, color: COL.ink, margin: 0, valign: "middle", isTextBox: true });
    keyBanner(s, "Pada v09, mask FD terfragmentasi sehingga centroid melompat (kecepatan semu 531 px/s)", 6.28, "LuMoon");
  }

  // ============================================================ 11. SENSITIVITAS
  pres.addSection({ title: "Analisis" });
  {
    const s = content("Analisis", "Analisis (Sensitivitas Parameter)", "Threshold FD adalah parameter paling sensitif; MOG2 lebih stabil");
    const SW = csv(path.join(RES, "sweep_parameters.csv"));
    const fd = SW.filter((r) => r.component === "FrameDiff" && r.parameter === "thresh");
    const mg = SW.filter((r) => r.component === "MOG2" && r.parameter === "var_threshold");
    const lineOpts = (title) => ({ lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 8, chartColors: [COL.green, COL.warn], showLegend: true, legendPos: "t",
      showTitle: true, title, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", ...chartBase });
    card(s, 0.45, 1.95, 6.13, 4.15);
    s.addChart(pres.charts.LINE, [
      { name: "F1 10 video", labels: fd.map((r) => "T=" + r.value), values: fd.map((r) => +r.f1) },
      { name: "F1 v09 redup", labels: fd.map((r) => "T=" + r.value), values: fd.map((r) => +r.f1_v09) },
    ], { x: 0.6, y: 2.05, w: 5.83, h: 3.95, ...lineOpts("Frame Differencing: threshold T") });
    card(s, 6.75, 1.95, 6.13, 4.15);
    s.addChart(pres.charts.LINE, [
      { name: "F1 10 video", labels: mg.map((r) => String(r.value)), values: mg.map((r) => +r.f1) },
      { name: "F1 v09 redup", labels: mg.map((r) => String(r.value)), values: mg.map((r) => +r.f1_v09) },
    ], { x: 6.9, y: 2.05, w: 5.83, h: 3.95, ...lineOpts("MOG2: varThreshold") });
    keyBanner(s, "T = 10 menaikkan F1 v09 dari 0,52 ke 0,81 → perlu threshold adaptif terhadap kontras", 6.28, "LuSlidersHorizontal");
  }

  // ============================================================ 12. KEGAGALAN
  {
    const s = content("Analisis", "Analisis (Kasus Kegagalan)", "Kesalahan terbesar berasal dari kondisi scene, bukan noise acak");
    const cases = [["v05", "Objek diam", "selisih frame ≈ 0 → mask FD kosong, track terputus", "LuPause"], ["v07", "Objek menempel", "dua orang menjadi satu blob → FN & ID tertukar", "LuUsers"],
      ["v08", "Occlusion", "penghalang ikut bergeser → FP terbesar (FD 51, MOG2 78)", "LuEyeOff"], ["v09", "Cahaya rendah", "kontras setengah normal → FD 13 ID switch", "LuMoon"]];
    cases.forEach(([v, t, d, ic], i) => {
      const x = 0.45 + i * 3.15;
      card(s, x, 1.95, 2.98, 4.15);
      s.addImage({ path: path.join(A, v + ".jpg"), x: x + 0.1, y: 2.05, w: 2.78, h: 1.56, sizing: { type: "cover", w: 2.78, h: 1.56 } });
      iconCircle(s, ic, x + 0.15, 3.78, 0.56);
      s.addText(t, { x: x + 0.8, y: 3.78, w: 2.1, h: 0.56, fontFace: FONT, fontSize: 16, bold: true, color: COL.green, margin: 0, valign: "middle", isTextBox: true });
      s.addText(d, { x: x + 0.18, y: 4.45, w: 2.65, h: 1.5, fontFace: FONT, fontSize: 13.5, color: COL.ink, margin: 0, valign: "top", isTextBox: true });
    });
    keyBanner(s, "Batas mendasar metode berbasis gerakan: tidak bisa memisahkan dua objek yang bersentuhan", 6.28, "LuTriangleAlert");
  }

  // ============================================================ 13. KESIMPULAN
  pres.addSection({ title: "Kesimpulan" });
  {
    const s = content("Kesimpulan", "Kesimpulan & Pengembangan", "Tidak ada satu konfigurasi terbaik; pilih sesuai kondisi lapangan");
    const k = [["1", "Pipeline klasik", "F1 ≈ 0,86, error 15–19 px, 135–414 FPS: real-time di CPU"], ["2", "FD vs MOG2", "FD untuk objek bergerak & cahaya baik; MOG2 untuk objek diam & cahaya redup"], ["3", "Centroid vs +LK", "LK menaikkan track recall (0,870 → 0,914) dengan biaya FPS"]];
    k.forEach(([n, t, d], i) => {
      const y = 1.95 + i * 1.4;
      card(s, 0.45, y, 7.3, 1.25);
      s.addShape(pres.shapes.OVAL, { x: 0.65, y: y + 0.27, w: 0.72, h: 0.72, fill: { color: COL.green }, line: { color: COL.green } });
      s.addText(n, { x: 0.65, y: y + 0.27, w: 0.72, h: 0.72, fontFace: FONT, fontSize: 22, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true });
      s.addText([{ text: t, options: { bold: true, color: COL.green, fontSize: 16, breakLine: true } }, { text: d, options: { fontSize: 14, color: COL.ink } }], { x: 1.6, y, w: 6.0, h: 1.25, fontFace: FONT, margin: 0, valign: "middle", isTextBox: true });
    });
    card(s, 8.0, 1.95, 4.88, 4.05);
    pill(s, 8.0, 1.95, 4.88, 0.62, "Pengembangan", "LuTrendingUp");
    checks(s, ["Threshold adaptif terhadap kontras scene", "Kalman filter + Hungarian + fitur warna", "Pemisahan blob (watershed / detektor orang)", "Kompensasi exposure sebelum MOG2", "Kalibrasi kamera untuk kecepatan m/s"], 8.25, 2.7, 4.5, 3.2, 14);
    keyBanner(s, "Rekomendasi umum: MOG2 + Centroid+LK; perangkat terbatas & scene stabil: FD + Centroid", 6.28, "LuCircleCheck");
  }

  // ============================================================ 14. DEMO
  {
    const s = content("Kesimpulan", "Demo", "Demonstrasi aplikasi");
    photo(s, path.join(A, "v06.jpg"), 0.45, 1.95, 7.3, 4.1);
    card(s, 8.0, 1.95, 4.88, 4.1, { fill: COL.tint });
    pill(s, 8.0, 1.95, 4.88, 0.62, "Yang ditampilkan", "LuPlay");
    checks(s, ["demo/demo.mp4 (±2 menit): 10 skenario", "Tampilan 2×2: FD+Centroid, MOG2+LK, dan kedua mask", "Live: python src/main.py v06_dua_berpapasan", "Kode & hasil: github.com/kylayi/komvi-motion"], 8.25, 2.7, 4.5, 3.25, 14);
    keyBanner(s, "Terima kasih — sesi tanya jawab", 6.28, "LuSparkles");
  }

  slides.forEach(({ s, section }, i) => footer(s, section, i + 2));
  const out = path.join(HERE, "presentasi.pptx");
  await pres.writeFile({ fileName: out });
  // Opsional: tulis warna & font tema ke file (APPLY_THEME = path modul applyTheme).
  if (process.env.APPLY_THEME && fs.existsSync(process.env.APPLY_THEME)) {
    await require(process.env.APPLY_THEME).applyTheme(out, THEME);
  }
  console.log("->", out);
}

main().catch((e) => { console.error(e); process.exit(1); });
