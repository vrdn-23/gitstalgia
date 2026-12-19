/* scroll engine — a long page: every slide is on stage, the viewport scrolls, the slide at the top edge is current.
   Engines are factories taking the page context; the player calls mount(pl), reset(pl) and show(pl, i, dir, silent),
   which returns the slide node it displayed. See docs/THEMES.md. */
(window.gitstalgiaEngines ??= {}).scroll = ctx => {
  const { REDUCED } = ctx;
  return {
    tapNav: false,
    mount(pl) {
      // reveal a slide when any part of it is on screen (works for slides taller than the stage too)
      pl.observer = new IntersectionObserver(entries => {
        for (const e of entries) if (e.isIntersecting) {
          const i = Number(e.target.dataset.i);
          if (pl.scrolling && i !== pl.scrollTarget) continue;   // a smooth jump passes slides without revealing them
          pl.reveal(e.target);
        }
      }, { root: pl.stage, threshold: 0 });
      // the current slide is the one at the top edge of the stage (a reading position), pinned to the first/last at the ends
      const current = () => {
        const st = pl.stage, nodes = pl.nodes || [];
        if (!nodes.length) return -1;
        if (st.scrollTop <= 2) return 0;
        if (st.scrollTop + st.clientHeight >= st.scrollHeight - 2) return nodes.length - 1;
        const probe = st.scrollTop + Math.min(60, st.clientHeight * .1);
        return Math.max(0, nodes.findIndex(n => probe < n.offsetTop + n.offsetHeight));
      };
      let raf = 0;
      pl.stage.addEventListener("scroll", () => {
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => {
          const i = current();
          if (pl.scrolling) { if (i === pl.scrollTarget) pl.scrolling = false; return; }   // a jump is over when it arrives
          if (i >= 0 && i !== pl.i) pl.setCurrent(i);
        });
      }, { passive: true });
    },
    reset(pl) {
      pl.observer.disconnect();
      pl.stage.replaceChildren(...pl.deck.map((_, i) => pl.build(i)));
      pl.nodes = [...pl.stage.children];
      pl.nodes.forEach(n => pl.observer.observe(n));
      pl.stage.scrollTop = 0;
      document.documentElement.dataset.theme = pl.nodes[0] ? pl.nodes[0].dataset.theme : "";
    },
    show(pl, i, dir, silent) {
      const target = pl.nodes[i], instant = REDUCED || silent;
      pl.scrolling = true; pl.scrollTarget = i; clearTimeout(pl._scrollT);
      target.scrollIntoView({ behavior: instant ? "auto" : "smooth", block: "start" });
      pl._scrollT = setTimeout(() => { pl.scrolling = false; }, instant ? 50 : 1500);  // fallback where scrollend is missing
      pl.reveal(target);
      return target;
    },
  };
};
