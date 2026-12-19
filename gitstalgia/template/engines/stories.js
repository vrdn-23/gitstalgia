/* stories engine — full-screen story cards: one slide on stage, tap zones advance, slides enter and leave.
   Engines are factories taking the page context; the player calls mount(pl), reset(pl) and show(pl, i, dir, silent),
   which returns the slide node it displayed. See docs/THEMES.md. */
(window.gitstalgiaEngines ??= {}).stories = ctx => {
  const { REDUCED } = ctx;
  return {
    tapNav: true,
    mount() {},
    reset(pl) { pl.stage.replaceChildren(); },
    show(pl, i) {
      const node = pl.build(i);
      pl.card.dataset.theme = node.dataset.theme; document.documentElement.dataset.theme = node.dataset.theme;
      for (const old of [...pl.stage.children]) {
        if (REDUCED || old.classList.contains("leave")) { old.remove(); continue; }
        old.classList.add("leave");
        setTimeout(() => old.remove(), 300);
      }
      node.classList.add("enter");
      pl.stage.append(node);
      pl.reveal(node);
      return node;
    },
  };
};
