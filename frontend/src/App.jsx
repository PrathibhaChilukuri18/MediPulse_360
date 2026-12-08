import { useState, useEffect } from "react";

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
  Link,
} from "react-router-dom";

import {
  ShieldAlert,
  ArrowLeft,
  Construction,
} from "lucide-react";

import Login from "./pages/Login";
import ExecutiveOverview from "./pages/ExecutiveOverview";
import LivePatientFlow from "./pages/LivePatientFlow";
import DepartmentPerformance from "./pages/DepartmentPerformance";
import BedWardMonitor from "./pages/BedWardMonitor";
import Patient360 from "./pages/Patient360";
import PredictiveAnalytics from "./pages/PredictiveAnalytics";
import AlertManagement from "./pages/AlertManagement";
import DataQuality from "./pages/DataQuality";
import MainLayout from "./layouts/MainLayout";


import {
  navigationItems,
  getDefaultRoute,
  canAccessRoute,
} from "./layouts/navigation";

import { clearAccessToken } from "./api";


/* Temporary dashboard page */

function PagePlaceholder({ item }) {
  const Icon = item.icon;

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">
          <h1 className="page-heading">
            {item.label}
          </h1>

          <p className="page-description">
            MediPulse 360 Healthcare Intelligence
          </p>
        </div>

        <span className="status-badge status-neutral">
          Under development
        </span>

      </div>

      <section
        className="card"
        style={{
          minHeight: "420px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
          gap: "16px",
        }}
      >

        <div
          style={{
            width: "80px",
            height: "80px",
            display: "grid",
            placeItems: "center",
            borderRadius: "20px",
            background: "#F0FDFA",
            color: "#0F766E",
            border: "1px solid #CCFBF1",
          }}
        >
          <Icon size={38} strokeWidth={1.7} />
        </div>

        <h2>{item.label}</h2>

        <p
          className="page-description"
          style={{ maxWidth: "440px" }}
        >
          This workspace is being configured
          with hospital analytics, interactive
          visualizations and backend data.
        </p>

        <span className="status-badge status-neutral">
          <Construction size={14} />
          Workspace configuration in progress
        </span>

      </section>

    </div>
  );
}


/* Unauthorized access page */

function Unauthorized({ user }) {
  return (
    <section
      className="card"
      style={{
        minHeight: "420px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        textAlign: "center",
        gap: "18px",
      }}
    >

      <ShieldAlert
        size={58}
        color="#DC2626"
        strokeWidth={1.6}
      />

      <h2>Access restricted</h2>

      <p
        className="page-description"
        style={{ maxWidth: "420px" }}
      >
        Your current role does not have
        permission to access this workspace.
        Please contact your system administrator
        if additional access is required.
      </p>

      {getDefaultRoute(user.role) !== "/unauthorized" && (
        <Link
          to={getDefaultRoute(user.role)}
          className="btn btn-primary"
        >
          <ArrowLeft size={17} />
          Return to workspace
        </Link>
      )}

    </section>
  );
}


/* Role-based route protection */

function ProtectedRoute({ user, children }) {
  const location = useLocation();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!canAccessRoute(user.role, location.pathname)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return children;
}


/* Application routing */

function AppRoutes() {
  const [user, setUser] = useState(null);

  function handleLogin(userData) {
    setUser(userData);
  }

  function handleLogout() {
    clearAccessToken();
    setUser(null);
  }

  useEffect(() => {
    function handleSessionExpired() {
      clearAccessToken();
      setUser(null);
    }

    window.addEventListener(
      "medipulse-session-expired",
      handleSessionExpired
    );

    return () => {
      window.removeEventListener(
        "medipulse-session-expired",
        handleSessionExpired
      );
    };
  }, []);

  return (
    <Routes>

      <Route
        path="/login"
        element={
          user ? (
            <Navigate
              to={getDefaultRoute(user.role)}
              replace
            />
          ) : (
            <Login onLogin={handleLogin} />
          )
        }
      />

      <Route
        element={
          user ? (
            <MainLayout
              user={user}
              onLogout={handleLogout}
            />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      >

        <Route
          index
          element={
            <Navigate
              to={
                user
                  ? getDefaultRoute(user.role)
                  : "/login"
              }
              replace
            />
          }
        />

        {navigationItems.map((item) => (
          <Route
            key={item.path}
            path={item.path}
            element={
              <ProtectedRoute user={user}>
               {item.path === "/dashboard" ? (
  <ExecutiveOverview user={user} />
) : item.path === "/live-flow" ? (
  <LivePatientFlow />
) : item.path === "/departments" ? (
  <DepartmentPerformance />
) : item.path === "/beds" ? (
  <BedWardMonitor />
) : item.path === "/patients" ? (
  <Patient360 />
) : item.path === "/forecasts" ? (
  <PredictiveAnalytics />
) : item.path === "/alerts" ? (
  <AlertManagement user={user} />
) : item.path === "/data-quality" ? (
  <DataQuality />
) : (
  <PagePlaceholder item={item} />
)}
</ProtectedRoute>            }
          />
        ))}

        <Route
          path="/unauthorized"
          element={
            user ? (
              <Unauthorized user={user} />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

      </Route>

      <Route
        path="*"
        element={
          <Navigate
            to={
              user
                ? getDefaultRoute(user.role)
                : "/login"
            }
            replace
          />
        }
      />

    </Routes>
  );
}


export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}