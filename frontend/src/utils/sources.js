export const SNIPPET_PREVIEW = 220;

export const shortSnippet = (text, max = SNIPPET_PREVIEW) => {
  if (!text) return "";
  if (text.length <= max) return text;
  return text.slice(0, max).replace(/\s+\S*$/, "") + " …";
};

/* Cited sources first, then the rest in retrieval order. */
export const orderSources = (sources = []) => [
  ...sources.filter((s) => s.cited),
  ...sources.filter((s) => !s.cited),
];
