import { useState } from "react";
import { SNIPPET_PREVIEW, orderSources, shortSnippet } from "../utils/sources";
import "../styles/results.css";

const SourceCard = ({ source }) => {
  const [open, setOpen] = useState(false);
  const snippet = source.snippet || "";
  const expandable = snippet.length > SNIPPET_PREVIEW;

  return (
    <article className={`citation-card${source.cited ? " is-cited" : ""}`}>
      <header className="citation-head">
        {source.source_id && (
          <span className="citation-id">{source.source_id}</span>
        )}

        <div className="citation-title">
          <strong>{source.document || "Unknown document"}</strong>
          <span className="citation-meta">
            {source.page_range || (source.page ? `p.${source.page}` : "")}
            {source.clause_marker ? ` · clause ${source.clause_marker}` : ""}
            {source.source === "internal_policy" ? " · Internal policy" : ""}
          </span>
        </div>

        {source.cited && <span className="citation-tag">Cited</span>}
      </header>

      {snippet && (
        <>
          <p className="citation-snippet">
            {open ? snippet : shortSnippet(snippet)}
          </p>

          {expandable && (
            <button
              type="button"
              className="citation-toggle"
              onClick={() => setOpen((v) => !v)}
              aria-expanded={open}
            >
              {open ? "Show less" : "Show full excerpt"}
            </button>
          )}
        </>
      )}
    </article>
  );
};

const SourceCards = ({ sources, emptyText = "No source evidence was retrieved." }) => {
  if (!sources?.length) {
    return <p className="citation-empty">{emptyText}</p>;
  }

  return (
    <div className="citation-list">
      {orderSources(sources).map((s, i) => (
        <SourceCard key={s.source_id || i} source={s} />
      ))}
    </div>
  );
};

export const RawResponse = ({ data }) => (
  <details className="raw-response">
    <summary>View raw response</summary>
    <pre>{JSON.stringify(data, null, 2)}</pre>
  </details>
);

export default SourceCards;
