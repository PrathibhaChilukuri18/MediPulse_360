import {
  useState,
  useEffect,
  useCallback,
} from "react";

import {
  BellRing,
  Bell,
  AlertTriangle,
  ShieldAlert,
  Clock,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Mail,
  History,
  Info,
  Search,
  X,
} from "lucide-react";

import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
} from "recharts";

import api from "../api";
import KpiCard from "../components/KpiCard";

import "../components/ExecutiveCharts.css";
import "./AlertManagement.css";

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString("en-IN");
}

function StatusBadge({ value }) {
  const tones = {
    Critical: "status-critical",
    Warning: "status-warning",
    Open: "status-warning",
    Acknowledged: "status-neutral",
    Resolved: "status-success",
    Sent: "status-success",
    Failed: "status-critical",
    Pending: "status-warning",
  };

  return (
    <span
      className={`status-badge ${
        tones[value] || "status-neutral"
      }`}
    >
      {value || "Unknown"}
    </span>
  );
}

export default function AlertManagement({ user }) {
  const isAdmin =
    user?.role === "Hospital Administrator";

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [severity, setSeverity] = useState("All");
  const [status, setStatus] = useState("All");
  const [search, setSearch] = useState("");

  const [selectedAlert, setSelectedAlert] =
    useState(null);

  const [acknowledging, setAcknowledging] =
    useState(false);

  const [actionError, setActionError] =
    useState("");

  const fetchAlerts = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const endpoint = isAdmin
        ? "/alerts?limit=500"
        : "/alerts/my-department";

      const response = await api.get(endpoint);

      setData(response.data);
    } catch {
      setError(
        "Unable to retrieve alert records. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);

  const summary = data?.summary || {};
  const alerts = data?.alerts || [];

  const notifications =
    data?.notifications || [];

  const auditHistory =
    data?.audit_history || [];

  const total = Number(
    summary.total_alerts ?? alerts.length
  );

  const critical = Number(
    summary.critical_alerts ??
      alerts.filter(
        (row) => row.severity === "Critical"
      ).length
  );

  const warning = Number(
    summary.warning_alerts ??
      alerts.filter(
        (row) => row.severity === "Warning"
      ).length
  );

  const open = Number(
    summary.open_alerts ??
      alerts.filter(
        (row) => row.status === "Open"
      ).length
  );

  const acknowledged = Number(
    summary.acknowledged_alerts ??
      alerts.filter(
        (row) => row.status === "Acknowledged"
      ).length
  );

  const resolved = Number(
    summary.resolved_alerts ??
      alerts.filter(
        (row) => row.status === "Resolved"
      ).length
  );

  const severityChart = [
    {
      name: "Critical",
      value: critical,
      color: "#DC2626",
    },
    {
      name: "Warning",
      value: warning,
      color: "#D97706",
    },
  ];

  const statusChart = [
    {
      name: "Open",
      value: open,
      color: "#2563EB",
    },
    {
      name: "Acknowledged",
      value: acknowledged,
      color: "#0D9488",
    },
    {
      name: "Resolved",
      value: resolved,
      color: "#16A34A",
    },
  ];

  const filteredAlerts = alerts.filter((row) => {
    const matchesSeverity =
      severity === "All" ||
      row.severity === severity;

    const matchesStatus =
      status === "All" ||
      row.status === status;

    const searchableText = [
      row.alert_id,
      row.title,
      row.message,
      row.entity_name,
      row.entity_id,
      row.rule_name,
      row.recipient_role,
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();

    const matchesSearch =
      searchableText.includes(
        search.trim().toLowerCase()
      );

    return (
      matchesSeverity &&
      matchesStatus &&
      matchesSearch
    );
  });

  function resetFilters() {
    setSeverity("All");
    setStatus("All");
    setSearch("");
  }

  async function acknowledgeAlert() {
    if (
      !selectedAlert ||
      !isAdmin ||
      acknowledging
    ) {
      return;
    }

    setAcknowledging(true);
    setActionError("");
    setSuccess("");

    try {
      await api.post(
        `/alerts/${encodeURIComponent(
          selectedAlert.alert_id
        )}/acknowledge`,
        {
          acknowledged_by: user.username,
        }
      );

      setSuccess(
        "Alert acknowledged successfully."
      );

      setSelectedAlert(null);

      await fetchAlerts();
    } catch (err) {
      const detail = err.response?.data?.detail;

      setActionError(
        typeof detail === "string"
          ? detail
          : "Unable to acknowledge this alert."
      );
    } finally {
      setAcknowledging(false);
    }
  }

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Alert Management
          </h1>

          <p className="page-description">
            Automated hospital risk monitoring
            and operational response
          </p>

        </div>

        <button
          className="btn btn-secondary"
          onClick={fetchAlerts}
          disabled={loading}
        >
          <RefreshCw size={16} />

          {loading
            ? "Refreshing..."
            : "Refresh alerts"}
        </button>

      </div>

      {loading && !data && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>Loading operational alerts</h3>

          <p>
            Retrieving alert and notification
            records...
          </p>

        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle
            size={32}
            color="#DC2626"
          />

          <h3>Alerts unavailable</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchAlerts}
            disabled={loading}
          >
            Try again
          </button>

        </div>
      )}

      {success && (
        <div
          className="alert-success-message"
          role="status"
        >

          <CheckCircle2 size={20} />

          <span>{success}</span>

          <button
            type="button"
            aria-label="Dismiss message"
            onClick={() => setSuccess("")}
          >
            <X size={17} />
          </button>

        </div>
      )}

      {data && (
        <>

          <section className="card alert-banner">

            <div className="alert-banner-icon">
              <BellRing size={28} />
            </div>

            <div className="alert-banner-content">

              <h2>
                {import.meta.env.VITE_ALERT_SNAPSHOT === "true" ? "Saved Alert Snapshot" : "Automated Alert Intelligence"}
              </h2>

              <p>
                {import.meta.env.VITE_ALERT_SNAPSHOT === "true" ? "Saved synthetic alerts for demonstration. Automatic notifications are disabled." : "Rule-based hospital monitoring and alert lifecycle management"}
              </p>

            </div>

            <span className="status-badge status-neutral">
              {isAdmin
                ? "Hospital-wide access"
                : "Department access"}
            </span>

          </section>

          <div className="kpi-grid">

            <KpiCard
              title="Total Alerts"
              value={total}
              description="Recorded operational alerts"
              icon={Bell}
              tone="teal"
            />

            <KpiCard
              title="Critical Alerts"
              value={critical}
              description="Critical severity records"
              icon={ShieldAlert}
              tone="red"
            />

            <KpiCard
              title="Warning Alerts"
              value={warning}
              description="Warning severity records"
              icon={AlertTriangle}
              tone="amber"
            />

            <KpiCard
              title="Open Alerts"
              value={open}
              description="Awaiting operational response"
              icon={Clock}
              tone="blue"
            />

          </div>

          <div className="alert-chart-grid">

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Alert Severity Distribution
                  </h2>

                  <p className="card-subtitle">
                    Operational alerts by severity
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <ShieldAlert size={22} />
                </div>

              </div>

              {total > 0 ? (
                <div className="alert-donut">

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <PieChart>

                      <Pie
                        data={severityChart}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius="58%"
                        outerRadius="83%"
                        paddingAngle={2}
                        stroke="#FFFFFF"
                        strokeWidth={2}
                      >

                        {severityChart.map((row) => (
                          <Cell
                            key={row.name}
                            fill={row.color}
                          />
                        ))}

                      </Pie>

                      <Tooltip />

                    </PieChart>

                  </ResponsiveContainer>

                  <div className="alert-donut-center">

                    <strong>{total}</strong>

                    <span>Total alerts</span>

                  </div>

                </div>
              ) : (
                <div className="empty-state">
                  No alerts recorded.
                </div>
              )}

              <div className="alert-chart-legend">

                {severityChart.map((row) => (
                  <div key={row.name}>

                    <span
                      className="alert-color-dot"
                      style={{
                        background: row.color,
                      }}
                    />

                    <span>{row.name}</span>

                    <strong>{row.value}</strong>

                    <span>
                      {total
                        ? (
                            (row.value / total) *
                            100
                          ).toFixed(1)
                        : "0.0"}%
                    </span>

                  </div>
                ))}

              </div>

            </section>

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Alert Status Distribution
                  </h2>

                  <p className="card-subtitle">
                    Operational response progress
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <CheckCircle2 size={22} />
                </div>

              </div>

              <div className="alert-status-bars">

                {statusChart.map((row) => (
                  <div
                    className="alert-status-item"
                    key={row.name}
                  >

                    <div className="alert-status-label">

                      <span>{row.name}</span>

                      <strong>{row.value}</strong>

                    </div>

                    <div className="alert-progress-track">

                      <div
                        className="alert-progress-fill"
                        style={{
                          background: row.color,
                          width: `${
                            total
                              ? (row.value / total) *
                                100
                              : 0
                          }%`,
                        }}
                      />

                    </div>

                    <span className="alert-status-percent">

                      {total
                        ? (
                            (row.value / total) *
                            100
                          ).toFixed(1)
                        : "0.0"}%

                      of recorded alerts

                    </span>

                  </div>
                ))}

              </div>

            </section>

          </div>

          <section className="card alert-center">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Operational Alert Center
                </h2>

                <p className="card-subtitle">
                  Review and manage detected
                  operational risks
                </p>

              </div>

              <span className="status-badge status-neutral">
                {filteredAlerts.length} alerts
              </span>

            </div>

            <div className="filter-toolbar">

              <div className="filter-group">

                <label htmlFor="alert-severity">
                  Severity
                </label>

                <select
                  id="alert-severity"
                  className="form-control"
                  value={severity}
                  onChange={(event) =>
                    setSeverity(event.target.value)
                  }
                >

                  <option value="All">
                    All severities
                  </option>

                  <option value="Critical">
                    Critical
                  </option>

                  <option value="Warning">
                    Warning
                  </option>

                </select>

              </div>

              <div className="filter-group">

                <label htmlFor="alert-status">
                  Status
                </label>

                <select
                  id="alert-status"
                  className="form-control"
                  value={status}
                  onChange={(event) =>
                    setStatus(event.target.value)
                  }
                >

                  <option value="All">
                    All statuses
                  </option>

                  <option value="Open">
                    Open
                  </option>

                  <option value="Acknowledged">
                    Acknowledged
                  </option>

                  <option value="Resolved">
                    Resolved
                  </option>

                </select>

              </div>

              <div className="filter-group">

                <label htmlFor="alert-search">
                  Search alerts
                </label>

                <input
                  id="alert-search"
                  className="form-control"
                  placeholder="Medicine, rule or alert..."
                  value={search}
                  onChange={(event) =>
                    setSearch(event.target.value)
                  }
                />

              </div>

              <button
                className="btn btn-secondary"
                onClick={resetFilters}
              >
                Reset filters
              </button>

            </div>

            {filteredAlerts.length === 0 ? (
              <div className="empty-state">

                <Search size={28} />

                <h3>No matching alerts</h3>

                <p>
                  Change the filters or refresh
                  the alert records.
                </p>

              </div>
            ) : (
              <div className="alert-record-list">

                {filteredAlerts.map((row) => (
                  <article
                    key={row.alert_id}
                    className={`alert-record ${
                      row.severity === "Critical"
                        ? "alert-record-critical"
                        : "alert-record-warning"
                    }`}
                  >

                    <div className="alert-record-icon">

                      <AlertTriangle size={23} />

                    </div>

                    <div className="alert-record-content">

                      <div className="alert-record-heading">

                        <h3>
                          {row.title ||
                            row.entity_name ||
                            "Operational alert"}
                        </h3>

                        <StatusBadge
                          value={row.severity}
                        />

                        <StatusBadge
                          value={row.status}
                        />

                      </div>

                      <p className="alert-record-message">
                        {row.message}
                      </p>

                      <div className="alert-record-metadata">

                        <span>
                          Entity:{" "}
                          <strong>
                            {row.entity_name || "—"}
                          </strong>
                        </span>

                        <span>
                          Observed:{" "}
                          <strong>
                            {row.observed_value ?? "—"}
                          </strong>
                        </span>

                        <span>
                          Threshold:{" "}
                          <strong>
                            {row.threshold_value ?? "—"}
                          </strong>
                        </span>

                        <span>
                          Assigned to:{" "}
                          <strong>
                            {row.recipient_role || "—"}
                          </strong>
                        </span>

                      </div>

                      <div className="alert-record-time">

                        <Clock size={13} />

                        {formatDate(row.created_at)}

                      </div>

                      {row.acknowledged_by && (
                        <div className="alert-record-time">

                          <CheckCircle2 size={13} />

                          Acknowledged by{" "}
                          {row.acknowledged_by}

                          {" · "}

                          {formatDate(
                            row.acknowledged_at
                          )}

                        </div>
                      )}

                    </div>

                    <div className="alert-record-actions">

                      <button
                        className="btn btn-secondary"
                        onClick={() => {
                          setActionError("");
                          setSelectedAlert(row);
                        }}
                      >
                        View details
                      </button>

                    </div>

                  </article>
                ))}

              </div>
            )}

          </section>

          {isAdmin && (
            <>

              <section className="card alert-history-card">

                <div className="chart-card-header">

                  <div>

                    <h2 className="card-title">
                      {import.meta.env.VITE_ALERT_SNAPSHOT === "true" ? "Historical Notification Delivery" : "Notification Delivery History"}
                    </h2>

                    <p className="card-subtitle">
                      {import.meta.env.VITE_ALERT_SNAPSHOT === "true" ? "Previously recorded delivery results. Recipient details hidden." : "Recorded email and webhook delivery attempts"}
                    </p>

                  </div>

                  <div className="executive-chart-icon">
                    <Mail size={22} />
                  </div>

                </div>

                {notifications.length === 0 ? (
                  <div className="alert-notification-empty">

                    <Mail size={32} />

                    <h3>
                      No notification records yet
                    </h3>

                    <p>
                      Actual notification delivery
                      has not been recorded.
                    </p>

                  </div>
                ) : (
                  <div className="table-container">

                    <table className="data-table">

                      <thead>

                        <tr>
                          <th>Channel</th>
                          <th>Recipient</th>
                          <th>Status</th>
                          <th>Attempts</th>
                          <th>Created</th>
                          <th>Sent At</th>
                          <th>Error</th>
                        </tr>

                      </thead>

                      <tbody>

                        {notifications.map(
                          (row, index) => (
                            <tr
                              key={
                                row.notification_id ||
                                index
                              }
                            >

                              <td>
                                {row.channel || "—"}
                              </td>

                              <td>
                                {row.recipient || "—"}
                              </td>

                              <td>
                                <StatusBadge
                                  value={
                                    row.delivery_status
                                  }
                                />
                              </td>

                              <td>
                                {row.attempt_count ?? 0}
                              </td>

                              <td>
                                {formatDate(
                                  row.created_at
                                )}
                              </td>

                              <td>
                                {formatDate(
                                  row.sent_at
                                )}
                              </td>

                              <td>
                                {row.error_message || "—"}
                              </td>

                            </tr>
                          )
                        )}

                      </tbody>

                    </table>

                  </div>
                )}

              </section>

              <section className="card alert-history-card">

                <div className="chart-card-header">

                  <div>

                    <h2 className="card-title">
                      Alert Audit Trail
                    </h2>

                    <p className="card-subtitle">
                      Recorded alert lifecycle
                      and accountability history
                    </p>

                  </div>

                  <div className="executive-chart-icon">
                    <History size={22} />
                  </div>

                </div>

                {auditHistory.length === 0 ? (
                  <div className="empty-state">
                    No audit records available.
                  </div>
                ) : (
                  <div className="table-container">

                    <table className="data-table">

                      <thead>

                        <tr>
                          <th>Action Time</th>
                          <th>Alert ID</th>
                          <th>Action</th>
                          <th>Performed By</th>
                          <th>Previous Status</th>
                          <th>New Status</th>
                          <th>Details</th>
                        </tr>

                      </thead>

                      <tbody>

                        {auditHistory.map(
                          (row, index) => (
                            <tr
                              key={row.audit_id || index}
                            >

                              <td>
                                {formatDate(
                                  row.action_time
                                )}
                              </td>

                              <td>
                                {row.alert_id}
                              </td>

                              <td>
                                <strong>
                                  {row.action}
                                </strong>
                              </td>

                              <td>
                                {row.performed_by || "—"}
                              </td>

                              <td>
                                {row.previous_status || "—"}
                              </td>

                              <td>
                                <StatusBadge
                                  value={row.new_status}
                                />
                              </td>

                              <td>
                                {row.details || "—"}
                              </td>

                            </tr>
                          )
                        )}

                      </tbody>

                    </table>

                  </div>
                )}

              </section>

            </>
          )}

          <div className="alert-access-note">

            <Info size={17} />

            <span>
              Alerts are generated from synthetic
              hospital data. Acknowledgement records
              receipt of an alert and does not
              indicate that the underlying issue
              has been resolved.
            </span>

          </div>

          <div className="alert-source-footer">

            <span>
              Source: MediPulse 360 Alert Database
            </span>

            <span>
              Retrieved:{" "}
              {data.retrieved_at
                ? formatDate(data.retrieved_at)
                : "Not available"}
            </span>

          </div>

        </>
      )}

      {selectedAlert && (
        <div className="alert-modal-overlay">

          <section
            className="alert-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="alert-modal-title"
          >

            <div className="alert-modal-header">

              <div>

                <h2 id="alert-modal-title">
                  Alert Details
                </h2>

                <p>
                  Operational alert information
                </p>

              </div>

              <button
                className="btn btn-secondary"
                aria-label="Close alert details"
                disabled={acknowledging}
                onClick={() =>
                  setSelectedAlert(null)
                }
              >
                <X size={19} />
              </button>

            </div>

            <div className="alert-modal-badges">

              <StatusBadge
                value={selectedAlert.severity}
              />

              <StatusBadge
                value={selectedAlert.status}
              />

            </div>

            <h3>
              {selectedAlert.title ||
                selectedAlert.entity_name}
            </h3>

            <p className="alert-modal-message">
              {selectedAlert.message}
            </p>

            <div className="alert-modal-grid">

              {[
                [
                  "Alert ID",
                  selectedAlert.alert_id,
                ],
                [
                  "Monitoring Rule",
                  selectedAlert.rule_name,
                ],
                [
                  "Entity",
                  selectedAlert.entity_name,
                ],
                [
                  "Observed Value",
                  selectedAlert.observed_value,
                ],
                [
                  "Threshold",
                  selectedAlert.threshold_value,
                ],
                [
                  "Assigned Role",
                  selectedAlert.recipient_role,
                ],
                [
                  "Created At",
                  formatDate(
                    selectedAlert.created_at
                  ),
                ],
                [
                  "Source",
                  selectedAlert.source,
                ],
                [
                  "Acknowledged By",
                  selectedAlert.acknowledged_by,
                ],
                [
                  "Acknowledged At",
                  formatDate(
                    selectedAlert.acknowledged_at
                  ),
                ],
              ].map(([label, value]) => (
                <div key={label}>

                  <span>{label}</span>

                  <strong>{value ?? "—"}</strong>

                </div>
              ))}

            </div>

            {actionError && (
              <div
                className="error-message"
                role="alert"
              >
                {actionError}
              </div>
            )}

            {isAdmin &&
              selectedAlert.status === "Open" && (
                <div className="alert-access-note">

                  <Info size={17} />

                  <span>
                    Acknowledging this alert will
                    record your username and update
                    its status in the audit database.
                  </span>

                </div>
              )}

            <div className="alert-modal-footer">

              <button
                className="btn btn-secondary"
                disabled={acknowledging}
                onClick={() =>
                  setSelectedAlert(null)
                }
              >
                Close
              </button>

              {isAdmin &&
                selectedAlert.status === "Open" && (
                  <button
                    className="btn btn-primary"
                    disabled={acknowledging}
                    onClick={acknowledgeAlert}
                  >

                    <CheckCircle2 size={17} />

                    {acknowledging
                      ? "Acknowledging..."
                      : "Acknowledge alert"}

                  </button>
                )}

            </div>

          </section>

        </div>
      )}

    </div>
  );
}