import { useEffect, useRef, useState } from "react";
import { detectConflict } from "../services/api";
import SourceCards, { RawResponse } from "../components/SourceCards";
import { orderSources, shortSnippet } from "../utils/sources";
import "../styles/conflict.css";

const NO_PROVISION_TEXT =
  "No matching RBI provision found in the retrieved evidence.";

const hasText = (v) => typeof v === "string" && v.trim().length > 0;

const ConflictDetection = () => {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const resultsRef = useRef(null);

  // Bring each new result into view, starting at its top.
  useEffect(() => {
    if (result && resultsRef.current) {
      resultsRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [result]);

  const handleConflictCheck = async () => {
    if (!query.trim()) {
      setError("Please describe the policy or scenario.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setResult(null);

      const response = await detectConflict(query);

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

      {result && !loading && (() => {
        const sources = result.source_evidence || [];
        const topSource = orderSources(sources)[0];
        const rbiText = hasText(result.rbi_position)
          ? result.rbi_position
          : hasText(result.rbi_requirement)
          ? result.rbi_requirement
          : "";
        const policyText = hasText(result.internal_policy_position)
          ? result.internal_policy_position
          : hasText(result.policy_requirement)
          ? result.policy_requirement
          : "";
        const hasProvision =
          hasText(result.applicable_provision_quote) || hasText(result.comparison);

        return (
          <section className="results-section results-anchor" ref={resultsRef}>
            {/* SUMMARY */}

            <div
              className={`summary-banner ${
                result.conflict_detected || result.classification === "UNCLEAR"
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

                {hasText(result.reason) && <p>{result.reason}</p>}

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
                style={{ marginBottom: "24px", borderLeft: "4px solid #f59e0b" }}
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
                      className={`severity-badge ${getSeverityClass(result.risk_level)}`}
                    >
                      {result.risk_level} Risk
                    </span>
                  )}
                </div>

                <div
                  className="comparison-layout"
                  style={policyText ? undefined : { gridTemplateColumns: "1fr" }}
                >
                  {/* INTERNAL POLICY */}

                  {policyText && (
                    <>
                      <div className="compare-col">
                        <div className="section-label">Internal Policy</div>
                        <div className="content-box">{policyText}</div>
                      </div>

                      <div className="vs-divider">VS</div>
                    </>
                  )}

                  {/* REFERENCE FRAMEWORK */}

                  <div className="compare-col">
                    <div className="section-label">Reference Framework</div>

                    <div className="content-box regulation">
                      {rbiText ? (
                        rbiText
                      ) : topSource ? (
                        <div className="top-source">
                          <span className="top-source-label">
                            {topSource.cited ? "Cited source" : "Closest retrieved source"}
                          </span>
                          <span className="top-source-meta">
                            [{topSource.source_id}] {topSource.document} ·{" "}
                            {topSource.page_range}
                            {topSource.clause_marker
                              ? ` · clause ${topSource.clause_marker}`
                              : ""}
                          </span>
                          {hasText(topSource.snippet) && (
                            <span>{shortSnippet(topSource.snippet, 260)}</span>
                          )}
                        </div>
                      ) : (
                        <span className="fallback-text">{NO_PROVISION_TEXT}</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* RECOMMENDATION */}

              {hasText(result.recommendation) && (
                <div className="glass-card">
                  <h3>Recommendation</h3>

                  <div className="recommendation-list">
                    <div className="recommendation-item">
                      <div className="rec-number">1</div>
                      <p>{result.recommendation}</p>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* PROVISION AND COMPARISON */}

            {hasProvision && (
              <div className="glass-card result-block">
                <h3>Applicable RBI Provision</h3>

                {hasText(result.applicable_provision_quote) && (
                  <blockquote
                    className="content-box regulation"
                    style={{ margin: "12px 0", fontStyle: "italic", minHeight: 0 }}
                  >
                    "{result.applicable_provision_quote}"
                    {result.cited_source_ids?.length > 0 && (
                      <span style={{ fontStyle: "normal" }}>
                        {" "}[{result.cited_source_ids.join(", ")}]
                      </span>
                    )}
                  </blockquote>
                )}

                {hasText(result.comparison) && (
                  <>
                    <div className="section-label">Comparison</div>
                    <p>{result.comparison}</p>
                  </>
                )}
              </div>
            )}

            {/* RETRIEVED RBI EVIDENCE */}

            <div className="glass-card result-block">
              <h3>Retrieved RBI Evidence</h3>

              <SourceCards
                sources={sources}
                emptyText={NO_PROVISION_TEXT}
              />

              {result.invalid_citations?.length > 0 && (
                <p className="result-note">
                  Ignored citations to sources that were not retrieved:{" "}
                  {result.invalid_citations.join(", ")}
                </p>
              )}

              {result.validation_warnings?.length > 0 && (
                <p className="result-note">
                  Validation warnings: {result.validation_warnings.join("; ")}
                </p>
              )}
            </div>

            {/* RAW JSON (collapsed, for debugging) */}

            <RawResponse data={result} />
          </section>
        );
      })()}
    </div>
  );
};

export default ConflictDetection;
