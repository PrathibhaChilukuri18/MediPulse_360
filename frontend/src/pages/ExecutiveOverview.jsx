import { useState, useEffect, useCallback } from "react";

import {
  BedDouble,
  Clock,
  CalendarDays,
  Stethoscope,
  FlaskConical,
  Pill,
  Building2,
  Activity,
  RefreshCw,
  AlertCircle,
  Database,
  UsersRound,
} from "lucide-react";

import api from "../api";
import KpiCard from "../components/KpiCard";
import ExecutiveCharts from "../components/ExecutiveCharts";
import { canAccessRoute } from "../layouts/navigation";

export default function ExecutiveOverview({ user }) {
  const [data, setData] = useState(null);
  const [retrievedAt, setRetrievedAt] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/dashboard");

      setData(response.data.data);
      setRetrievedAt(response.data.retrieved_at);
    } catch (err) {
      setError(
        err.response?.status === 403
          ? "You do not have permission to view this dashboard."
          : "Unable to retrieve hospital analytics. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  function formatNumber(value, decimals = 0) {
    if (value === null || value === undefined) {
      return "—";
    }

    return Number(value).toLocaleString("en-IN", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function allowedLink(path) {
    return canAccessRoute(user.role, path)
      ? path
      : undefined;
  }

  const metrics = data
    ? [
        {
          title: "Bed Occupancy",
          value: formatNumber(data.occupancy_rate, 2),
          unit: "%",
          description: `${formatNumber(data.occupied_beds)} of ${formatNumber(data.total_beds)} beds occupied`,
          icon: BedDouble,
          tone: "teal",
          to: allowedLink("/beds"),
        },
        {
          title: "Emergency Waiting",
          value: formatNumber(data.avg_waiting_minutes, 2),
          unit: "min",
          description: `${formatNumber(data.total_emergency_visits)} emergency visits`,
          icon: Clock,
          tone:
            data.avg_waiting_minutes > 30
              ? "amber"
              : "teal",
          to: allowedLink("/live-flow"),
        },
        {
          title: "Average Length of Stay",
          value: formatNumber(data.avg_length_of_stay_days, 2),
          unit: "days",
          description: `${formatNumber(data.total_discharged_inpatients)} discharged inpatients`,
          icon: CalendarDays,
          tone: "blue",
          to: allowedLink("/departments"),
        },
        {
          title: "Doctor Utilization",
          value: formatNumber(data.overall_utilization_percentage, 2),
          unit: "%",
          description: `${formatNumber(data.total_doctors)} doctors monitored`,
          icon: Stethoscope,
          tone: "teal",
          to: allowedLink("/departments"),
        },
        {
          title: "Laboratory Turnaround",
          value: formatNumber(data.avg_turnaround_minutes, 2),
          unit: "min",
          description: `${formatNumber(data.total_lab_tests)} laboratory tests`,
          icon: FlaskConical,
          tone: "amber",
          to: allowedLink("/departments"),
        },
        {
          title: "Pharmacy Stockout Risk",
          value: formatNumber(data.high_risk_medicines),
          description: `High-risk medicines out of ${formatNumber(data.total_medicines)}`,
          icon: Pill,
          tone:
            data.high_risk_medicines > 0
              ? "amber"
              : "teal",
        },
        {
          title: "Department Load",
          value: `${formatNumber(
            Number(data.high_load_departments) +
            Number(data.critical_load_departments)
          )} / ${formatNumber(data.total_departments)}`,
          description: "High or critical load departments",
          icon: Building2,
          tone:
            data.critical_load_departments > 0
              ? "red"
              : data.high_load_departments > 0
                ? "amber"
                : "teal",
          to: allowedLink("/departments"),
        },
        {
          title: "30-Day Readmission Rate",
          value: formatNumber(data.readmission_rate_percentage, 2),
          unit: "%",
          description: `${formatNumber(data.readmissions_within_30_days)} readmissions`,
          icon: Activity,
          tone: "blue",
        },
      ]
    : [];

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">
          <h1 className="page-heading">
            Executive Overview
          </h1>

          <p className="page-description">
            Hospital performance and operational intelligence
          </p>
        </div>

        <div className="page-actions">
          <button
            className="btn btn-secondary"
            onClick={fetchDashboard}
            disabled={loading}
          >
            <RefreshCw size={16} />
            {loading ? "Refreshing..." : "Refresh data"}
          </button>
        </div>

      </div>

      {loading && !data && (
        <div className="card loading-state">
          <div className="spinner" />
          <h3>Loading hospital analytics</h3>
          <p>Retrieving data from BigQuery...</p>
        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle size={36} color="#DC2626" />

          <h3>Unable to refresh dashboard</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchDashboard}
            disabled={loading}
          >
            Try again
          </button>

        </div>
      )}

      {data && (
        <>
          <section
            className="card"
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "16px",
              padding: "18px 22px",
            }}
          >

            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "14px",
              }}
            >

              <div
                style={{
                  background: "#F0FDFA",
                  color: "#0F766E",
                  padding: "12px",
                  borderRadius: "10px",
                  display: "flex",
                }}
              >
                <UsersRound size={25} />
              </div>

              <div>
                <h3>Hospital Activity Summary</h3>

                <p className="card-subtitle">
                  {formatNumber(data.total_visits)} recorded visits
                  {" · "}
                  {formatNumber(data.active_inpatients)} active inpatients
                  {" · "}
                  {formatNumber(data.total_departments)} departments
                </p>
              </div>

            </div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "8px",
                color: "#0F766E",
                fontSize: "12px",
              }}
            >
              <Database size={16} />
              BigQuery · Gold Layer
            </div>

          </section>

          <div>
            <h2
              className="card-title"
              style={{ marginBottom: "4px" }}
            >
              Key Performance Indicators
            </h2>

            <p className="card-subtitle">
              Eight core hospital performance metrics
            </p>
          </div>

          <div className="kpi-grid">

  {metrics.map((metric) => (
    <KpiCard
      key={metric.title}
      {...metric}
    />
  ))}

</div>

<ExecutiveCharts
  data={data}
  retrievedAt={retrievedAt}
/>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "10px",
              color: "#64748B",
              fontSize: "11px",
            }}
          >

            <span>
              Source: BigQuery Gold Executive Dashboard
            </span>

            <span>
              {error ? "Last successful retrieval: " : "Retrieved: "}
              {retrievedAt
                ? new Date(retrievedAt).toLocaleString("en-IN")
                : "Not available"}
            </span>

          </div>

        </>
      )}

    </div>
  );
}