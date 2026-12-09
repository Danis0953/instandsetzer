/* Instandsetzer – Oberfläche. Spricht nur mit /api. */
"use strict";
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const GRUENDE = ["Taxametertausch", "Tarifprogrammierung", "Gerätekonstante eingestellt",
  "Impulsgeber getauscht", "Zeit/Datum korrigiert", "Sonstige Wartungsarbeiten"];
const STEPS = ["fahrzeug", "geraet", "arbeit", "pruefen", "unterschrift"];
const FIELD_STEP = { kennzeichen: "fahrzeug", fin: "fahrzeug", verwender_name: "fahrzeug", verwender_anschrift: "fahrzeug",
  fin_format: "fahrzeug", messgeraeteart: "geraet", hersteller: "geraet", typ: "geraet", fabrik_nr: "geraet", baujahr: "geraet", zulassung: "geraet",
  name7: "unterschrift", sig7_png: "unterschrift", name11: "unterschrift", sig11_png: "unterschrift" };

let bericht = null;          // aktueller Bericht (vom Server)
let settings = {};
let pads = {};
let aktuellerScreen = null;

// ---------- Hilfen ----------
async function api(method, url, body, isForm, signal) {
  const opt = { method, headers: {}, signal };
  if (body !== undefined) {
    if (isForm) opt.body = body; else { opt.body = JSON.stringify(body); opt.headers["Content-Type"] = "application/json"; }
  }
  const r = await fetch(url, opt);
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : null;
  if (!r.ok) { const e = new Error(typeof data?.detail === "string" ? data.detail : "Fehler " + r.status); e.status = r.status; e.data = data; throw e; }
  return data;
}
function toast(text, fehler) {
  const t = $("#toast"); t.textContent = text; t.classList.toggle("fehler", !!fehler); t.classList.remove("hidden");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.add("hidden"), fehler ? 6000 : 3000);
}
function busy(on, text, abbrechen) {
  $("#busy-text").textContent = text || "Bitte warten …";
  $("#busy").classList.toggle("hidden", !on);
  $("#busy-abbrechen").classList.toggle("hidden", !abbrechen);
  $("#busy-abbrechen").onclick = abbrechen || null;
}
function jahr2() { return String(new Date().getFullYear()).slice(2); }
function heute() { const d = new Date(); return d.toISOString().slice(0, 10); }

function zeige(id) {
  $$(".screen").forEach(s => s.classList.add("hidden"));
  $("#s-" + id).classList.remove("hidden");
  aktuellerScreen = id;
  const imBericht = STEPS.includes(id);
  $("#steps").classList.toggle("hidden", !imBericht);
  $$("#steps button").forEach(b => b.classList.toggle("aktiv", b.dataset.step === id));
  window.scrollTo(0, 0);
}

// ---------- Formular <-> Bericht ----------
function formWerte() {
  const d = {};
  $$("[name]").forEach(el => {
    if (el.type === "checkbox") d[el.name] = el.checked;
    else if (el.type !== "file") d[el.name] = el.value.trim();
  });
  $$(".toggle").forEach(t => {
    const an = t.querySelector("button.an");
    const v = an ? an.dataset.value : null;
    d[t.dataset.name] = v === "true" ? true : v === "false" ? false : v;
  });
  d.grund = $$("#gruende input:checked").map(i => i.value);
  d.unsicher = [...new Set([...$$("[name].unsicher").map(el => el.name), ...$$(".toggle.fehlt").map(t => t.dataset.name)])];
  return d;
}
function setToggle(name, value) {
  const t = document.querySelector(`.toggle[data-name="${name}"]`);
  if (!t) return;
  t.querySelectorAll("button").forEach(b => b.classList.toggle("an", value !== null && value !== undefined && String(value) === b.dataset.value));
  t.classList.remove("fehlt");
}
function fuelle(b, nurLeere) {
  $$("[name]").forEach(el => {
    if (!(el.name in b) || el.type === "file") return;
    if (nurLeere && el.value) return;
    if (el.type === "checkbox") el.checked = !!b[el.name];
    else el.value = b[el.name] ?? "";
  });
  $$(".toggle").forEach(t => { if (t.dataset.name in b && !(nurLeere && t.querySelector(".an"))) setToggle(t.dataset.name, b[t.dataset.name]); });
  if (b.grund) $$("#gruende input").forEach(i => { i.checked = b.grund.includes(i.value); });
}
function markiereUnsicher(felder) {
  felder.forEach(n => {
    const el = document.querySelector(`[name="${n}"]`);
    if (el) { el.classList.add("unsicher"); el.closest("label")?.classList.add("unsicher"); }
    document.querySelector(`.toggle[data-name="${n}"]`)?.classList.add("fehlt");
  });
}
document.addEventListener("input", e => {
  if (e.target.classList.contains("unsicher")) { e.target.classList.remove("unsicher"); e.target.closest("label")?.classList.remove("unsicher"); }
});

async function speichern() {
  if (!bericht || bericht.status !== "entwurf") return;
  const d = formWerte();
  for (const k of ["sig7", "sig11"]) { if (pads[k].isDirty()) d[k + "_png"] = pads[k].toDataURL(); }
  d.version = bericht.version;
  try {
    bericht = await api("PUT", `/api/berichte/${bericht.id}`, d);
  } catch (e) {
    if (e.status === 409 && bericht.status === "entwurf") {
      bericht = await api("GET", `/api/berichte/${bericht.id}`);
      if (bericht.status === "abgeschlossen") { zeigeFertig(); throw e; }
      ladeInsFormular();
    }
    throw e;
  }
  for (const k of ["sig7", "sig11"]) pads[k].markSaved();
}
async function geheZu(step) {
  try { await speichern(); } catch (e) { toast(e.message, true); }
  zeige(step);
  if (step === "pruefen") await ladePruefung();
  if (step === "unterschrift") {
    $("#block7").classList.toggle("hidden", !bericht.verspaetete_eichung);
    pads.sig7.resize(); pads.sig11.resize();
  }
}

// ---------- Start / Kürzel ----------
function kuerzel() { return localStorage.getItem("kuerzel") || ""; }
function setKuerzel(k) { localStorage.setItem("kuerzel", k); $("#kuerzel-anzeige").textContent = k ? "· " + k : ""; }
async function zeigeKuerzel() {
  const ma = await api("GET", "/api/mitarbeiter");
  $("#kuerzel-liste").innerHTML = "";
  ma.forEach(m => {
    const b = document.createElement("button"); b.textContent = m.kuerzel; b.title = m.name || "";
    b.onclick = () => { setKuerzel(m.kuerzel); zeigeStart(); };
    $("#kuerzel-liste").appendChild(b);
  });
  zeige("kuerzel");
}
async function zeigeStart() {
  bericht = null;
  zeige("start");
  $("#such-info").textContent = "";
  const liste = await api("GET", "/api/berichte");
  const ul = $("#liste"); ul.innerHTML = "";
  if (!liste.length) ul.innerHTML = '<li>Noch keine Berichte</li>';
  liste.forEach(b => {
    const li = document.createElement("li"); li.className = b.status;
    const datum = b.datum.split("-").reverse().join(".");
    li.innerHTML = `<span><b></b><br><small></small></span><span></span>`;
    li.querySelector("b").textContent = b.kennzeichen || "(ohne Kennzeichen)";
    li.querySelector("small").textContent = `${datum} · ${b.kuerzel || ""}`;
    li.lastChild.textContent = b.status !== "abgeschlossen" ? "Entwurf"
      : "Nr. " + b.nr + (b.gesendet_eichamt ? " ✓ Eichamt" : " ⚠ nicht gesendet");
    li.onclick = () => oeffne(b.id);
    ul.appendChild(li);
  });
}
async function neuerBericht(vorlage) {
  bericht = await api("POST", "/api/berichte", {
    kuerzel: kuerzel(), datum: heute(), jahr_kennzeichnung: jahr2(), ...(vorlage || {}) });
  ladeInsFormular();
  zeige("fahrzeug");
}
async function oeffne(id) {
  bericht = await api("GET", `/api/berichte/${id}`);
  if (bericht.status === "abgeschlossen") return zeigeFertig();
  ladeInsFormular();
  zeige("fahrzeug");
}
function ladeInsFormular() {
  $$("[name]").forEach(el => { if (el.type === "checkbox") el.checked = false; else if (el.type !== "file") el.value = ""; el.classList.remove("unsicher"); el.closest("label")?.classList.remove("unsicher"); });
  $$(".toggle").forEach(t => setToggle(t.dataset.name, null));
  $$("[data-thumb]").forEach(i => i.classList.add("hidden"));
  pads.sig7.load(bericht.sig7_png); pads.sig11.load(bericht.sig11_png);
  fuelle(bericht);
  markiereUnsicher(bericht.unsicher || []);
}

// ---------- Fotos und Texterkennung ----------
function zuschneiden(file) {
  return new Promise(resolve => {
    const img = new Image();
    img.onload = () => {
      const cv = $("#crop-canvas"), ctx = cv.getContext("2d");
      const scale = Math.min(1, 1400 / Math.max(img.width, img.height));
      cv.width = img.width * scale; cv.height = img.height * scale;
      let rect = null, start = null;
      const draw = () => {
        ctx.drawImage(img, 0, 0, cv.width, cv.height);
        if (rect) { ctx.strokeStyle = "#FFD100"; ctx.lineWidth = 4; ctx.strokeRect(rect.x, rect.y, rect.w, rect.h); }
      };
      const p = e => { const r = cv.getBoundingClientRect(); return { x: (e.clientX - r.left) * cv.width / r.width, y: (e.clientY - r.top) * cv.height / r.height }; };
      cv.onpointerdown = e => { start = p(e); cv.setPointerCapture(e.pointerId); };
      cv.onpointermove = e => { if (!start) return; const q = p(e);
        rect = { x: Math.min(start.x, q.x), y: Math.min(start.y, q.y), w: Math.abs(q.x - start.x), h: Math.abs(q.y - start.y) }; draw(); };
      cv.onpointerup = () => { start = null; };
      draw();
      $("#crop").classList.remove("hidden");
      const fertig = useRect => {
        $("#crop").classList.add("hidden");
        if (!useRect || !rect || rect.w < 20 || rect.h < 20) return resolve(file);
        const out = document.createElement("canvas"), f = 1 / scale;
        out.width = rect.w * f; out.height = rect.h * f;
        out.getContext("2d").drawImage(img, rect.x * f, rect.y * f, rect.w * f, rect.h * f, 0, 0, out.width, out.height);
        out.toBlob(b => resolve(b), "image/jpeg", 0.95);
      };
      $("#crop-ganz").onclick = () => fertig(false);
      $("#crop-ok").onclick = () => fertig(true);
    };
    img.onerror = () => resolve(file);
    img.src = URL.createObjectURL(file);
  });
}
async function fotoGewaehlt(input) {
  const art = input.dataset.ocr, file = input.files[0];
  input.value = "";
  if (!file) return;
  const blob = await zuschneiden(file);
  const thumb = document.querySelector(`[data-thumb="${art}"]`);
  thumb.src = URL.createObjectURL(blob); thumb.classList.remove("hidden");
  const fd = new FormData();
  fd.append("foto", blob, art + ".jpg");
  if (bericht) fd.append("bericht_id", bericht.id);
  const ctrl = new AbortController();
  busy(true, "Foto wird gelesen … (ca. 10–20 Sekunden)", () => ctrl.abort());
  try {
    const r = await api("POST", `/api/ocr/${art}`, fd, true, ctrl.signal);
    const unsicher = r.unsicher || []; delete r.unsicher;
    const gefunden = Object.fromEntries(Object.entries(r).filter(([, v]) => v));
    fuelle(gefunden);
    markiereUnsicher(unsicher);
    const n = Object.keys(gefunden).length;
    toast(n ? `${n} Felder erkannt${unsicher.length ? ", gelb markierte bitte prüfen" : ""}` : "Nichts erkannt – bitte eintippen oder Ausschnitt wählen", !n);
    await speichern();
    if (art === "fahrzeugschein" && r.kennzeichen) vorschlagGeraet(r.kennzeichen);
  } catch (e) { toast(e.name === "AbortError" ? "Abgebrochen – bitte Felder eintippen" : e.message, true); }
  finally { busy(false); }
}
async function vorschlagGeraet(kz) {
  try {
    const alt = await api("GET", `/api/fahrzeug/${encodeURIComponent(kz)}`);
    const geraet = ["messgeraeteart", "hersteller", "typ", "fabrik_nr", "baujahr", "zulassung"];
    const vorschlag = Object.fromEntries(geraet.filter(k => alt[k]).map(k => [k, alt[k]]));
    if (Object.keys(vorschlag).length) { fuelle(vorschlag, true); toast("Gerät vom letzten Besuch übernommen – bei Tausch neu fotografieren"); }
  } catch (e) { /* unbekanntes Fahrzeug */ }
}
async function ladeGeraete() {
  const g = await api("GET", "/api/geraete");
  $("#dl-hersteller").innerHTML = [...new Set(g.map(x => x.hersteller).filter(Boolean))].map(h => `<option value="${h.replace(/"/g, "")}">`).join("");
  $("#dl-typ").innerHTML = [...new Set(g.map(x => x.typ).filter(Boolean))].map(t => `<option value="${t.replace(/"/g, "")}">`).join("");
}

// ---------- Prüfen / Abschließen ----------
async function ladePruefung() {
  const p = await api("GET", `/api/berichte/${bericht.id}/pruefung`);
  const box = $("#fehler"); box.innerHTML = "";
  const eintrag = (f, cls, text) => {
    const d = document.createElement("div"); d.className = cls; d.textContent = text + ": " + (p.labels[f] || f);
    const step = FIELD_STEP[f] || "arbeit";
    if (step !== "pruefen") { const b = document.createElement("button"); b.textContent = "Ändern"; b.onclick = () => geheZu(step); d.appendChild(b); }
    box.appendChild(d);
  };
  p.errors.filter(f => !["sig11_png", "sig7_png", "name11", "name7"].includes(f)).forEach(f => eintrag(f, "err", "Fehlt"));
  p.warnings.forEach(f => eintrag(f, "warn",
    f === "fin_format" ? "Bitte prüfen" : (bericht.unsicher || []).includes(f) ? "Unsicher erkannt, bitte prüfen" : "Leer (freiwillig)"));
  const url = `/api/berichte/${bericht.id}/vorschau.pdf?t=${Date.now()}`;
  $("#vorschau").src = url; $("#vorschau-link").href = url;
}
async function abschliessen() {
  try { await speichern(); } catch (e) { return toast(e.message, true); }
  busy(true, "PDF wird erstellt …");
  try {
    bericht = await api("POST", `/api/berichte/${bericht.id}/abschliessen`);
    zeigeFertig();
  } catch (e) {
    if (e.status === 422) {
      const labels = e.data.detail.labels;
      toast("Es fehlt noch: " + Object.values(labels).join(", "), true);
      markiereUnsicher(e.data.detail.errors);
    } else toast(e.message, true);
  } finally { busy(false); }
}
function zeigeFertig() {
  zeige("fertig");
  $("#fertig-nr").textContent = "Nr. " + bericht.nr;
  $("#fertig-datei").textContent = bericht.pdf_path;
  $("#fertig-pdf").href = `/api/berichte/${bericht.id}/vorschau.pdf`;
  $("#btn-kunde").classList.toggle("hidden", !bericht.kunde_email);
  $("#fertig-gesendet").textContent = bericht.gesendet_eichamt
    ? "✓ An das Eichamt gesendet: " + new Date(bericht.gesendet_eichamt).toLocaleString("de-DE")
    : "⚠ Noch nicht an das Eichamt gesendet";
}
async function aktion(btn, fn, okText) {
  btn.disabled = true;
  try { await fn(); toast(okText); } catch (e) { toast(e.message, true); } finally { btn.disabled = false; }
}

// ---------- Einstellungen ----------
async function zeigeEinstellungen() {
  settings = await api("GET", "/api/einstellungen");
  $$("[data-set]").forEach(el => { const v = settings[el.dataset.set]; if (el.type === "checkbox") el.checked = !!v; else el.value = v ?? ""; });
  $("#set-absender").value = (settings.absender || []).join("\n");
  $("#set-behoerde").value = (settings.behoerde || []).join("\n");
  $("#set-mitarbeiter").value = (settings.mitarbeiter || []).map(m => `${m.kuerzel} ${m.name || ""}`.trim()).join("\n");
  zeige("einstellungen");
}
async function speichereEinstellungen() {
  const d = {};
  $$("[data-set]").forEach(el => { d[el.dataset.set] = el.type === "checkbox" ? el.checked : el.value.trim(); });
  const zeilen = id => $(id).value.split("\n").map(s => s.trim()).filter(Boolean);
  d.absender = zeilen("#set-absender"); d.behoerde = zeilen("#set-behoerde");
  d.mitarbeiter = zeilen("#set-mitarbeiter").map(z => { const [k, ...n] = z.split(/\s+/); return { kuerzel: k.toUpperCase(), name: n.join(" ") }; });
  settings = await api("PUT", "/api/einstellungen", d);
  $("#kbs").textContent = settings.kbs;
}

// ---------- Start ----------
function init() {
  pads.sig7 = createSignaturePad($("#sig7"));
  pads.sig11 = createSignaturePad($("#sig11"));
  $("#gruende").innerHTML = GRUENDE.map(g => `<label class="check"><input type="checkbox" value="${g}"> ${g}</label>`).join("");
  $$(".toggle button").forEach(b => b.onclick = () => {
    const t = b.closest(".toggle"); const war = b.classList.contains("an");
    t.querySelectorAll("button").forEach(x => x.classList.remove("an"));
    if (!war) b.classList.add("an");
    t.classList.remove("fehlt");
  });
  $$("[data-go]").forEach(b => b.onclick = () => geheZu(b.dataset.go));
  $$("#steps button").forEach(b => b.onclick = () => geheZu(b.dataset.step));
  $$("[data-clear]").forEach(b => b.onclick = () => pads[b.dataset.clear].clear());
  $$("input[data-ocr]").forEach(i => i.onchange = () => fotoGewaehlt(i));
  $("#btn-home").onclick = async () => { try { await speichern(); } catch (e) {} zeigeStart(); };
  $("#btn-settings").onclick = async () => { try { await speichern(); } catch (e) {} zeigeEinstellungen(); };
  $("#btn-neu").onclick = () => neuerBericht();
  $("#kuerzel-anzeige").onclick = async () => { try { await speichern(); } catch (e) {} zeigeKuerzel(); };
  $("#btn-kuerzel").onclick = () => zeigeKuerzel();
  $("#btn-such").onclick = async () => {
    const kz = $("#such-kz").value.trim(); if (!kz) return;
    try { const alt = await api("GET", `/api/fahrzeug/${encodeURIComponent(kz)}`); await neuerBericht(alt); toast("Daten vom letzten Besuch übernommen – bitte prüfen"); }
    catch (e) { $("#such-info").textContent = "Fahrzeug noch nicht bekannt. Bitte neuen Bericht anlegen."; }
  };
  $("#kuerzel-ok").onclick = () => { const k = $("#kuerzel-frei").value.trim().toUpperCase(); if (k) { setKuerzel(k); zeigeStart(); } };
  $("#btn-abschliessen").onclick = abschliessen;
  $("#btn-drucken").onclick = e => aktion(e.target, () => api("POST", `/api/berichte/${bericht.id}/drucken`), "Wird gedruckt");
  const senden = an => async () => {
    await api("POST", `/api/berichte/${bericht.id}/senden`, { an });
    bericht = await api("GET", `/api/berichte/${bericht.id}`);
    zeigeFertig();
  };
  $("#btn-eichamt").onclick = e => aktion(e.target, senden("eichamt"), "An das Eichamt gesendet");
  $("#btn-kunde").onclick = e => aktion(e.target, senden("kunde"), "Kopie an den Kunden gesendet");
  $("#btn-fertig-start").onclick = zeigeStart;
  $("#btn-set-zurueck").onclick = zeigeStart;
  $("#btn-set-speichern").onclick = e => aktion(e.target, speichereEinstellungen, "Gespeichert");
  $("#btn-mailtest").onclick = e => aktion(e.target, async () => { await speichereEinstellungen(); await api("POST", "/api/einstellungen/mailtest"); }, "Test-Mail gesendet");
  api("GET", "/api/einstellungen").then(s => { settings = s; $("#kbs").textContent = s.kbs; });
  ladeGeraete();
  setKuerzel(kuerzel());
  if (kuerzel()) zeigeStart(); else zeigeKuerzel();
}
document.addEventListener("DOMContentLoaded", init);
