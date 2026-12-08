import { useState } from "react";

import {
  UserRound,
  Search,
  Activity,
  CalendarDays,
  FlaskConical,
  Pill,
  AlertCircle,
  ShieldCheck,
  RefreshCw,
  FileText,
} from "lucide-react";

import api from "../api";
import KpiCard from "../components/KpiCard";

import "./Patient360.css";

const recordTabs = [
  {
    key: "visits",
    label: "Visit History",
    icon: Activity,
  },
  {
    key: "appointments",
    label: "Appointments",
    icon: CalendarDays,
  },
  {
    key: "laboratory_tests",
    label: "Laboratory",
    icon: FlaskConical,
  },
  {
    key: "pharmacy_records",
    label: "Pharmacy",
    icon: Pill,
  },
];

function formatLabel(value) {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    )
    .replace(/\bId\b/g, "ID");
}

function formatValue(value, key = "") {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return "—";
  }

  if (typeof value === "number") {
    return value.toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    });
  }

  if (
    /date|time|_at$/i.test(key) &&
    typeof value === "string" &&
    /^\d{4}-\d{2}-\d{2}/.test(value)
  ) {
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      const [year, month, day] = value.split("-");
      return `${day}/${month}/${year}`;
    }

    const date = new Date(value);

    if (!Number.isNaN(date.getTime())) {
      return date.toLocaleString("en-IN");
    }
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
}

function statusTone(value) {
  const status = String(value).toLowerCase();

  if (
    /critical|breached|cancelled|high risk/.test(
      status
    )
  ) {
    return "status-critical";
  }

  if (
    /pending|waiting|scheduled|moderate/.test(
      status
    )
  ) {
    return "status-warning";
  }

  if (
    /completed|discharged|normal|within sla|low risk/.test(
      status
    )
  ) {
    return "status-success";
  }

  return "status-neutral";
}

export default function Patient360() {
  const [patientId, setPatientId] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] =
    useState("visits");

  async function fetchPatient(id) {
    const normalizedId = id.trim().toUpperCase();

    setError("");
    setData(null);

    if (!/^P[0-9]{5}$/.test(normalizedId)) {
      setError(
        "Enter a valid patient ID, such as P00001."
      );
      return;
    }

    setLoading(true);

    try {
      const response = await api.get(
        `/patient/${encodeURIComponent(normalizedId)}`
      );

      setData(response.data);
      setPatientId(normalizedId);
      setActiveTab("visits");
    } catch (err) {
      if (err.response?.status === 404) {
        setError(
          "Patient not found. Check the patient ID."
        );
      } else if (err.response?.status === 403) {
        setError(
          "You do not have permission to access this patient."
        );
      } else {
        setError(
          "Unable to retrieve patient records. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSearch(event) {
    event.preventDefault();
    fetchPatient(patientId);
  }

  function clearPatient() {
    setPatientId("");
    setData(null);
    setError("");
    setActiveTab("visits");
  }

  const patient = data?.patient || {};
  const summary = data?.summary || {};

  const records = Array.isArray(data?.[activeTab])
    ? data[activeTab]
    : [];

  const excludedColumns = new Set([
    "source_file",
    "processed_at",
    "created_at",
    "updated_at",
  ]);

  const columns = [
    ...new Set(
      records.flatMap((record) =>
        Object.keys(record)
      )
    ),
  ].filter(
    (column) => !excludedColumns.has(column)
  );

  const profileFields = [
    ["Patient ID", patient.patient_id],
    ["Age Group", patient.age_band],
    ["Gender", patient.gender_band],
    ["City", patient.city],
    ["Risk Group", patient.risk_group],
    [
      "Registration Date",
      formatValue(
        patient.registration_date,
        "registration_date"
      ),
    ],
  ];

  const selectedTab = recordTabs.find(
    (tab) => tab.key === activeTab
  );

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Patient 360
          </h1>

          <p className="page-description">
            Unified patient history and healthcare
            intelligence
          </p>

        </div>

        <span className="status-badge status-success">
          <ShieldCheck size={15} />
          Authorized access
        </span>

      </div>

      <section className="card patient-search-card">

        <div className="chart-card-header">

          <div>
            <h2 className="card-title">
              Patient Lookup
            </h2>

            <p className="card-subtitle">
              Retrieve a patient profile using
              the unique patient ID
            </p>
          </div>

          <div className="executive-chart-icon">
            <Search size={22} />
          </div>

        </div>

        <form
          className="patient-search-form"
          onSubmit={handleSearch}
        >

          <div className="patient-search-input">

            <label htmlFor="patient-id">
              Patient ID
            </label>

            <input
              id="patient-id"
              className="form-control"
              placeholder="Enter patient ID, e.g. P00001"
              value={patientId}
              maxLength={6}
              autoComplete="off"
              disabled={loading}
              onChange={(event) =>
                setPatientId(
                  event.target.value.toUpperCase()
                )
              }
            />

          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
          >

            <Search size={17} />

            {loading
              ? "Searching..."
              : "Search patient"}

          </button>

          <button
            type="button"
            className="btn btn-secondary"
            disabled={loading}
            onClick={clearPatient}
          >
            Clear
          </button>

        </form>

        <p className="patient-search-note">
          <ShieldCheck size={14} />
          Synthetic healthcare records.
          Access restricted by user role.
        </p>

      </section>

      {loading && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>Retrieving patient profile</h3>

          <p>
            Loading patient history from BigQuery...
          </p>

        </div>
      )}

      {error && (
        <div
          className="card error-state"
          role="alert"
        >

          <AlertCircle
            size={32}
            color="#DC2626"
          />

          <h3>Patient lookup unsuccessful</h3>

          <p>{error}</p>

        </div>
      )}

      {!data && !loading && !error && (
        <div className="card patient-empty-state">

          <div className="patient-empty-icon">
            <UserRound size={40} />
          </div>

          <h2>Search for a patient</h2>

          <p>
            Enter a patient ID to view demographic
            information, visits, appointments,
            laboratory tests and pharmacy records.
          </p>

          <span className="status-badge status-neutral">
            Patient ID format: P00001
          </span>

        </div>
      )}

      {data && (
        <>

          <section className="card patient-profile-card">

            <div className="patient-profile-header">

              <div className="patient-profile-identity">

                <div className="patient-avatar">
                  <UserRound size={32} />
                </div>

                <div>

                  <h2>
                    Patient {patient.patient_id}
                  </h2>

                  <p>
                    Unified healthcare profile
                  </p>

                </div>

              </div>

              <button
                className="btn btn-secondary"
                disabled={loading}
                onClick={() =>
                  fetchPatient(patient.patient_id)
                }
              >
                <RefreshCw size={15} />
                Refresh profile
              </button>

            </div>

            <div className="patient-profile-grid">

              {profileFields.map(([label, value]) => (
                <div
                  className="patient-profile-field"
                  key={label}
                >

                  <span>{label}</span>

                  {label === "Risk Group" ? (
                    <strong>
                      <span
                        className={`status-badge ${statusTone(value)}`}
                      >
                        {formatValue(value)}
                      </span>
                    </strong>
                  ) : (
                    <strong>
                      {formatValue(value)}
                    </strong>
                  )}

                </div>
              ))}

            </div>

          </section>

          <div className="kpi-grid">

            <KpiCard
              title="Total Visits"
              value={formatValue(
                summary.total_visits
              )}
              description="Recorded hospital visits"
              icon={Activity}
              tone="teal"
            />

            <KpiCard
              title="Appointments"
              value={formatValue(
                summary.total_appointments
              )}
              description="Recorded appointments"
              icon={CalendarDays}
              tone="blue"
            />

            <KpiCard
              title="Laboratory Tests"
              value={formatValue(
                summary.total_lab_tests
              )}
              description="Recorded diagnostic tests"
              icon={FlaskConical}
              tone="teal"
            />

            <KpiCard
              title="Prescriptions"
              value={formatValue(
                summary.total_prescriptions
              )}
              description="Pharmacy records"
              icon={Pill}
              tone="blue"
            />

          </div>

          <section className="card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Patient Visit Summary
                </h2>

                <p className="card-subtitle">
                  Inpatient and outpatient activity
                </p>

              </div>

              <div className="executive-chart-icon">
                <Activity size={22} />
              </div>

            </div>

            <div className="patient-visit-summary">

              <div>

                <span>Inpatient Visits</span>

                <strong>
                  {formatValue(
                    summary.inpatient_visits
                  )}
                </strong>

              </div>

              <div>

                <span>Outpatient Visits</span>

                <strong>
                  {formatValue(
                    summary.outpatient_visits
                  )}
                </strong>

              </div>

            </div>

          </section>

          <section className="card patient-record-card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Patient Healthcare Records
                </h2>

                <p className="card-subtitle">
                  Explore the patient's recorded
                  healthcare activity
                </p>

              </div>

              <div className="executive-chart-icon">
                <FileText size={22} />
              </div>

            </div>

            <div
              className="patient-record-tabs"
              aria-label="Patient record categories"
            >

              {recordTabs.map((tab) => {
                const Icon = tab.icon;

                return (
                  <button
                    type="button"
                    key={tab.key}
                    className={`patient-record-tab ${
                      activeTab === tab.key
                        ? "patient-tab-active"
                        : ""
                    }`}
                    aria-pressed={
                      activeTab === tab.key
                    }
                    onClick={() =>
                      setActiveTab(tab.key)
                    }
                  >

                    <Icon size={17} />

                    {tab.label}

                    <span>
                      {Array.isArray(data[tab.key])
                        ? data[tab.key].length
                        : 0}
                    </span>

                  </button>
                );
              })}

            </div>

            <div className="patient-record-heading">

              <h3>{selectedTab?.label}</h3>

              <span className="status-badge status-neutral">
                {records.length} records
              </span>

            </div>

            {records.length === 0 ? (
              <div className="empty-state">

                <FileText size={30} />

                <h3>No records available</h3>

                <p>
                  No records were returned for
                  this category.
                </p>

              </div>
            ) : (
              <div
                className="table-container"
                style={{
                  maxHeight: "450px",
                  overflow: "auto",
                }}
              >

                <table className="data-table">

                  <thead>

                    <tr>

                      {columns.map((column) => (
                        <th key={column}>
                          {formatLabel(column)}
                        </th>
                      ))}

                    </tr>

                  </thead>

                  <tbody>

                    {records.map((record, index) => (
                      <tr key={index}>

                        {columns.map((column) => (
                          <td key={column}>

                            {column.includes("status") &&
                            record[column] ? (
                              <span
                                className={`status-badge ${statusTone(
                                  record[column]
                                )}`}
                              >
                                {formatValue(
                                  record[column],
                                  column
                                )}
                              </span>
                            ) : (
                              formatValue(
                                record[column],
                                column
                              )
                            )}

                          </td>
                        ))}

                      </tr>
                    ))}

                  </tbody>

                </table>

              </div>
            )}

          </section>

          <div className="patient-source-footer">

            <span>
              Source: BigQuery Patient Analytics
            </span>

            <span>
              Retrieved:{" "}
              {data.retrieved_at
                ? formatValue(
                    data.retrieved_at,
                    "retrieved_at"
                  )
                : "Not available"}
            </span>

          </div>

        </>
      )}

    </div>
  );
}