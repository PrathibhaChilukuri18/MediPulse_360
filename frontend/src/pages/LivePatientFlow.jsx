import { Clock3 as OperationalClock, AlertTriangle as OperationalWarning, UsersRound as OperationalQueue } from "lucide-react";
import { useState, useEffect, useCallback } from "react";

import {
  Ambulance,
  LogIn,
  LogOut,
  BedDouble,
  RefreshCw,
  Radio,
  AlertCircle,
  Search,
} from "lucide-react";

import api from "../api";
import KpiCard from "../components/KpiCard";
import PatientFlowCharts from "../components/PatientFlowCharts";

export default function LivePatientFlow() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [eventType, setEventType] = useState("All");
  const [department, setDepartment] = useState("All");
  const [search, setSearch] = useState("");

    const fetchEvents = useCallback(async (silent = false) => {
    if (silent !== true) {
      setLoading(true);
    }

    setError("");

    try {
      const response = await api.get("/events/live", {
        params: {
          event_type: "All",
          limit: 500,
        },
      });

      setData(response.data);
    } catch {
      setError("Unable to retrieve streaming events.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    let timer;

    async function refreshEvents() {
      await fetchEvents(true);

      if (active) {
        timer = setTimeout(refreshEvents, 10000);
      }
    }

    refreshEvents();

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [fetchEvents]);

  const events = data?.events || [];
  const summary = data?.summary || {};

  const operational = data?.operational || {};

  const emergency = operational.emergency_summary || {};

  const bedSummary = operational.bed_summary || {};

  const latestEventTime = Date.parse(
    operational.latest_event_at || ""
  );

  const exportTime = Date.parse(
    data?.exported_at || ""
  );

  const operationalFresh =
    Number.isFinite(latestEventTime) &&
    Number.isFinite(exportTime) &&
    Date.now() - latestEventTime <= 120000 &&
    Date.now() - exportTime <= 120000;

  const eventLabels = {
    emergency_arrival: "Emergency Arrival",
    admission: "Admission",
    discharge: "Discharge",
    bed_status_change: "Bed Status Change",
  };

  const departments = [
    ...new Set(
      events
        .map((event) => event.department_id)
        .filter(Boolean)
    ),
  ].sort();

  const filteredEvents = events.filter((event) => {
    const matchesType =
      eventType === "All" ||
      event.event_type === eventType;

    const matchesDepartment =
      department === "All" ||
      event.department_id === department;

    const matchesSearch = String(
      event.patient_id || ""
    )
      .toLowerCase()
      .includes(search.trim().toLowerCase());

    return (
      matchesType &&
      matchesDepartment &&
      matchesSearch
    );
  });

  function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? "—"
      : date.toLocaleString("en-IN");
  }

  function eventTone(type) {
    switch (type) {
      case "emergency_arrival":
        return "status-warning";
      case "admission":
        return "status-success";
      case "discharge":
        return "status-neutral";
      default:
        return "status-neutral";
    }
  }

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">
          <h1 className="page-heading">
            Live Patient Flow
          </h1>

          <p className="page-description">
            Patient movement and streaming event intelligence
          </p>
        </div>

        <div className="page-actions">
          <button
            className="btn btn-secondary"
            onClick={fetchEvents}
            disabled={loading}
          >
            <RefreshCw size={16} />
            {loading ? "Refreshing..." : "Refresh events"}
          </button>
        </div>

      </div>

      {loading && !data && (
        <div className="card loading-state">
          <div className="spinner" />
          <h3>Loading patient events</h3>
          <p>Retrieving processed streaming records...</p>
        </div>
      )}

      {error && (
        <div className="card error-state">
          <AlertCircle size={32} color="#DC2626" />
          <h3>Event retrieval failed</h3>
          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchEvents}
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
              padding: "20px",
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
                  padding: "12px",
                  borderRadius: "10px",
                  background: "#F0FDFA",
                  color: "#0F766E",
                  display: "flex",
                }}
              >
                <Radio size={25} />
              </div>

              <div>
                <h3>Streaming Event Pipeline</h3>
                <p className="card-subtitle">
                  Kafka → PySpark → FastAPI → React
                </p>
              </div>
            </div>

            <span
  className={`status-badge ${
    data.live_stream_connected && !error
      ? "status-success"
      : "status-warning"
  }`}
>
  {data.live_stream_connected && !error
    ? "Live updates active"
    : "Streaming data unavailable or stale"}
</span>

          </section>

          <div className="kpi-grid">

            <KpiCard
              title="Emergency Arrivals"
              value={summary.emergency_arrivals}
              description="Processed emergency events"
              icon={Ambulance}
              tone="amber"
            />

            <KpiCard
              title="Admissions"
              value={summary.admissions}
              description="Processed admission events"
              icon={LogIn}
              tone="teal"
            />

            <KpiCard
              title="Discharges"
              value={summary.discharges}
              description="Processed discharge events"
              icon={LogOut}
              tone="blue"
            />

            <KpiCard
              title="Bed Status Changes"
              value={summary.bed_status_changes}
              description="Processed bed movement events"
              icon={BedDouble}
              tone="teal"
            />

          </div>
	
      {operational.status === "success" && (

        <section className="page-container">

          <div className="chart-card-header">

            <div>

              <h2 className="card-title">
                Live Operational Status
              </h2>

              <p style={{
                color: "var(--text-secondary)",
                fontSize: "13px",
                marginTop: "5px"
              }}>
                Emergency queue and current hospital capacity
              </p>

            </div>

            <span style={{
              color: operationalFresh
                ? "#16A34A"
                : "#D97706",
              fontSize: "12px",
              fontWeight: 600
            }}>
              {operationalFresh
                ? "Live updates active"
                : "Last known streaming snapshot"}
            </span>

          </div>

          <div className="kpi-grid">

            <KpiCard
              title="Waiting Patients"
              value={emergency.waiting_patients ?? "-"}
              description="Current simulated admission queue"
              icon={OperationalQueue}
              tone="amber"
            />

            <KpiCard
              title="Overdue Patients"
              value={emergency.overdue_patients ?? "-"}
              description="Waiting longer than 30 minutes"
              icon={OperationalWarning}
              tone="amber"
            />

            <KpiCard
              title="Average Waiting"
              value={
                emergency.average_waiting_minutes != null
                  ? `${emergency.average_waiting_minutes} min`
                  : "-"
              }
              description="Current emergency queue"
              icon={OperationalClock}
              tone="blue"
            />

            <KpiCard
              title="Live Bed Occupancy"
              value={
                bedSummary.occupancy_rate != null
                  ? `${bedSummary.occupancy_rate}%`
                  : "-"
              }
              description="Occupied proportion of hospital beds"
              icon={BedDouble}
              tone="teal"
            />

          </div>

        </section>

      )}

      <PatientFlowCharts summary={summary} />


          <section className="card">

            <div className="chart-card-header">
              <div>
                <h2 className="card-title">
                  Patient Event Monitor
                </h2>

                <p className="card-subtitle">
                  Search and filter processed patient events
                </p>
              </div>

              <span className="status-badge status-neutral">
                {filteredEvents.length} records displayed
              </span>
            </div>

            <div
              className="filter-toolbar"
              style={{ marginBottom: "20px" }}
            >

              <div className="filter-group">
                <label htmlFor="event-type">
                  Event Type
                </label>

                <select
                  id="event-type"
                  className="form-control"
                  value={eventType}
                  onChange={(e) =>
                    setEventType(e.target.value)
                  }
                >
                  <option value="All">
                    All event types
                  </option>

                  {Object.entries(eventLabels).map(
                    ([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    )
                  )}
                </select>
              </div>

              <div className="filter-group">
                <label htmlFor="event-department">
                  Department
                </label>

                <select
                  id="event-department"
                  className="form-control"
                  value={department}
                  onChange={(e) =>
                    setDepartment(e.target.value)
                  }
                >
                  <option value="All">
                    All departments
                  </option>

                  {departments.map((id) => (
                    <option key={id} value={id}>
                      {id}
                    </option>
                  ))}
                </select>
              </div>

              <div className="filter-group">
                <label htmlFor="patient-search">
                  Patient ID
                </label>

                <input
                  id="patient-search"
                  className="form-control"
                  placeholder="Search patient ID"
                  value={search}
                  onChange={(e) =>
                    setSearch(e.target.value)
                  }
                />
              </div>

              <button
                className="btn btn-secondary"
                onClick={() => {
                  setEventType("All");
                  setDepartment("All");
                  setSearch("");
                }}
              >
                Reset filters
              </button>

            </div>

            {filteredEvents.length === 0 ? (
              <div className="empty-state">
                <Search size={30} />
                <h3>No matching events</h3>
                <p>Try changing the selected filters.</p>
              </div>
            ) : (
              <div
                className="table-container"
                style={{
                  maxHeight: "520px",
                  overflow: "auto",
                }}
              >

                <table className="data-table">

                  <thead>
                    <tr>
                      <th>Event Time</th>
                      <th>Event Type</th>
                      <th>Patient ID</th>
                      <th>Department</th>
                      <th>Visit ID</th>
                      <th>Bed ID</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filteredEvents.map((event, index) => (
                      <tr key={event.event_id || index}>

                        <td>
                          {formatDate(event.event_timestamp)}
                        </td>

                        <td>
                          <span
                            className={`status-badge ${eventTone(
                              event.event_type
                            )}`}
                          >
                            {eventLabels[event.event_type] ||
                              event.event_type}
                          </span>
                        </td>

                        <td>{event.patient_id || "—"}</td>
                        <td>{event.department_id || "—"}</td>
                        <td>{event.visit_id || "—"}</td>
                        <td>{event.bed_id || "—"}</td>
                        <td>{event.status || "—"}</td>

                      </tr>
                    ))}
                  </tbody>

                </table>

              </div>
            )}

          </section>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "10px",
              color: "#64748B",
              fontSize: "11px",
            }}
          >
            <span>
              Total processed events:{" "}
              {summary.total_events ?? "—"}
            </span>

            <span>
              Last stream update:{" "}
              {formatDate(data.exported_at)}
            </span>

            <span>
              Retrieved:{" "}
              {formatDate(data.retrieved_at)}
            </span>
          </div>

        </>
      )}

    </div>
  );
}