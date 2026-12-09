// Builds the requested view from the artboard templates in campaign.html.
// Usage: campaign.html?view=<slide-1…slide-6|story-3|story-3-guide|highlight|highlight-square|preview|grid-check>
// With no view, every artboard is laid out on one review page.

(function () {
  const view = new URLSearchParams(location.search).get("view");
  const body = document.body;

  const el = (tag, cls, parent, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };

  const template = (id) => document.querySelector(`template[data-board="${id}"]`);
  const board = (id) => template(id).content.firstElementChild.cloneNode(true);

  const slides = [1, 2, 3, 4, 5, 6].map((n) => `slide-${n}`);

  function storyGuide() {
    const story = board("story-3");
    body.appendChild(story);
    const overlay = el("div", "guide-overlay", story);
    el("div", "guide-band top", overlay, "Instagram UI · keep clear (250 px)");
    el("div", "guide-band bottom", overlay, "Instagram UI · keep clear (260 px)");
    const space = story.querySelector(".sticker-space");
    const sticker = el("div", "guide-sticker", overlay, "Link sticker here\n“Register for the free intro session”");
    sticker.style.whiteSpace = "pre-line";
    requestAnimationFrame(() => {
      const top = space.getBoundingClientRect().top - story.getBoundingClientRect().top;
      sticker.style.top = `${top + (space.offsetHeight - 116) / 2}px`;
    });
  }

  function preview() {
    const page = el("div", "preview", body);
    const head = el("div", "preview-head", page);
    el("h1", "", head, "Six-week program · launch carousel");
    el("p", "", head, "1080 × 1350 · 4:5 · six slides");
    const grid = el("div", "preview-grid", page);
    slides.forEach((id) => {
      const cell = el("div", "preview-cell", grid);
      el("div", "preview-frame", cell).appendChild(board(id));
      el("p", "", cell, template(id).dataset.label);
    });
  }

  function gridCheck() {
    const page = el("div", "gridcheck", body);
    const head = el("div", "preview-head", page);
    el("h1", "", head, "Slide 1 · profile grid crops");
    el("p", "", head, "Headline and details must survive every crop");
    const row = el("div", "gridcheck-row", page);
    const scale = 0.6;
    const crops = [
      { label: "Full post · 4:5 (1080 × 1350)", w: 1080, h: 1350, x: 0, y: 0 },
      { label: "Profile grid · 3:4 (1012 × 1350)", w: 1012, h: 1350, x: 34, y: 0 },
      { label: "Legacy square grid · 1:1 (1080 × 1080)", w: 1080, h: 1080, x: 0, y: 135 },
    ];
    crops.forEach((c) => {
      const cell = el("div", "gridcheck-cell", row);
      const frame = el("div", "gridcheck-frame", cell);
      frame.style.width = `${c.w * scale}px`;
      frame.style.height = `${c.h * scale}px`;
      const b = frame.appendChild(board("slide-1"));
      b.style.transform = `scale(${scale})`;
      b.style.left = `${-c.x * scale}px`;
      b.style.top = `${-c.y * scale}px`;
      el("p", "", cell, c.label);
    });
  }

  function reviewPage() {
    body.classList.add("review-page");
    document.querySelectorAll("template[data-board]").forEach((t) => {
      el("p", "review-label", body, `${t.dataset.label} · ${t.dataset.size}`);
      body.appendChild(t.content.firstElementChild.cloneNode(true));
    });
  }

  const views = {
    preview,
    "grid-check": gridCheck,
    "story-3-guide": storyGuide,
    "highlight-square"() {
      const b = board("highlight");
      b.classList.add("square");
      body.appendChild(b);
    },
  };

  if (views[view]) views[view]();
  else if (view && template(view)) body.appendChild(board(view));
  else reviewPage();
})();
