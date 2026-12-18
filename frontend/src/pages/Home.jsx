import { Link } from "react-router-dom";

import {
  ShieldCheck,
  Database,
  FileText,
  Search,
  Cpu,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
} from "lucide-react";

import "../styles/Home.css";

const metrics = [
  {
    icon: <FileText size={24} />,
    value: "329",
    title: "Knowledge Base",
    subtitle: "Indexed chunks of the KYC Master Direction",
  },
  {
    icon: <Database size={24} />,
    value: "117",
    title: "Internal Policies",
    subtitle: "Indexed internal policy chunks",
  },
  {
    icon: <Search size={24} />,
    value: "Hybrid",
    title: "Retrieval Engine",
    subtitle: "Dense + BM25 Search",
  },
  {
    icon: <Cpu size={24} />,
    value: "120B",
    title: "AI Engine",
    subtitle: "GPT-OSS-120B via Groq API",
  },
];

const Home = () => {
  return (
    <div className="home-page">

      {/* ======================================================
                          HERO SECTION
      ======================================================= */}

      <section className="hero-section">

        <div className="hero-grid">

          {/* LEFT */}

          <div className="hero-left">

            <div className="hero-badge">

              <ShieldCheck size={16} />

              <span>AI-Powered Compliance Intelligence</span>

            </div>

            <h1>

              AI-Powered
              <span> Compliance Intelligence</span>
              <br />
              for Smarter Policy Analysis

            </h1>

            <p>

              RegMind AI is an AI-powered compliance assistant that analyzes regulatory documents, compares internal policies, identifies potential compliance conflicts, and delivers evidence-backed insights using hybrid retrieval and large language models.

            </p>

            <div className="hero-actions">

              <Link to="/ask-ai">

                <button className="primary-btn">

                  Launch Ask AI

                  <ArrowRight size={18} />

                </button>

              </Link>

              <Link to="/conflict-detection">

                <button className="secondary-btn">

                  Detect Conflicts

                </button>

              </Link>

            </div>

          </div>

          {/* RIGHT */}

          <div className="hero-right">

            <div className="ai-status-card">

              <div className="card-header">

                <BrainCircuit size={22} />

                <div>

                  <h3>AI Engine Components</h3>

                  <span>Configured stack (not a live health check)</span>

                </div>

              </div>

              <div className="status-list">

                <div className="status-item">

                  <CheckCircle2 size={18} />

                  <span>Groq API · GPT-OSS-120B</span>

                </div>

                <div className="status-item">

                  <CheckCircle2 size={18} />

                  <span>Pinecone vector index</span>

                </div>

                <div className="status-item">

                  <CheckCircle2 size={18} />

                  <span>Hybrid retrieval (vector + BM25)</span>

                </div>

                <div className="status-item">

                  <CheckCircle2 size={18} />

                  <span>Keyword-Based Risk Classification (Experimental)</span>

                </div>

              </div>

              <div className="status-divider"></div>

              <div className="engine-stats">

                <div>

                  <strong>329</strong>

                  <span>KYC Chunks</span>

                </div>

                <div>

                  <strong>117</strong>

                  <span>InternalPolicy Chunks</span>

                </div>

                <div>

                  <strong>4</strong>

                  <span>Conflict Classification Labels</span>

                </div>

              </div>

            </div>

          </div>

        </div>

      </section>

      {/* ======================================================
                        PLATFORM METRICS
      ======================================================= */}

      <section className="metrics-section">

        <div className="metrics-grid">

          {metrics.map((metric) => (

            <div
              className="metric-card"
              key={metric.title}
            >

              <div className="metric-icon">

                {metric.icon}

              </div>

              <h2>{metric.value}</h2>

              <h4>{metric.title}</h4>

              <p>{metric.subtitle}</p>

            </div>

          ))}

        </div>

      </section>

   

      {/* ======================================================
                        QUICK ACTIONS
      ======================================================= */}

      <section className="quick-actions-section">

        <div className="section-header">

          <span>WORKSPACE</span>

          <h2>Choose Your AI Workspace</h2>

          <p>
            Explore regulatory documents, ask context-aware compliance questions, and identify potential conflicts between regulatory requirements and internal organisational policies using AI-powered analysis.
          </p>

        </div>

        <div className="actions-grid">

          {/* ==========================================
                    ASK AI
          ========================================== */}

          <Link
            to="/ask-ai"
            className="action-card"
          >

            <div className="action-top">

              <div className="action-icon">

                <BrainCircuit size={28} />

              </div>

              <span className="action-tag">

                AI Assistant

              </span>

            </div>

            <h3>

              Ask RegMind AI

            </h3>

            <p>

              Interact with regulatory documents through conversational AI. Get context-aware answers powered by hybrid retrieval, with relevant source references to support the responses.

            </p>

            <div className="action-footer">

              <span>

                Launch Workspace

              </span>

              <ArrowRight size={18} />

            </div>

          </Link>

          {/* ==========================================
                  CONFLICT DETECTION
          ========================================== */}

          <Link
            to="/conflict-detection"
            className="action-card"
          >

            <div className="action-top">

              <div className="action-icon">

                <ShieldCheck size={28} />

              </div>

              <span className="action-tag">

                Risk Intelligence

              </span>

            </div>

            <h3>

              Detect Policy Conflicts

            </h3>

            <p>

             Submit an internal policy clause for comparison against retrieved regulatory provisions. Identify potential conflicts, stricter requirements, aligned clauses, or cases requiring manual review, supported by cited evidence.

            </p>

            <div className="action-footer">

              <span>

                Start Analysis

              </span>

              <ArrowRight size={18} />

            </div>

          </Link>

        </div>

      </section>

    </div>
  );
};

export default Home;
