import { useState } from "react";
import { detectConflict } from "../services/api";
import "../styles/conflict.css";

const ConflictDetection = () => {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const handleConflictCheck = async () => {
    if (!query.trim()) {
      setError("Please describe the policy or scenario.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const response = await detectConflict(query);

      console.log("Conflict Response:", response);

      setResult(response);
    } catch (err) {
      setError(err.message || "Failed to analyze conflicts.");
    } finally {
      setLoading(false);
    }
  };

  const getSeverityClass = (severity) => {
    const s = severity?.toLowerCase();

    if (s === "high" || s === "critical") return "severity-high";
    if (s === "medium") return "severity-medium";

    return "severity-low";
  };

  return (
    <div className="conflict-page">
      {/* HEADER */}

      <section className="conflict-header">
        <div className="header-pill">AI POLICY COMPARISON</div>

        <h1>Policy Conflict Detection</h1>

        <p>
          Cross-reference internal policies against regulatory guidance using
          comparative AI reasoning.
        </p>
      </section>

      {/* SEARCH */}

      <section className="conflict-search">
        <div className="search-card">
          <label>Describe Policy or Scenario</label>

          <textarea
            className="conflict-input"
            placeholder="Describe the policy or compliance scenario..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />

          <div className="search-footer">
            <span>{query.length} characters</span>

            <button
              className="analyze-btn"
              onClick={handleConflictCheck}
              disabled={loading}
            >
              {loading ? "Analyzing..." : "Check Conflicts"}
            </button>
          </div>
        </div>

        {error && <div className="error-box">{error}</div>}
      </section>

      {/* LOADING */}

      {loading && (
        <div className="loading-box">
          <div className="loader"></div>

          <p>
            Comparing internal policies with regulatory frameworks...
          </p>
        </div>
      )}

      {/* RESULTS */}

      {result && !loading && (
        <section className="results-section">
          {/* SUMMARY */}

          <div
            className={`summary-banner ${
              result.conflict_detected ||
              result.classification === "UNCLEAR"
                ? "has-conflict"
                : "no-conflict"
            }`}
          >
            <div className="summary-icon">
              {result.conflict_detected
                ? "!"
                : result.classification === "UNCLEAR"
                ? "?"
                : "✓"}
            </div>

            <div>
              <h3>
                {result.conflict_detected
                  ? "Potential Conflict Detected"
                  : result.classification === "UNCLEAR"
                  ? "Unable to Determine: Manual Review Needed"
                  : result.classification === "STRICTER"
                  ? "No Conflict: Internal Policy Is Stricter"
                  : result.classification === "ALIGNED"
                  ? "No Conflict: Aligned with RBI"
                  : "No Major Conflicts Found"}
              </h3>

              <p>{result.reason}</p>

              {result.classification && (
                <p style={{ marginTop: "8px", fontSize: "13px", fontWeight: 600 }}>
                  Classification: {result.classification}
                  {result.needs_review ? " · Manual review required" : ""}
                </p>
              )}
            </div>
          </div>

          {/* MANUAL REVIEW NOTICE */}

          {result.needs_review && (
            <div
              className="glass-card"
              style={{ marginTop: "20px", borderLeft: "4px solid #f59e0b" }}
            >
              <h3>Manual Review Required</h3>
              <p>
                {result.validation_errors?.length
                  ? "The model response failed validation, so no compliance conclusion was drawn."
                  : "The retrieved RBI evidence was insufficient or ambiguous for this clause."}{" "}
                A compliance officer should compare the clause with the RBI Master Direction directly.
              </p>
              {result.validation_errors?.length > 0 && (
                <ul style={{ marginTop: "8px", fontSize: "13px" }}>
                  {result.validation_errors.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {/* MAIN GRID */}

          <div className="analysis-grid">
            {/* COMPARISON */}

            <div className="glass-card">
              <div className="card-top">
                <h3>Detailed Comparison</h3>

                {result.risk_level && (
                  <span
                    className={`severity-badge ${getSeverityClass(
                      result.risk_level
                    )}`}
                  >
                    {result.risk_level} Risk
                  </span>
                )}
              </div>

              <div className="comparison-layout">
                {/* INTERNAL POLICY */}

                <div>
                  <div className="section-label">
                    Internal Policy
                  </div>

                  <div className="content-box">
                    {result.internal_policy_position}
                  </div>
                </div>

                {/* DIVIDER */}

                <div className="vs-divider">VS</div>

                {/* Reference framework */}

                <div>
                  <div className="section-label">
                    Reference Framework
                  </div>

                  <div className="content-box regulation">
                    {result.rbi_position}
                  </div>
                </div>
              </div>
            </div>

            {/* RECOMMENDATION */}

            <div className="glass-card">
              <h3>Recommendation</h3>

              <div className="recommendation-list">
                <div className="recommendation-item">
                  <div className="rec-number">1</div>

                  <p>{result.recommendation}</p>
                </div>
              </div>
            </div>
          </div>

          {/* PROVISION AND COMPARISON */}

          {(result.applicable_provision_quote || result.comparison) && (
            <div className="glass-card" style={{ marginTop: "25px" }}>
              <h3>Applicable RBI Provision</h3>

              {result.applicable_provision_quote && (
                <blockquote
                  className="content-box regulation"
                  style={{ margin: "12px 0", fontStyle: "italic" }}
                >
                  "{result.applicable_provision_quote}"
                  {result.cited_source_ids?.length > 0 && (
                    <span style={{ fontStyle: "normal" }}>
                      {" "}[{result.cited_source_ids.join(", ")}]
                    </span>
                  )}
                </blockquote>
              )}

              {result.comparison && (
                <>
                  <div className="section-label">Comparison</div>
                  <p>{result.comparison}</p>
                </>
              )}
            </div>
          )}

          {/* CITED RBI EVIDENCE */}

          {result.source_evidence?.length > 0 && (
            <div className="glass-card" style={{ marginTop: "25px" }}>
              <h3>Retrieved RBI Evidence</h3>

              <ul style={{ listStyle: "none", padding: 0, marginTop: "12px" }}>
                {result.source_evidence.map((src) => (
                  <li
                    key={src.source_id}
                    style={{
                      padding: "8px 0",
                      fontWeight: src.cited ? 700 : 400,
                      opacity: src.cited ? 1 : 0.7,
                    }}
                  >
                    [{src.source_id}] {src.document} · {src.page_range}
                    {src.clause_marker ? ` · clause ${src.clause_marker}` : ""}
                    {src.cited ? " · cited" : ""}
                  </li>
                ))}
              </ul>

              {result.invalid_citations?.length > 0 && (
                <p style={{ fontSize: "13px", color: "#b45309" }}>
                  Ignored citations to sources that were not retrieved:{" "}
                  {result.invalid_citations.join(", ")}
                </p>
              )}

              {result.validation_warnings?.length > 0 && (
                <p style={{ fontSize: "13px", color: "#b45309" }}>
                  Validation warnings: {result.validation_warnings.join("; ")}
                </p>
              )}
            </div>
          )}

          {/* RAW JSON (Helpful for debugging) */}

          <div className="glass-card" style={{ marginTop: "25px" }}>
            <h3>AI Response</h3>

            <pre
              style={{
                whiteSpace: "pre-wrap",
                color: "#d9d9d9",
                fontSize: "14px",
              }}
            >
              {JSON.stringify(result, null, 2)}
            </pre>
          </div>
        </section>
      )}
    </div>
  );
};

export default ConflictDetection;
