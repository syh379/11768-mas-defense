// Hide every piece of HTML text (the text layer is drawn separately), keeping the layout and all boxes and rules.
const w = document.createTreeWalker(document.querySelector(".page"), NodeFilter.SHOW_TEXT);
const nodes = [];
for (let n = w.nextNode(); n; n = w.nextNode()) {
  // blank text between flex or grid items isn't laid out; wrapping it would add items and move things
  if (!n.textContent.trim() && /flex|grid/.test(getComputedStyle(n.parentElement).display)) continue;
  nodes.push(n);
}
for (const n of nodes) {
  const s = document.createElement("span");
  s.style.visibility = "hidden";
  n.replaceWith(s);
  s.appendChild(n);
}
