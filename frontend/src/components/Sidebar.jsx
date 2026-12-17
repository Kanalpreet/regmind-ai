import React from "react";
import { NavLink } from "react-router-dom";
import "./Sidebar.css";


const navItems = [
  {
    id: "01",
    title: "Overview",
    subtitle: "Platform Overview",
    path: "/",
    icon: (
      <>
        <path d="M3.5 10.5 12 3l8.5 7.5v9a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5v-9Z" />
        <path d="M9 21v-6h6v6" />
      </>
    ),
  },
  {
    id: "02",
    title: "Ask RegMind",
    subtitle: "Evidence Workspace",
    path: "/ask-ai",
    icon: (
      <>
        <path d="M20.5 11.5a7.8 7.8 0 0 1-8 7.5 9.5 9.5 0 0 1-3.3-.6L4 20l1.5-4a7.3 7.3 0 0 1-1-3.7 7.8 7.8 0 0 1 8-7.5 7.8 7.8 0 0 1 8 6.7Z" />
        <path
          d="M9 12h.01M12.5 12h.01M16 12h.01"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </>
    ),
  },
  {
    id: "03",
    title: "Conflict Scan",
    subtitle: "Policy Comparison",
    path: "/conflict-detection",
    icon: (
      <>
        <path d="M12 21s7.5-3.8 7.5-9.5V5.3L12 2.5 4.5 5.3v6.2C4.5 17.2 12 21 12 21Z" />
        <path d="M12 8v4M12 16h.01" strokeLinecap="round" />
      </>
    ),
  },
];

const Sidebar = () => {
  return (
    <aside className="sidebar">

      <div className="sidebar-glow"></div>

      <div className="brand">

        <div className="brand-logo">

          <span className="orbit orbit-one"></span>
          <span className="orbit orbit-two"></span>

          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path d="m12 2.8 7.7 4.1L12 11 4.3 6.9 12 2.8Z" />
            <path d="m4.3 11.5 7.7 4.1 7.7-4.1M4.3 16.1l7.7 4.1 7.7-4.1" />
          </svg>

        </div>

        <div className="brand-text">

          <h1>RegMind AI</h1>

          <span>Evidence Intelligence</span>

        </div>

      </div>

      <div className="status-card">

        <div className="status-top">

          <span className="status-dot"></span>

          <span>RBI KYC COMPLIANCE</span>

        </div>

        <strong>HYBRID RAG + GROQ LLM</strong>

      </div>

      <div className="nav-title">
        Command Center
      </div>

      <nav className="sidebar-nav">

        {navItems.map((item) => (

          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === "/"}
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >

            <div className="nav-number">

              {item.id}

            </div>

            <div className="nav-icon">

              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
              >
                {item.icon}
              </svg>

            </div>

            <div className="nav-content">

              <span className="nav-heading">
                {item.title}
              </span>

              <span className="nav-subtitle">
                {item.subtitle}
              </span>

            </div>

            <span className="nav-arrow">
              →
            </span>

          </NavLink>

        ))}

      </nav>

      <div className="sidebar-footer">

        <div className="footer-heading">

          KNOWLEDGE BASE

        </div>

        <div className="footer-item">

          <span className="green-dot"></span>

          <span>Session memory (in-process)</span>

        </div>

        <div className="footer-item">

          <span className="blue-dot"></span>

          <span>329 RBI chunks</span>

        </div>

        <div className="footer-item">

          <span className="amber-dot"></span>

          <span>117 policy chunks</span>

        </div>

        <div className="footer-version">

          v1.0

        </div>

      </div>

    </aside>
  );
};

export default Sidebar;