import React, { useState } from "react";
import { useLocation } from "react-router-dom";

import "../layouts/MainLayout.css";
import Sidebar from "../components/Sidebar";
const pageDetails = {
  "/": {
    eyebrow: "Dashboard",
    title: "Regulatory Intelligence",
    signal: "Overview",
  },

  "/ask-ai": {
    eyebrow: "Evidence Workspace",
    title: "Ask RegMind AI",
    signal: "Answers cite retrieved RBI sources",
  },

  "/conflict-detection": {
    eyebrow: "Policy Intelligence",
    title: "Conflict Detection",
    signal: "Conflict / Stricter / Aligned / Unclear",
  },
};

const RegMindLogo = () => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="m12 2.8 7.7 4.1L12 11 4.3 6.9 12 2.8Z" />
    <path d="m4.3 11.5 7.7 4.1 7.7-4.1M4.3 16.1l7.7 4.1 7.7-4.1" />
  </svg>
);

const MainLayout = ({ children }) => {
  const location = useLocation();

  const page =
    pageDetails[location.pathname] ||
    pageDetails["/"];

  const [sidebarOpen, setSidebarOpen] = useState(false);

  const toggleSidebar = () =>
    setSidebarOpen((prev) => !prev);

  const closeSidebar = () =>
    setSidebarOpen(false);

  return (
    <div className="layout-shell">

      {/* ==========================
            Mobile Header
      =========================== */}

      <header className="mobile-header">

        <div className="mobile-brand">

          <div className="mobile-logo">

            <RegMindLogo />

          </div>

          <div className="mobile-brand-text">

            <span>RegMind AI</span>

            <small>
              Evidence Intelligence
            </small>

          </div>

        </div>

        <button
          className="mobile-toggle"
          onClick={toggleSidebar}
          aria-expanded={sidebarOpen}
          aria-label="Toggle Navigation"
        >

          <span />
          <span />
          <span />

        </button>

      </header>

      {/* ==========================
            Sidebar
      =========================== */}

      <div
        className={`sidebar-container ${
          sidebarOpen ? "open" : ""
        }`}
      >

        <button
          className="sidebar-overlay"
          onClick={closeSidebar}
          aria-label="Close Navigation"
        />

        <Sidebar />

      </div>

      {/* ==========================
              Main Content
      =========================== */}

      <main className="layout-content">

        {/* Background Glow */}

        <div className="layout-background"></div>

        {/* ======================
            Workspace Header
        ======================= */}

        <section className="workspace-header">

          <div className="workspace-left">

            <span className="workspace-eyebrow">

              {page.eyebrow}

            </span>

            <h1 className="workspace-title">

              {page.title}

            </h1>

          </div>

          <div className="workspace-right">

            <div className="status-chip">

              <span className="status-dot"></span>

              <span>

                {page.signal}

              </span>

            </div>

          </div>

        </section>

        <div className="workspace-divider"></div>
          {/* ======================
            Workspace Stage
        ======================= */}

        <section className="workspace-stage">

          <div className="workspace-card">

            {children}

          </div>

        </section>

      </main>

    </div>
  );
};

export default MainLayout;