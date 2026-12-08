import {
  Activity,
  ChevronRight,
  LogOut,
  X,
} from "lucide-react";

import { NavLink } from "react-router-dom";
import { getNavigation } from "./navigation";
import "./Sidebar.css";

export default function Sidebar({
  user,
  onLogout,
  isOpen,
  onClose,
}) {
  const navigation = getNavigation(user.role);

  const displayName =
    user.full_name || user.username;

  const initials = displayName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join("");

  return (
    <>
      {isOpen && (
        <button
          className="sidebar-overlay"
          onClick={onClose}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`app-sidebar ${
          isOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="sidebar-brand">

          <div className="sidebar-brand-icon">
            <Activity
              size={25}
              strokeWidth={2.4}
            />
          </div>

          <div className="sidebar-brand-text">
            <h2>MediPulse 360</h2>
            <span>HEALTHCARE INTELLIGENCE</span>
          </div>

          <button
            className="sidebar-close"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>

        </div>

        <div className="sidebar-navigation">

          <p className="sidebar-section-label">
            COMMAND CENTER
          </p>

          <nav aria-label="Main navigation">

            {navigation.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end
                  onClick={onClose}
                  className={({ isActive }) =>
                    `sidebar-link ${
                      isActive
                        ? "sidebar-link-active"
                        : ""
                    }`
                  }
                >
                  <Icon
                    size={19}
                    strokeWidth={1.8}
                    className="sidebar-link-icon"
                  />

                  <span>{item.label}</span>

                  <ChevronRight
                    size={15}
                    className="sidebar-link-arrow"
                  />
                </NavLink>
              );
            })}

          </nav>
        </div>

        <div className="sidebar-bottom">

          <div className="sidebar-user">

            <div className="sidebar-avatar">
              {initials}
            </div>

            <div className="sidebar-user-info">
              <h3 title={displayName}>
                {displayName}
              </h3>

              <p>{user.role}</p>
            </div>

          </div>

          <button
            className="sidebar-logout"
            onClick={onLogout}
          >
            <LogOut size={18} />
            <span>Sign out</span>
          </button>

          <div className="sidebar-version">
            MediPulse 360 · v1.0
          </div>

        </div>

      </aside>
    </>
  );
}