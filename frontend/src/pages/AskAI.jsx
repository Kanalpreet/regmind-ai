
import { useEffect, useRef, useState } from "react";
import { askAI } from "../services/api";
import SourceCards, { RawResponse } from "../components/SourceCards";
import "../styles/Askai.css";

const AskAI = () => {

  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [sessionId] = useState(() => crypto.randomUUID());
  const resultsRef = useRef(null);

  // Bring each new result into view, starting at its top.
  useEffect(() => {
    if (result && resultsRef.current) {
      resultsRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [result]);

  const handleAskAI = async () => {

    if (!query.trim()) {
      setError("Please enter a compliance query.");
      return;
    }

    try {

      setLoading(true);
      setError("");
      setResult(null);

      const response = await askAI(sessionId, query);

      setResult(response);

    } catch (err) {

      setError(
        err.message ||
        "Unable to process compliance analysis."
      );

    } finally {

      setLoading(false);

    }
  };

  const getRiskClass = (risk) => {

    const r = risk?.toLowerCase();

    if (r === "high") return "risk-high";
    if (r === "medium") return "risk-medium";

    return "risk-low";
  };

  return (

    <div className="ask-page">

      <section className="ask-header">

        <div className="header-badge">
          AI COMPLIANCE ENGINE
        </div>

        <h1>
          Ask RegMind AI
        </h1>

        <p>
          Analyze regulatory guidance, internal SOPs,
          and compliance frameworks using hybrid AI retrieval.
        </p>

      </section>

      <section className="search-section">

        <div className="search-card">

          <textarea
            className="query-input"
            placeholder="Ask a compliance-related query..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />

          <div className="search-footer">

            <span className="char-count">
              {query.length} characters
            </span>

            <button
              className="analyze-btn"
              onClick={handleAskAI}
              disabled={loading}
            >
              {loading
                ? "Analyzing..."
                : "Analyze Query"}
            </button>

          </div>

        </div>

        {error && (
          <div className="error-box">
            {error}
          </div>
        )}

      </section>

      {loading && (

        <div className="loading-box">

          <div className="loader"></div>

          <p>
            Scanning compliance documents...
          </p>

        </div>

      )}

      {result && !loading && (
        <section className="results-section results-anchor" ref={resultsRef}>

          {/* MAIN RESULT */}

          <div className="result-card">

            <div className="result-top">
              <div
                className="verified-pill"
                style={
                  result.grounded
                    ? undefined
                    : { background: "rgba(245,158,11,0.15)", color: "#f5b25b" }
                }
                title="Grounding means the answer cites source IDs that exist in the retrieved RBI evidence. It is not a check of legal correctness."
              >
                {result.grounded
                  ? `CITES ${result.cited_source_ids?.length} RETRIEVED RBI SOURCE${result.cited_source_ids?.length === 1 ? "" : "S"}`
                  : "NOT GROUNDED: VERIFY MANUALLY"}
              </div>

              {result.risk_analysis?.risk_level && (
                <div className={`risk-pill ${getRiskClass(result.risk_analysis.risk_level)}`}>
                  Keyword classifier: {result.risk_analysis.risk_level} risk (experimental)
                </div>
              )}
            </div>

            {/* ANSWER */}

            {result.answer && (
              <div className="answer-block">
                <h3>Executive Summary</h3>
                <p>{result.answer}</p>
              </div>
            )}

            {/* SUMMARY */}

            {result.summary && (
              <div className="summary-box">
                <h3>Compliance Summary</h3>
                <p>{result.summary}</p>
              </div>
            )}

            {/* COMPLIANCE POINTS */}

            {result.compliance_points?.length > 0 && (
              <div className="points-section">
                <h3>Key Compliance Points</h3>

                <div className="points-grid">
                  {result.compliance_points.map((point, index) => (
                    <div className="point-card" key={index}>
                      {point}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {result.validation_errors?.length > 0 && (
              <p className="result-note is-error">
                The model response could not be validated, so it is shown as raw text.
              </p>
            )}
          </div>

          {/* META GRID */}

          <div className="meta-grid">

            {/* SOURCE EVIDENCE */}

            <div className="meta-card span-all">
              <h3>Source Evidence</h3>

              <SourceCards
                sources={result.source_evidence}
                emptyText="No supporting evidence was retrieved."
              />

              {result.invalid_citations?.length > 0 && (
                <p className="result-note">
                  The model cited source IDs that were not retrieved and were ignored:{" "}
                  {result.invalid_citations.join(", ")}
                </p>
              )}
            </div>

            {/* KEYWORD RISK CLASSIFIER */}

            {result.risk_analysis && (
              <div className="meta-card">
                <h3>Compliance Risk (experimental)</h3>

                <div className="risk-features">
                  <div
                    className={`risk-pill ${getRiskClass(result.risk_analysis.risk_level)}`}
                    style={{ width: "fit-content" }}
                  >
                    {result.risk_analysis.risk_level || "Low"} Risk
                  </div>

                  {result.risk_analysis.confidence != null && (
                    <div>
                      <strong>Keyword Classifier Confidence</strong>
                      <p className="meta-value">{result.risk_analysis.confidence}%</p>
                    </div>
                  )}

                  <div>
                    <strong>Top Risk Drivers</strong>
                    <div style={{ marginTop: "10px" }}>
                      {result.risk_analysis.risk_factors?.length ? (
                        result.risk_analysis.risk_factors.map((factor, index) => (
                          <div key={index} className="risk-row">
                            ✓ {factor}
                          </div>
                        ))
                      ) : (
                        <p>No significant risk indicators detected.</p>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* SYSTEM EVALUATION */}

            <div className="meta-card">
              <h3>System Evaluation</h3>

              <div className="evaluation-grid">
                {[
                  ["Response Time", result.response_time != null ? `${result.response_time} sec` : null],
                  ["Retrieved Chunks", result.retrieved_chunks],
                  ["Source Documents", result.source_documents],
                  ["Retrieval Method", result.retrieval_method],
                  ["Vector Database", result.vector_database],
                  ["LLM", result.llm_model],
                  [
                    "Sources Cited",
                    `${result.cited_source_ids?.length ?? 0} of ${result.retrieved_chunks ?? "--"}`,
                  ],
                ]
                  .filter(([, value]) => value !== null && value !== undefined && value !== "")
                  .map(([label, value]) => (
                    <div className="evaluation-row" key={label}>
                      <span>{label}</span>
                      <strong>{value}</strong>
                    </div>
                  ))}
              </div>
            </div>
          </div>

          {/* RAW JSON (collapsed, for debugging) */}

          <RawResponse data={result} />
        </section>
      )}

    </div>

  );
};

export default AskAI;
