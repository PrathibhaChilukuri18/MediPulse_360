import { useState, useEffect, useCallback } from "react";

import {
  Building2,
  UsersRound,
  Stethoscope,
  Activity,
  RefreshCw,
  AlertCircle,
  Search,
} from "lucide-react";

import api from "../api";
import KpiCard from "../components/KpiCard";
import DepartmentCharts from "../components/DepartmentCharts";

export default function DepartmentPerformance() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [department, setDepartment] = useState("All");
  const [loadStatus, setLoadStatus] = useState("All");

  const fetchDepartments = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/departments");
      setData(response.data);
    } catch {
      setError(
        "Unable to retrieve department performance data."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDepartments();
  }, [fetchDepartments]);

  const departments = data?.departments || [];
  const summary = data?.summary || {};

  const filteredDepartments = departments.filter(
    (item) => {
      const matchesDepartment =
        department === "All" ||
        item.department_id === department;

      const matchesStatus =
        loadStatus === "All" ||
        item.load_status === loadStatus;

      return matchesDepartment && matchesStatus;
    }
  );

  function formatNumber(value, decimals = 0) {
    if (value === null || value === undefined) {
      return "—";
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {
      return "—";
    }

    return number.toLocaleString("en-IN", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function statusTone(status) {
    switch (status) {
      case "Critical":
        return "status-critical";
      case "High":
        return "status-warning";
      case "Normal":
        return "status-success";
      default:
        return "status-neutral";
    }
  }

  const highLoad =
    Number(summary.high_load_departments ?? 0) +
    Number(summary.critical_load_departments ?? 0);

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Department Performance
          </h1>

          <p className="page-description">
            Department-level operational intelligence
          </p>

        </div>

        <div className="page-actions">

          <button
            className="btn btn-secondary"
            onClick={fetchDepartments}
            disabled={loading}
          >
            <RefreshCw size={16} />

            {loading
              ? "Refreshing..."
              : "Refresh data"}
          </button>

        </div>

      </div>

      {loading && !data && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>Loading department analytics</h3>

          <p>Retrieving data from BigQuery...</p>

        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle size={32} color="#DC2626" />

          <h3>Department data unavailable</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchDepartments}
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
              title="Total Departments"
              value={formatNumber(
                data.total_departments
              )}
              description="Hospital departments monitored"
              icon={Building2}
              tone="teal"
            />

            <KpiCard
              title="Total Patient Visits"
              value={formatNumber(
                summary.total_visits
              )}
              description="Recorded hospital visits"
              icon={UsersRound}
              tone="blue"
            />

            <KpiCard
              title="Total Doctors"
              value={formatNumber(
                summary.total_doctors
              )}
              description="Doctors across departments"
              icon={Stethoscope}
              tone="teal"
            />

            <KpiCard
              title="High Load Departments"
              value={formatNumber(highLoad)}
              description="High or critical load"
              icon={Activity}
              tone={
                highLoad > 0
                  ? "amber"
                  : "teal"
              }
            />

          </div>

          <div className="filter-toolbar">

            <div className="filter-group">

              <label htmlFor="department-filter">
                Department
              </label>

              <select
                id="department-filter"
                className="form-control"
                value={department}
                onChange={(e) =>
                  setDepartment(e.target.value)
                }
              >

                <option value="All">
                  All departments
                </option>

                {departments.map((item) => (
                  <option
                    key={item.department_id}
                    value={item.department_id}
                  >
                    {item.department_name}
                  </option>
                ))}

              </select>

            </div>

            <div className="filter-group">

              <label htmlFor="load-status-filter">
                Load Status
              </label>

              <select
                id="load-status-filter"
                className="form-control"
                value={loadStatus}
                onChange={(e) =>
                  setLoadStatus(e.target.value)
                }
              >

                <option value="All">
                  All load statuses
                </option>

                <option value="Normal">
                  Normal
                </option>

                <option value="High">
                  High
                </option>

                <option value="Critical">
                  Critical
                </option>

              </select>

            </div>

            <button
              className="btn btn-secondary"
              onClick={() => {
                setDepartment("All");
                setLoadStatus("All");
              }}
            >
              Reset filters
            </button>

          </div>
	<DepartmentCharts
  	departments={filteredDepartments}
	/>
          <section className="card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Department Performance Scorecard
                </h2>

                <p className="card-subtitle">
                  Patient activity, capacity and
                  operational performance
                </p>

              </div>

              <span className="status-badge status-neutral">
                {filteredDepartments.length} departments
              </span>

            </div>

            {filteredDepartments.length === 0 ? (
              <div className="empty-state">

                <Search size={30} />

                <h3>No matching departments</h3>

                <p>Try changing the selected filters.</p>

              </div>
            ) : (
              <div className="table-container">

                <table className="data-table">

                  <thead>

                    <tr>
                      <th>Department</th>
                      <th>Total Visits</th>
                      <th>Inpatient</th>
                      <th>Outpatient</th>
                      <th>Active Patients</th>
                      <th>Avg. Wait (min)</th>
                      <th>Total Beds</th>
                      <th>Occupied Beds</th>
                      <th>Available Beds</th>
                      <th>Load (%)</th>
                      <th>Load Status</th>
                    </tr>

                  </thead>

                  <tbody>

                    {filteredDepartments.map(
                      (item) => (
                        <tr key={item.department_id}>

                          <td>
                            <strong>
                              {item.department_name}
                            </strong>
                          </td>

                          <td>
                            {formatNumber(
                              item.total_visits
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.inpatient_visits
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.outpatient_visits
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.active_inpatients
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.avg_waiting_minutes,
                              2
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.total_beds
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.occupied_beds
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.available_beds
                            )}
                          </td>

                          <td>
                            {formatNumber(
                              item.department_load_percentage,
                              2
                            )}
                          </td>

                          <td>
                            <span
                              className={`status-badge ${statusTone(
                                item.load_status
                              )}`}
                            >
                              {item.load_status || "—"}
                            </span>
                          </td>

                        </tr>
                      )
                    )}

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
              Source: BigQuery Gold Department Analytics
            </span>

            <span>
              Retrieved:{" "}
              {data.retrieved_at
                ? new Date(
                    data.retrieved_at
                  ).toLocaleString("en-IN")
                : "Not available"}
            </span>

          </div>

        </>
      )}

    </div>
  );
}