// Text that Canva's PDF import merges or re-spaces badly: it becomes vector outlines in the background instead of
// live text. That is the headings, headline claims, short labels and references; body paragraphs stay editable.
const cols = document.querySelectorAll(".col");
const marks = [...document.querySelectorAll("h1, h2, h3, .claim, .trio .n, .trio .l, .trio .f, .duo, .link, .node h3, .refs, .design")];
marks.push([...cols[1].querySelectorAll("p.small")].pop());      // monitor intro
marks.forEach(e => e && e.setAttribute("data-raster", ""));
