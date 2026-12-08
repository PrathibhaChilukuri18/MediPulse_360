import { useState } from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";
import Header from "./Header";
import "./MainLayout.css";

export default function MainLayout({
  user,
  onLogout,
}) {
  const [sidebarOpen, setSidebarOpen] =
    useState(false);

  return (
    <div className="app-layout">

      <Sidebar
        user={user}
        onLogout={onLogout}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="app-main">

        <Header
          user={user}
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main
          className="app-content"
          id="main-content"
        >
          <div className="app-content-inner">
            <Outlet />
          </div>
        </main>

        <footer className="app-footer">

          <div className="app-footer-brand">
            <strong>MediPulse 360</strong>

            <span>
              Healthcare Intelligence Platform
            </span>
          </div>

          <div className="app-footer-note">
            Synthetic healthcare data · Analytics
            demonstration
          </div>

          <div className="app-footer-version">
            Version 1.0
          </div>

        </footer>

      </div>

    </div>
  );
}