import { useState, useEffect, useCallback } from "react";

import {
  BedDouble,
  UsersRound,
  Bed,
  Wrench,
  RefreshCw,
  AlertCircle,
  Building2,
  Search,
} from "lucide-react";

import api from "../api";
import KpiCard from "../components/KpiCard";
import BedStatusMap from "../components/BedStatusMap";

export default function BedWardMonitor() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [ward, setWard] = useState("All");
  const [status, setStatus] = useState("All");
  const [search, setSearch] = useState("");

  const fetchBeds = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/beds/live");
      setData(response.data);
    } catch {
      setError("Unable to retrieve hospital bed data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {

    let active = true;
    let timer;

    const refresh = async () => {

      await fetchBeds();

      if (active) {
        timer = setTimeout(refresh, 10000);
      }
    };

    refresh();

    return () => {
      active = false;
      clearTimeout(timer);
    };

  }, [fetchBeds]);

  const summary = data?.summary || {};
  const beds = data?.beds || [];

  const wards = [
    ...new Map(
      beds.map((bed) => [
        bed.ward_id,
        {
          id: bed.ward_id,
          name: bed.ward_name || bed.ward_id,
        },
      ])
    ).values(),
  ].sort((a, b) =>
    a.name.localeCompare(b.name)
  );

  const filteredBeds = beds.filter((bed) => {
    const matchesWard =
      ward === "All" ||
      bed.ward_id === ward;

    const matchesStatus =
      status === "All" ||
      String(bed.status).toLowerCase() ===
        status.toLowerCase();

    const matchesSearch = [
      bed.bed_id,
      bed.patient_id,
      bed.visit_id,
    ].some((value) =>
      String(value || "")
        .toLowerCase()
        .includes(search.trim().toLowerCase())
    );

    return (
      matchesWard &&
      matchesStatus &&
      matchesSearch
    );
  });

  function formatNumber(value, decimals = 0) {
    if (value === null || value === undefined) {
      return "—";
    }

    const number = Number(value);

    return Number.isFinite(number)
      ? number.toLocaleString("en-IN", {
          minimumFractionDigits: decimals,
          maximumFractionDigits: decimals,
        })
      : "—";
  }

  function statusTone(value) {
    switch (String(value).toLowerCase()) {
      case "available":
        return "status-success";
      case "occupied":
        return "status-neutral";
      case "maintenance":
        return "status-warning";
      default:
        return "status-neutral";
    }
  }

  const totalBeds = Number(summary.total_beds ?? 0);

  const capacity = [
    {
      label: "Occupied",
      value: Number(summary.occupied_beds ?? 0),
      color: "#0D9488",
    },
    {
      label: "Available",
      value: Number(summary.available_beds ?? 0),
      color: "#CBD5E1",
    },
    {
      label: "Maintenance",
      value: Number(summary.maintenance_beds ?? 0),
      color: "#D97706",
    },
  ];

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Bed & Ward Monitor
          </h1>

          <p className="page-description">
            Hospital capacity and bed availability intelligence
          </p>

        </div>

        <div className="page-actions">

          <button
            className="btn btn-secondary"
            onClick={fetchBeds}
            disabled={loading}
          >
            <RefreshCw size={16} />

            {loading
              ? "Refreshing..."
              : "Refresh beds"}
          </button>

        </div>

      </div>

      {loading && !data && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>Loading bed inventory</h3>

          <p>Retrieving hospital capacity data...</p>

        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle size={32} color="#DC2626" />

          <h3>Bed data unavailable</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchBeds}
            disabled={loading}
          >
            Try again
          </button>

        </div>
      )}

      {data && (
        <>

          <div className="kpi-grid">

            <KpiCard
              title="Total Beds"
              value={formatNumber(summary.total_beds)}
              description="Hospital bed inventory"
              icon={BedDouble}
              tone="blue"
            />

            <KpiCard
              title="Occupied Beds"
              value={formatNumber(summary.occupied_beds)}
              description="Currently assigned hospital beds"
              icon={UsersRound}
              tone="teal"
            />

            <KpiCard
              title="Available Beds"
              value={formatNumber(summary.available_beds)}
              description="Beds available for admission"
              icon={Bed}
              tone="teal"
            />

            <KpiCard
              title="Under Maintenance"
              value={formatNumber(
                summary.maintenance_beds
              )}
              description="Beds unavailable for admission"
              icon={Wrench}
              tone="amber"
            />

          </div>

          <section className="chart-card">

            <div className="chart-card-header">

              <div>
                <h2 className="card-title">
                  Hospital Occupancy
                </h2>

                <p className="card-subtitle">
                  Hospital-wide bed capacity distribution
                </p>
              </div>

              <div className="executive-chart-icon">
                <Building2 size={22} />
              </div>

            </div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: "12px",
                marginBottom: "20px",
              }}
            >

              <strong
                style={{
                  fontSize: "36px",
                  color: "#0F766E",
                }}
              >
                {formatNumber(
                  summary.occupancy_percentage,
                  2
                )}%
              </strong>

              <span className="card-subtitle">

                {formatNumber(summary.occupied_beds)}
                {" of "}
                {formatNumber(summary.total_beds)}
                {" beds occupied"}

              </span>

            </div>

            <div
              style={{
                display: "flex",
                height: "18px",
                borderRadius: "10px",
                overflow: "hidden",
                background: "#E2E8F0",
              }}
            >

              {capacity.map((item) => (
                <div
                  key={item.label}
                  title={`${item.label}: ${item.value}`}
                  style={{
                    width: totalBeds > 0
                      ? `${item.value / totalBeds * 100}%`
                      : "0%",
                    background: item.color,
                  }}
                />
              ))}

            </div>

            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "24px",
                marginTop: "18px",
              }}
            >

              {capacity.map((item) => (
                <div
                  key={item.label}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "8px",
                    fontSize: "12px",
                  }}
                >

                  <span
                    style={{
                      width: "10px",
                      height: "10px",
                      borderRadius: "3px",
                      background: item.color,
                    }}
                  />

                  {item.label}: {item.value}

                </div>
              ))}

            </div>

          </section>

          <div className="filter-toolbar">

            <div className="filter-group">

              <label htmlFor="ward-filter">
                Ward
              </label>

              <select
                id="ward-filter"
                className="form-control"
                value={ward}
                onChange={(e) =>
                  setWard(e.target.value)
                }
              >

                <option value="All">
                  All wards
                </option>

                {wards.map((item) => (
                  <option
                    key={item.id}
                    value={item.id}
                  >
                    {item.name}
                  </option>
                ))}

              </select>

            </div>

            <div className="filter-group">

              <label htmlFor="bed-status-filter">
                Bed Status
              </label>

              <select
                id="bed-status-filter"
                className="form-control"
                value={status}
                onChange={(e) =>
                  setStatus(e.target.value)
                }
              >

                <option value="All">
                  All statuses
                </option>

                <option value="Available">
                  Available
                </option>

                <option value="Occupied">
                  Occupied
                </option>

                <option value="Maintenance">
                  Maintenance
                </option>

              </select>

            </div>

            <div className="filter-group">

              <label htmlFor="bed-search">
                Search
              </label>

              <input
                id="bed-search"
                className="form-control"
                placeholder="Bed or patient ID"
                value={search}
                onChange={(e) =>
                  setSearch(e.target.value)
                }
              />

            </div>

            <button
              className="btn btn-secondary"
              onClick={() => {
                setWard("All");
                setStatus("All");
                setSearch("");
              }}
            >
              Reset filters
            </button>

          </div>
	<BedStatusMap
 	 beds={filteredBeds}
 	 allBeds={beds}
	/>
          <section className="card">


            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Bed Inventory Details
                </h2>

                <p className="card-subtitle">
                  Bed assignments and availability records
                </p>

              </div>

              <span className="status-badge status-neutral">
                {filteredBeds.length} beds
              </span>

            </div>

            {filteredBeds.length === 0 ? (
              <div className="empty-state">

                <Search size={30} />

                <h3>No matching beds</h3>

                <p>Try changing the selected filters.</p>

              </div>
            ) : (
              <div
                className="table-container"
                style={{
                  maxHeight: "480px",
                  overflow: "auto",
                }}
              >

                <table className="data-table">

                  <thead>

                    <tr>
                      <th>Bed ID</th>
                      <th>Ward</th>
                      <th>Department</th>
                      <th>Bed Type</th>
                      <th>Status</th>
                      <th>Patient ID</th>
                      <th>Visit ID</th>
                    </tr>

                  </thead>

                  <tbody>

                    {filteredBeds.map((bed) => (
                      <tr key={bed.bed_id}>

                        <td>
                          <strong>{bed.bed_id}</strong>
                        </td>

                        <td>{bed.ward_name || "—"}</td>

                        <td>
                          {bed.department_name || "—"}
                        </td>

                        <td>{bed.bed_type || "—"}</td>

                        <td>

                          <span
                            className={`status-badge ${statusTone(
                              bed.status
                            )}`}
                          >
                            {bed.status || "—"}
                          </span>

                        </td>

                        <td>{bed.patient_id || "—"}</td>

                        <td>{bed.visit_id || "—"}</td>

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
              Source: {data.source || "BigQuery Bed Inventory"}
              {" | "}
              <strong style={{
                color: data.live_stream_connected
                  ? "#16A34A"
                  : "#D97706"
              }}>
                {data.live_stream_connected
                  ? "Live updates active"
                  : data.data_mode === "streaming_snapshot"
                    ? "Last known streaming snapshot"
                    : "Historical snapshot"}
              </strong>
            </span>

            <span>
              Snapshot updated:{" "}
              {(data.exported_at || data.retrieved_at)
                ? new Date(
                    (data.exported_at || data.retrieved_at)
                  ).toLocaleString("en-IN")
                : "Not available"}
            </span>

          </div>

        </>
      )}

    </div>
  );
}