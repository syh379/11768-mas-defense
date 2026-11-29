// Collect every text block on the poster: its lines, their box, and styled runs. Output goes into <pre id="out">.
document.fonts.ready.then(() => {
  const page = document.querySelector(".page");
  const isInline = el => {
    const s = getComputedStyle(el);
    return s.display.startsWith("inline") && s.display !== "inline-block" && s.float === "none" && s.position !== "absolute";
  };
  const containerOf = node => {
    let el = node.parentElement;
    while (el !== page && isInline(el)) el = el.parentElement;
    return el;
  };
  const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT);
  const groups = new Map();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (!n.textContent.trim()) continue;
    if (n.parentElement.closest("script,style")) continue;
    const c = containerOf(n);
    if (!groups.has(c)) groups.set(c, []);
    groups.get(c).push(n);
  }
  const blocks = [];
  for (const [c, nodes] of groups) {
    const cs = getComputedStyle(c);
    const lines = [];  // each: {top, bottom, left, right, runs:[{t, style}]}
    let cur = null;
    for (const n of nodes) {
      const ps = getComputedStyle(n.parentElement);
      const style = {size: parseFloat(ps.fontSize), weight: parseInt(ps.fontWeight), italic: ps.fontStyle === "italic", upper: ps.textTransform === "uppercase",
                     color: ps.color, lh: parseFloat(ps.lineHeight) || parseFloat(ps.fontSize) * 1.2};
      const text = n.textContent;
      // tokens: words with their trailing whitespace
      const re = /\S+\s*|\s+/g;
      let m;
      while ((m = re.exec(text))) {
        const r = document.createRange();
        const word = m[0].replace(/\s+$/, "");
        if (!word) {  // pure whitespace: attach a space to the current line
          if (cur) cur.runs.push({t: " ", style});
          continue;
        }
        r.setStart(n, m.index); r.setEnd(n, m.index + word.length);
        const rects = [...r.getClientRects()].filter(q => q.width > 0);
        if (!rects.length) continue;
        const q = rects[0];
        const last = rects[rects.length - 1];
        if (!cur || q.top > cur.top + q.height * 0.5) {
          cur = {top: q.top, bottom: q.bottom, left: q.left, right: last.right, lh: style.lh, size: style.size, runs: []};
          lines.push(cur);
        }
        // a visible gap with no space character (inline margin): keep it as a space
        const prev = cur.runs[cur.runs.length - 1];
        if (prev && !/\s$/.test(prev.t) && q.left - cur.prevRight > style.size * 0.2) prev.t += " ";
        cur.prevRight = last.right;
        cur.left = Math.min(cur.left, q.left); cur.right = Math.max(cur.right, last.right);
        cur.top = Math.min(cur.top, q.top); cur.bottom = Math.max(cur.bottom, q.bottom);
        cur.lh = Math.max(cur.lh, style.lh); cur.size = Math.max(cur.size, style.size);
        const collapsed = /\s/.test(m[0].slice(word.length)) ? word + " " : word;
        cur.runs.push({t: collapsed, style});
      }
    }
    if (!lines.length) continue;
    blocks.push({tag: c.tagName.toLowerCase(), cls: c.className, align: cs.textAlign, raster: !!c.closest("[data-raster]"),
                 lines: lines.map(l => ({top: l.top, bottom: l.bottom, left: l.left, right: l.right, lh: l.lh, size: l.size, runs: l.runs}))});
  }
  // Boxes, bars and rules: every element's background and borders, in document order.
  const shapes = [], images = [];
  const none = c => !c || c === "transparent" || /rgba\(.*,\s*0\)$/.test(c);
  for (const el of [document.querySelector(".page"), ...document.querySelectorAll(".page *")]) {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const radius = cs.borderTopLeftRadius.endsWith("%") ? Math.min(r.width, r.height) * parseFloat(cs.borderTopLeftRadius) / 100
                                                         : parseFloat(cs.borderTopLeftRadius) || 0;
    const sides = {};
    for (const side of ["top", "right", "bottom", "left"]) {
      const w = parseFloat(cs[`border-${side}-width`] || cs.getPropertyValue(`border-${side}-width`));
      const style = cs.getPropertyValue(`border-${side}-style`);
      if (w > 0 && style !== "none") sides[side] = {w, style, color: cs.getPropertyValue(`border-${side}-color`)};
    }
    const bg = cs.backgroundColor;
    if (!none(bg) || Object.keys(sides).length)
      shapes.push({x: r.left, y: r.top, w: r.width, h: r.height, radius, fill: none(bg) ? null : bg, sides});
    if (el.tagName === "IMG") {
      const pad = parseFloat(cs.paddingLeft) || 0;
      images.push({src: el.getAttribute("src"), x: r.left + pad, y: r.top + pad, w: r.width - 2 * pad, h: r.height - 2 * pad});
    }
  }
  const out = document.createElement("pre");
  out.id = "out";
  out.textContent = JSON.stringify({blocks, shapes, images});
  document.body.appendChild(out);
});
