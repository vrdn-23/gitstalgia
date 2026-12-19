/* windows engine — cascading windows: each slide opens a dialog with a titlebar, a taskbar lists the open ones.
   Engines are factories taking the page context; the player calls mount(pl), reset(pl) and show(pl, i, dir, silent),
   which returns the slide node it displayed. See docs/THEMES.md. */
(window.gitstalgiaEngines ??= {}).windows = ctx => {
  const { el, Vt, META } = ctx;
  return {
    tapNav: false,
    mount(pl) {
      pl.wins = [];
      pl.taskbar = el("div", { class: "taskbar ui" },
        el("button", { class: "start", type: "button", "aria-haspopup": "true", onclick: e => { e.stopPropagation(); pl.toggleMenu(); } }, Vt("nav.menu")),
        el("div", { class: "tasks" }),
        el("div", { class: "tray" }, META.generated_at));
      pl.card.append(pl.taskbar);
    },
    reset(pl) { pl.stage.replaceChildren(); pl.wins = []; this.tasks(pl); },
    tasks(pl) {
      pl.taskbar.querySelector(".tasks").replaceChildren(...pl.wins.map(w => el("button", { type: "button", class: w.i === pl.i ? "on" : "", onclick: () => pl.go(w.i) }, w.title)));
    },
    show(pl, i) {
      for (const w of pl.wins.filter(w => w.i > i)) { w.node.remove(); }
      pl.wins = pl.wins.filter(w => w.i <= i);
      let win = pl.wins.find(w => w.i === i);
      if (!win) {
        const node = pl.build(i), n = pl.deck.length, eb = node.querySelector(".eyebrow");
        const title = eb ? eb.textContent : pl.deck[i].id;
        const frame = el("section", { class: "win", "data-theme": node.dataset.theme, style: `--k:${pl.wins.length % 5}` },
          el("div", { class: "titlebar ui" }, el("span", { class: "t" }, `${title} — ${Vt("nav.slide", { i: i + 1, n })}`),
            // closing window i closes it and everything stacked above it
            el("button", { class: "x", type: "button", "aria-label": "Close", onclick: () => pl.go(i - 1) }, "×")),
          el("div", { class: "body" }, node));
        pl.stage.append(frame); win = { i, node: frame, slide: node, title }; pl.wins.push(win);
        while (pl.wins.length > 4) pl.wins.shift().node.remove();
      }
      pl.wins.forEach(w => { w.node.classList.toggle("behind", w !== win); w.node.style.zIndex = w === win ? 10 : 1 + w.i % 8; });
      document.documentElement.dataset.theme = win.slide.dataset.theme;
      pl.reveal(win.slide);
      this.tasks(pl);
      return win.slide;
    },
  };
};
