/* Unterschriftenfeld: zeichnen mit Finger, Stift oder Maus. */
function createSignaturePad(canvas) {
  const ctx = canvas.getContext("2d");
  let drawing = false, empty = true, last = null;

  function resize() {
    const r = canvas.getBoundingClientRect();
    if (!r.width) return;
    const data = empty ? null : canvas.toDataURL();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = r.width * ratio;
    canvas.height = r.height * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.lineWidth = 2.5; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#000";
    if (data) { const img = new Image(); img.onload = () => ctx.drawImage(img, 0, 0, r.width, r.height); img.src = data; }
  }
  function pos(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  canvas.addEventListener("pointerdown", e => { drawing = true; last = pos(e); canvas.setPointerCapture(e.pointerId); e.preventDefault(); });
  canvas.addEventListener("pointermove", e => {
    if (!drawing) return;
    const p = pos(e);
    ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    last = p; empty = false; e.preventDefault();
  });
  ["pointerup", "pointercancel", "pointerleave"].forEach(t => canvas.addEventListener(t, () => { drawing = false; }));
  window.addEventListener("resize", resize);

  return {
    resize,
    clear() { ctx.clearRect(0, 0, canvas.width, canvas.height); empty = true; },
    isEmpty() { return empty; },
    toDataURL() { return empty ? null : canvas.toDataURL("image/png"); },
  };
}
