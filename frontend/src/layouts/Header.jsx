import {
  Menu,
  House,
  ChevronRight,
  CalendarDays,
  Database,
} from "lucide-react";

import { useLocation } from "react-router-dom";
import { getNavigation } from "./navigation";
import "./Header.css";

export default function Header({
  user,
  onMenuClick,
}) {
  const location = useLocation();

  const navigation = getNavigation(user.role);

  const currentPage = navigation.find(
    (item) => item.path === location.pathname
  );

  const pageName =
    currentPage?.label || "Workspace";

  const displayName =
    user.full_name || user.username;

  const initials = displayName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join("");

  const currentDate = new Intl.DateTimeFormat(
    "en-IN",
    {
      day: "numeric",
      month: "short",
      year: "numeric",
    }
  ).format(new Date());

  return (
    <header className="app-header">

      <div className="header-left">

        <button
          className="header-menu-button"
          onClick={onMenuClick}
          aria-label="Open navigation"
        >
          <Menu size={23} />
        </button>

        <div className="header-location">

          <div className="header-breadcrumb">

            <House size={15} />

            <span className="breadcrumb-home">
              Workspace
            </span>

            <ChevronRight size={14} />

            <span className="breadcrumb-current">
              {pageName}
            </span>

          </div>

          <p className="header-subtitle">
            Hospital Command Center
          </p>

        </div>

      </div>

      <div className="header-right">

        <div
          className="header-data-status"
          title="Displaying stored data snapshots"
        >
          <Database size={15} />
          <span>Snapshot mode</span>
        </div>

        <div className="header-date">
          <CalendarDays size={17} />
          <span>{currentDate}</span>
        </div>

        <div className="header-divider" />

        <div className="header-profile">

          <div className="header-avatar">
            {initials}
          </div>

          <div className="header-profile-info">

            <h3>{displayName}</h3>

            <p>{user.role}</p>

          </div>

        </div>

      </div>

    </header>
  );
}