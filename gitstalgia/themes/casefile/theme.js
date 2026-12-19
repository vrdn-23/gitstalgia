/* Case File theme hooks: rubber stamps and a paperclip on the pages. */
window.gitstalgiaTheme = (() => {
  const STAMPS = { cover: "Confidential", bigday: "Evidence", shoutouts: "Wanted", picker: "Records", outro: "Case closed",
    hello: "Subject", archetype: "Classified", firsts: "Exhibit", share: "Copy", number: "On file" };
  function decorate(node, slide, i, ctx) {
    const { el } = ctx;
    if (STAMPS[slide.id]) node.append(el("span", { class: "stamp" + (["firsts", "number", "cover", "outro"].includes(slide.id) ? " b" : ""), "aria-hidden": "true" }, STAMPS[slide.id]));
    if (slide.id === "cover" || slide.id === "hello") node.append(el("span", { class: "clip", "aria-hidden": "true" }));
  }
  return { decorate };
})();
