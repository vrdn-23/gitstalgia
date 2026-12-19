/* Broadsheet theme hooks: the front page gets a two-column teaser of the edition's headlines. */
window.gitstalgiaTheme = (() => {
  function decorate(node, slide, i, ctx) {
    // drop caps only where a letter starts the paragraph (a split "1" + "2 commits" reads wrong)
    if (["hello", "outro", "picker", "newcomers"].includes(slide.id)) node.querySelectorAll(".lede").forEach(l => { if (/^[A-Za-z]/.test(l.textContent.trim())) l.classList.add("dropcap"); });
    if (slide.id !== "cover") return;
    const { el, fmt, pct, esc, REPO: R, MONTHS, longDate } = ctx;
    const items = [];
    const bm = R.by_month, hi = bm.indexOf(Math.max(...bm));
    items.push([`${MONTHS[hi]} busiest month on record`, `<b>${fmt(bm[hi])}</b> commits landed in ${MONTHS[hi]} alone${R.quietest_month ? `, while ${esc(R.quietest_month)} stayed quiet` : ""}.`]);
    if (R.busiest_day) items.push([`${fmt(R.busiest_day.commits)} commits in a single day`, `${longDate(R.busiest_day.date)} saw the presses run hot.`]);
    if (R.top_committers[0]) items.push([`${esc(R.top_committers[0].name)} leads the masthead`, `<b>${fmt(R.top_committers[0].commits)}</b> commits filed, more than anyone else this edition.`]);
    if (R.languages[0]) items.push([`${esc(R.languages[0].name)} dominates the sections`, `<b>${pct(R.languages[0].share)}</b> of all changed lines${R.languages[1] ? `; ${esc(R.languages[1].name)} follows at ${pct(R.languages[1].share)}` : ""}.`]);
    const box = el("div", { class: "headlines ui" }, items.slice(0, 4).map(([h, p]) => el("div", {}, el("h3", { html: h }), el("p", { html: p }))));
    const foot = node.querySelector(".foot");
    (foot || node).after(box);
  }
  return { decorate };
})();
