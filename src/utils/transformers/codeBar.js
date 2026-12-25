const el = (tagName, properties, children) => ({
  type: "element",
  tagName,
  properties,
  children,
});
const text = value => ({ type: "text", value });

/**
 * Shiki transformer: puts a bar above each code block with the file name from
 * `file="path"` (or the language) and a copy button.
 */
export const transformerCodeBar = () => ({
  name: "code-bar",
  root(root) {
    const file = /\bfile=["']([^"']+)["']/.exec(
      this.options.meta?.__raw ?? ""
    )?.[1];

    root.children = [
      el("div", { class: "code-block not-prose" }, [
        el("div", { class: "code-bar", "data-pagefind-ignore": "" }, [
          el("span", {}, [text(file ?? this.options.lang)]),
          el("button", { type: "button", class: "copy-code" }, [text("Copy")]),
        ]),
        ...root.children,
      ]),
    ];
  },
});
