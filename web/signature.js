/* Unterschriftenfeld: zeichnen mit Finger, Stift oder Maus. */
function createSignaturePad(canvas) {
  const ctx = canvas.getContext("2d");
  let drawing = false, empty = true, dirty = false, last = null, pending = null;

  function paint(url) {
    const r = canvas.getBoundingClientRect();
    const img = new Image();
    img.onload = () => ctx.drawImage(img, 0, 0, r.width, r.height);
    img.src = url;
  }
  function resize() {
    const r = canvas.getBoundingClientRect();
    if (!r.width) return;  // unsichtbar: später erneut
    const data = pending || (empty ? null : canvas.toDataURL());
    pending = null;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = r.width * ratio;
    canvas.height = r.height * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.lineWidth = 2.5; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#000";
    if (data) paint(data);
  }
  function pos(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  canvas.addEventListener("pointerdown", e => { drawing = true; last = pos(e); canvas.setPointerCapture(e.pointerId); e.preventDefault(); });
  canvas.addEventListener("pointermove", e => {
    if (!drawing) return;
    const p = pos(e);
    ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    last = p; empty = false; dirty = true; e.preventDefault();
  });
  ["pointerup", "pointercancel", "pointerleave"].forEach(t => canvas.addEventListener(t, () => { drawing = false; }));
  window.addEventListener("resize", resize);

  return {
    resize,
    /* gespeicherte Unterschrift anzeigen (zählt nicht als Änderung) */
    load(url) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      empty = !url; dirty = false; pending = url || null;
      if (url && canvas.getBoundingClientRect().width) { pending = null; paint(url); }
    },
    clear() { ctx.clearRect(0, 0, canvas.width, canvas.height); empty = true; dirty = true; pending = null; },
    isEmpty() { return empty; },
    isDirty() { return dirty; },
    markSaved() { dirty = false; },
    toDataURL() { return empty ? null : canvas.toDataURL("image/png"); },
  };
}
