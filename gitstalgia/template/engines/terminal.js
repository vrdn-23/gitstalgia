/* terminal engine — typed prompts: slides 0..i stack as shell blocks, the newest types itself in.
   Engines are factories taking the page context; the player calls mount(pl), reset(pl) and show(pl, i, dir, silent),
   which returns the slide node it displayed. See docs/THEMES.md. */
(window.gitstalgiaEngines ??= {}).terminal = ctx => {
  const { el, PEOPLE, REDUCED } = ctx;
  return {
    tapNav: false,
    mount(pl) { pl.blocks = []; pl.user = (PEOPLE[0] ? "you" : "guest"); },
    reset(pl) { pl.stage.replaceChildren(); pl.blocks = []; },
    show(pl, i, dir, silent) {
      // the screen always shows blocks 0..i: append missing ones (only the last types), drop the ones past i
      while (pl.blocks.length > i + 1) pl.blocks.pop().remove();
      for (let k = pl.blocks.length; k <= i; k++) {
        const n = pl.build(k), slide = pl.deck[k];
        const block = el("section", { class: "block", "data-theme": n.dataset.theme },
          el("div", { class: "prompt", "aria-hidden": "true" }, el("span", { class: "ps1" }, `${pl.user}@git`), el("span", { class: "sep" }, ":~$ "), el("span", { class: "cmd" }, `gitstalgia ${slide.id}`), el("span", { class: "cursor" })),
          n);
        n.classList.add("out");
        pl.stage.append(block); pl.blocks.push(block);
        const animate = k === i && !REDUCED && !silent;
        if (animate) {
          const cmd = block.querySelector(".cmd"), full = cmd.textContent; cmd.textContent = "";
          n.classList.add("typing");
          let j = 0; const t = setInterval(() => { cmd.textContent = full.slice(0, ++j); if (j >= full.length) { clearInterval(t); n.classList.remove("typing"); pl.reveal(n); pl.stage.scrollTop = pl.stage.scrollHeight; } }, 22);
        } else pl.reveal(n);
      }
      pl.stage.querySelectorAll(".block .cursor").forEach((c, k, all) => c.classList.toggle("on", k === all.length - 1));
      const node = pl.blocks[i].querySelector(".slide");
      document.documentElement.dataset.theme = node.dataset.theme;
      requestAnimationFrame(() => { pl.stage.scrollTop = pl.stage.scrollHeight; });
      return node;
    },
  };
};
