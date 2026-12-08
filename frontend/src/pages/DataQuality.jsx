import {
  useState,
  useEffect,
  useCallback,
} from "react";

import {
  ShieldCheck,
  Files,
  FileCheck,
  FileWarning,
  Database,
  Layers,
  Radio,
  ChartColumn,
  RefreshCw,
  AlertCircle,
  Search,
  BookOpen,
  Info,
  CheckCircle2,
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
import "./DataQuality.css";

const REPORTS = [
  {
    filename: "data_validation_report.csv",
    title: "Raw Data Validation",
    layer: "Bronze",
  },
  {
    filename: "cleaning_report.csv",
    title: "Data Cleaning Summary",
    layer: "Silver",
  },
  {
    filename: "business_validation_report.csv",
    title: "Business Validation",
    layer: "Silver",
  },
  {
    filename: "data_correction_report.csv",
    title: "Data Correction Report",
    layer: "Silver",
  },
  {
    filename: "final_consistency_report.csv",
    title: "Final Data Consistency",
    layer: "Silver",
  },
  {
    filename: "bigquery_upload_report.csv",
    title: "BigQuery Upload Validation",
    layer: "Warehouse",
  },
  {
    filename: "streaming_validation_report.json",
    title: "Streaming Validation",
    layer: "Streaming",
  },
  {
    filename: "alert_lifecycle_report.json",
    title: "Alert Lifecycle Validation",
    layer: "Automation",
  },
  {
    filename: "data_dictionary.csv",
    title: "Data Dictionary",
    layer: "Governance",
  },
];

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString("en-IN");
}

function formatLabel(value) {
  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}

function formatValue(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  if (typeof value === "number") {
    return value.toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    });
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
}

function getReport(reports, filename) {
  const list = Array.isArray(reports)
    ? reports
    : Object.values(reports || {});

  return (
    reports?.[filename] ||
    list.find(
      (report) =>
        report?.filename === filename
    ) ||
    null
  );
}

function getRows(report) {
  const content = report?.data;

  if (Array.isArray(content)) {
    return content;
  }

  if (!content || typeof content !== "object") {
    return [];
  }

  // Handle streaming validation checks stored as an object.
  if (
    content.checks &&
    typeof content.checks === "object" &&
    !Array.isArray(content.checks)
  ) {
    return Object.entries(content.checks).map(
      ([check, result]) => ({
        check,
        status:
          result === true
            ? "PASS"
            : result === false
              ? "FAIL"
              : "UNKNOWN",
      })
    );
  }

  // Handle validation reports stored as arrays.
  const possibleRows = [
    content.checks,
    content.results,
    content.validation_checks,
    content.test_results,
    content.tests,
    content.details,
  ];

  const rows = possibleRows.find(
    (value) => Array.isArray(value)
  );

  if (rows) {
    return rows;
  }

  // Handle other JSON report structures.
  return Object.entries(content).map(
    ([key, value]) => ({
      metric: formatLabel(key),
      value,
    })
  );
}
function getCheckCounts(report) {
  if (!report?.available) return null;

  const rows = getRows(report);

  let passed = 0;
  let failed = 0;

  rows.forEach((row) => {
    if (!row || typeof row !== "object") {
      return;
    }

    const statusEntry = Object.entries(row)
      .find(([key]) =>
        [
          "status",
          "result",
          "check_status",
          "validation_status",
          "test_status",
          "passed",
        ].includes(key.toLowerCase())
      );

    const value = statusEntry?.[1];

    const normalized = String(value)
      .trim()
      .toLowerCase();

    if (
      value === true ||
      [
        "pass",
        "passed",
        "success",
        "successful",
        "valid",
        "ok",
      ].includes(normalized)
    ) {
      passed += 1;
    } else if (
      value === false ||
      [
        "fail",
        "failed",
        "failure",
        "invalid",
        "error",
      ].includes(normalized)
    ) {
      failed += 1;
    }
  });

  if (passed + failed > 0) {
    return {
      passed,
      failed,
      total: passed + failed,
    };
  }

  const content = report.data;

  if (
    content &&
    !Array.isArray(content) &&
    typeof content === "object"
  ) {
    const summary =
      content.summary || content;

    const passedCount =
      summary.passed_checks ??
      summary.checks_passed ??
      summary.passed_tests ??
      summary.tests_passed ??
      summary.passed;

    const failedCount =
      summary.failed_checks ??
      summary.checks_failed ??
      summary.failed_tests ??
      summary.tests_failed ??
      summary.failed;

    if (
      typeof passedCount === "number" &&
      typeof failedCount === "number"
    ) {
      return {
        passed: passedCount,
        failed: failedCount,
        total: passedCount + failedCount,
      };
    }
  }

  return null;
}

function ValueCell({ value }) {
  const normalized = String(value)
    .trim()
    .toLowerCase();

  const successValues = [
    "pass",
    "passed",
    "success",
    "successful",
    "valid",
  ];

  const failureValues = [
    "fail",
    "failed",
    "failure",
    "invalid",
    "error",
  ];

  if (successValues.includes(normalized)) {
    return (
      <span className="status-badge status-success">
        {formatValue(value)}
      </span>
    );
  }

  if (failureValues.includes(normalized)) {
    return (
      <span className="status-badge status-critical">
        {formatValue(value)}
      </span>
    );
  }

  return <>{formatValue(value)}</>;
}

function ReportTable({ rows }) {
  if (!rows.length) {
    return (
      <div className="empty-state">
        No records available.
      </div>
    );
  }

  const normalizedRows = rows.map((row) =>
    row &&
    typeof row === "object" &&
    !Array.isArray(row)
      ? row
      : { value: row }
  );

  const columns = [
    ...new Set(
      normalizedRows.flatMap(
        (row) => Object.keys(row)
      )
    ),
  ];

  return (
    <div className="table-container dq-table">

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
          {normalizedRows.map((row, index) => (
            <tr key={index}>
              {columns.map((column) => (
                <td key={column}>
                  <ValueCell value={row[column]} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>

      </table>

    </div>
  );
}

export default function DataQuality() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedReport, setSelectedReport] =
    useState("business_validation_report.csv");

  const [reportSearch, setReportSearch] =
    useState("");

  const [dictionarySearch, setDictionarySearch] =
    useState("");

  const [selectedTable, setSelectedTable] =
    useState("All");

  const fetchReports = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get(
        "/data-quality"
      );

      setData(response.data);
    } catch {
      setError(
        "Unable to retrieve data quality reports. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchReports();
  }, [fetchReports]);

  const summary = data?.summary || {};
  const reports = data?.reports || {};

  const total = Number(
    summary.total_reports ?? 0
  );

  const available = Number(
    summary.available_reports ?? 0
  );

  const missing = Number(
    summary.missing_reports ?? 0
  );

  const availability = Number(
    summary.report_availability_percentage ?? 0
  );

  const availabilityChart = [
    {
      name: "Available",
      value: available,
      color: "#0D9488",
    },
    {
      name: "Missing",
      value: missing,
      color: "#DC2626",
    },
  ];

  const validationGroups = [
    {
      title: "Business Validation",
      filename:
        "business_validation_report.csv",
    },
    {
      title: "Data Consistency",
      filename:
        "final_consistency_report.csv",
    },
    {
      title: "Streaming Validation",
      filename:
        "streaming_validation_report.json",
    },
    {
      title: "Alert Lifecycle",
      filename:
        "alert_lifecycle_report.json",
    },
  ].map((group) => ({
    ...group,
    counts: getCheckCounts(
      getReport(reports, group.filename)
    ),
  }));

  const activeReport = getReport(
    reports,
    selectedReport
  );

  const activeReportInfo = REPORTS.find(
    (report) =>
      report.filename === selectedReport
  );

  const activeCounts =
    getCheckCounts(activeReport);

  const reportRows = getRows(activeReport);

  const filteredReportRows = reportRows.filter(
    (row) =>
      JSON.stringify(row)
        .toLowerCase()
        .includes(
          reportSearch.trim().toLowerCase()
        )
  );

  const dictionary = getRows(
    getReport(
      reports,
      "data_dictionary.csv"
    )
  );

  function getTableName(row) {
    const entry = Object.entries(row || {})
      .find(([key]) =>
        [
          "table",
          "table_name",
          "tablename",
          "dataset_table",
        ].includes(
          key.toLowerCase()
        )
      );

    return entry?.[1]
      ? String(entry[1])
      : "";
  }

  const dictionaryTables = [
    ...new Set(
      dictionary
        .map(getTableName)
        .filter(Boolean)
    ),
  ].sort();

  const filteredDictionary = dictionary.filter(
    (row) => {
      const matchesTable =
        selectedTable === "All" ||
        getTableName(row) === selectedTable;

      const matchesSearch =
        JSON.stringify(row)
          .toLowerCase()
          .includes(
            dictionarySearch
              .trim()
              .toLowerCase()
          );

      return matchesTable && matchesSearch;
    }
  );

  const pipelineLayers = [
    {
      title: "Bronze Layer",
      description: "Raw source data validation",
      icon: Database,
      files: [
        "data_validation_report.csv",
      ],
    },
    {
      title: "Silver Layer",
      description:
        "Cleaning, standardization and business rules",
      icon: Layers,
      files: [
        "cleaning_report.csv",
        "business_validation_report.csv",
        "data_correction_report.csv",
        "final_consistency_report.csv",
      ],
    },
    {
      title: "Warehouse Layer",
      description:
        "BigQuery upload verification",
      icon: ChartColumn,
      files: [
        "bigquery_upload_report.csv",
      ],
    },
    {
      title: "Streaming Layer",
      description:
        "Event validation and duplicate monitoring",
      icon: Radio,
      files: [
        "streaming_validation_report.json",
      ],
    },
  ];

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Data Quality
          </h1>

          <p className="page-description">
            Data reliability, validation
            and governance
          </p>

        </div>

        <button
          className="btn btn-secondary"
          onClick={fetchReports}
          disabled={loading}
        >
          <RefreshCw size={16} />

          {loading
            ? "Refreshing..."
            : "Refresh reports"}
        </button>

      </div>

      {loading && !data && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>
            Loading data quality reports
          </h3>

          <p>
            Retrieving saved validation results...
          </p>

        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle
            size={32}
            color="#DC2626"
          />

          <h3>Reports unavailable</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchReports}
            disabled={loading}
          >
            Try again
          </button>

        </div>
      )}

      {data && (
        <>

          <section className="card dq-banner">

            <div className="dq-banner-icon">
              <ShieldCheck size={28} />
            </div>

            <div className="dq-banner-content">

              <h2>
                Data Quality & Governance Engine
              </h2>

              <p>
                Source validation, warehouse
                reliability and streaming integrity
              </p>

            </div>

            <span className="status-badge status-neutral">
              Saved validation reports
            </span>

          </section>

          <div className="kpi-grid">

            <KpiCard
              title="Total Reports"
              value={total}
              description="Expected validation reports"
              icon={Files}
              tone="blue"
            />

            <KpiCard
              title="Available Reports"
              value={available}
              description="Reports successfully retrieved"
              icon={FileCheck}
              tone="teal"
            />

            <KpiCard
              title="Missing Reports"
              value={missing}
              description="Unavailable validation reports"
              icon={FileWarning}
              tone={missing > 0 ? "amber" : "teal"}
            />

            <KpiCard
              title="Report Availability"
              value={availability.toFixed(0)}
              unit="%"
              description="Available reports as a percentage"
              icon={ShieldCheck}
              tone="teal"
            />

          </div>

          <div className="dq-information">

            <Info size={19} />

            <div>

              <strong>
                Understanding data quality
              </strong>

              <p>
                Report availability measures whether
                expected reports are accessible.
                It does not represent an overall
                data quality score. Refresh retrieves
                existing reports without rerunning
                validation tests.
              </p>

            </div>

          </div>

          <div className="dq-chart-grid">

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Validation Performance
                  </h2>

                  <p className="card-subtitle">
                    Recorded pass and fail results
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <ShieldCheck size={22} />
                </div>

              </div>

              <div className="dq-validation-list">

                {validationGroups.map((group) => {

                  const counts = group.counts;

                  const percentage =
                    counts?.total > 0
                      ? (
                          counts.passed /
                          counts.total
                        ) * 100
                      : 0;

                  return (
                    <div
                      className="dq-validation-item"
                      key={group.filename}
                    >

                      <div className="dq-validation-label">

                        <strong>
                          {group.title}
                        </strong>

                        <span>
                          {counts
                            ? `${counts.passed}/${counts.total} passed`
                            : "See report details"}
                        </span>

                      </div>

                      {counts && (
                        <>

                          <div className="dq-progress-track">

                            <div
                              className="dq-progress-pass"
                              style={{
                                width: `${percentage}%`,
                              }}
                            />

                            <div
                              className="dq-progress-fail"
                              style={{
                                width: `${
                                  counts.total
                                    ? (
                                        counts.failed /
                                        counts.total
                                      ) * 100
                                    : 0
                                }%`,
                              }}
                            />

                          </div>

                          <div className="dq-validation-caption">

                            <span>
                              {counts.passed} passed
                            </span>

                            <span>
                              {counts.failed} failed
                            </span>

                          </div>

                        </>
                      )}

                      {!counts && (
                        <p className="card-subtitle">
                          No standardized check
                          counts detected.
                        </p>
                      )}

                    </div>
                  );
                })}

              </div>

            </section>

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Report Availability
                  </h2>

                  <p className="card-subtitle">
                    Accessibility of validation reports
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <FileCheck size={22} />
                </div>

              </div>

              {total > 0 ? (
                <div className="dq-donut">

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <PieChart>

                      <Pie
                        data={availabilityChart}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius="60%"
                        outerRadius="83%"
                        stroke="#FFFFFF"
                        strokeWidth={2}
                      >

                        {availabilityChart.map(
                          (row) => (
                            <Cell
                              key={row.name}
                              fill={row.color}
                            />
                          )
                        )}

                      </Pie>

                      <Tooltip />

                    </PieChart>

                  </ResponsiveContainer>

                  <div className="dq-donut-center">

                    <strong>
                      {availability.toFixed(0)}%
                    </strong>

                    <span>
                      Reports available
                    </span>

                  </div>

                </div>
              ) : (
                <div className="empty-state">
                  No report summary available.
                </div>
              )}

              <div className="dq-chart-legend">

                {availabilityChart.map((row) => (
                  <div key={row.name}>

                    <span
                      className="dq-color-dot"
                      style={{
                        background: row.color,
                      }}
                    />

                    <span>{row.name}</span>

                    <strong>{row.value}</strong>

                  </div>
                ))}

              </div>

            </section>

          </div>

          <section className="card dq-section">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Data Pipeline Quality
                </h2>

                <p className="card-subtitle">
                  Validation report coverage
                  across processing layers
                </p>

              </div>

              <div className="executive-chart-icon">
                <Layers size={22} />
              </div>

            </div>

            <div className="dq-pipeline-list">

              {pipelineLayers.map((layer) => {

                const Icon = layer.icon;

                const availableCount =
                  layer.files.filter(
                    (filename) =>
                      getReport(
                        reports,
                        filename
                      )?.available
                  ).length;

                const complete =
                  availableCount ===
                  layer.files.length;

                return (
                  <article
                    className="dq-pipeline-item"
                    key={layer.title}
                  >

                    <div className="dq-pipeline-icon">
                      <Icon size={24} />
                    </div>

                    <div className="dq-pipeline-content">

                      <h3>{layer.title}</h3>

                      <p>{layer.description}</p>

                    </div>

                    <span
                      className={`status-badge ${
                        complete
                          ? "status-success"
                          : "status-warning"
                      }`}
                    >
                      {availableCount}/
                      {layer.files.length}
                      {" reports available"}
                    </span>

                  </article>
                );
              })}

            </div>

          </section>

          <section className="card dq-section">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Validation Report Inventory
                </h2>

                <p className="card-subtitle">
                  Available source reports
                  and processing metadata
                </p>

              </div>

              <span className="status-badge status-neutral">
                {total} expected reports
              </span>

            </div>

            <div className="table-container dq-table">

              <table className="data-table">

                <thead>
                  <tr>
                    <th>Report</th>
                    <th>Layer</th>
                    <th>Availability</th>
                    <th>Last Updated</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>

                  {REPORTS.map((item) => {

                    const report = getReport(
                      reports,
                      item.filename
                    );

                    return (
                      <tr key={item.filename}>

                        <td>
                          <strong>
                            {item.title}
                          </strong>
                        </td>

                        <td>{item.layer}</td>

                        <td>
                          <span
                            className={`status-badge ${
                              report?.available
                                ? "status-success"
                                : "status-warning"
                            }`}
                          >
                            {report?.available
                              ? "Available"
                              : "Missing"}
                          </span>
                        </td>

                        <td>
                          {formatDate(
                            report?.updated_at
                          )}
                        </td>

                        <td>

                          <button
                            className="btn btn-secondary"
                            disabled={!report?.available}
                            onClick={() => {
                              setSelectedReport(
                                item.filename
                              );

                              setReportSearch("");

                              document
                                .getElementById(
                                  "dq-report-explorer"
                                )
                                ?.scrollIntoView({
                                  behavior: "smooth",
                                });
                            }}
                          >
                            View report
                          </button>

                        </td>

                      </tr>
                    );
                  })}

                </tbody>

              </table>

            </div>

          </section>

          <section
            className="card dq-section"
            id="dq-report-explorer"
          >

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Validation Report Explorer
                </h2>

                <p className="card-subtitle">
                  Inspect actual saved
                  validation records
                </p>

              </div>

              <div className="executive-chart-icon">
                <Search size={22} />
              </div>

            </div>

            <div className="filter-toolbar">

              <div className="filter-group">

                <label htmlFor="dq-report-select">
                  Select report
                </label>

                <select
                  id="dq-report-select"
                  className="form-control"
                  value={selectedReport}
                  onChange={(event) => {
                    setSelectedReport(
                      event.target.value
                    );

                    setReportSearch("");
                  }}
                >

                  {REPORTS.map((report) => (
                    <option
                      key={report.filename}
                      value={report.filename}
                    >
                      {report.title}
                    </option>
                  ))}

                </select>

              </div>

              <div className="filter-group">

                <label htmlFor="dq-report-search">
                  Search records
                </label>

                <input
                  id="dq-report-search"
                  className="form-control"
                  placeholder="Search report..."
                  value={reportSearch}
                  onChange={(event) =>
                    setReportSearch(
                      event.target.value
                    )
                  }
                />

              </div>

              <button
                className="btn btn-secondary"
                onClick={() => {
                  setSelectedReport(
                    "business_validation_report.csv"
                  );

                  setReportSearch("");
                }}
              >
                Reset filters
              </button>

            </div>

            <div className="dq-report-heading">

              <div>

                <h3>
                  {activeReportInfo?.title}
                </h3>

                <p>
                  {activeReportInfo?.filename}
                </p>

              </div>

              <span className="status-badge status-neutral">
                {filteredReportRows.length}
                {" records displayed"}
              </span>

            </div>

            {activeCounts && (
              <div className="dq-report-counts">

                <div className="dq-count-success">

                  <span>Passed checks</span>

                  <strong>
                    {activeCounts.passed}
                  </strong>

                </div>

                <div className="dq-count-failed">

                  <span>Failed checks</span>

                  <strong>
                    {activeCounts.failed}
                  </strong>

                </div>

                <div className="dq-count-total">

                  <span>Total checks</span>

                  <strong>
                    {activeCounts.total}
                  </strong>

                </div>

              </div>
            )}

            {activeReport?.available ? (
              <ReportTable
                rows={filteredReportRows}
              />
            ) : (
              <div className="empty-state">

                <FileWarning size={28} />

                <h3>Report unavailable</h3>

                <p>
                  This report could not be retrieved.
                </p>

              </div>
            )}

          </section>

          <section className="card dq-section">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Data Dictionary
                </h2>

                <p className="card-subtitle">
                  Source tables, column definitions
                  and data types
                </p>

              </div>

              <div className="executive-chart-icon">
                <BookOpen size={22} />
              </div>

            </div>

            <div className="dq-dictionary-summary">

              <div>

                <Database size={22} />

                <div>

                  <span>Documented tables</span>

                  <strong>
                    {dictionaryTables.length ||
                      "—"}
                  </strong>

                </div>

              </div>

              <div>

                <BookOpen size={22} />

                <div>

                  <span>Column definitions</span>

                  <strong>
                    {dictionary.length}
                  </strong>

                </div>

              </div>

            </div>

            <div className="filter-toolbar">

              <div className="filter-group">

                <label htmlFor="dq-table-select">
                  Table
                </label>

                <select
                  id="dq-table-select"
                  className="form-control"
                  value={selectedTable}
                  onChange={(event) =>
                    setSelectedTable(
                      event.target.value
                    )
                  }
                >

                  <option value="All">
                    All tables
                  </option>

                  {dictionaryTables.map(
                    (table) => (
                      <option
                        key={table}
                        value={table}
                      >
                        {table}
                      </option>
                    )
                  )}

                </select>

              </div>

              <div className="filter-group">

                <label htmlFor="dq-dictionary-search">
                  Search dictionary
                </label>

                <input
                  id="dq-dictionary-search"
                  className="form-control"
                  placeholder="Table, column or type..."
                  value={dictionarySearch}
                  onChange={(event) =>
                    setDictionarySearch(
                      event.target.value
                    )
                  }
                />

              </div>

              <button
                className="btn btn-secondary"
                onClick={() => {
                  setSelectedTable("All");
                  setDictionarySearch("");
                }}
              >
                Reset filters
              </button>

            </div>

            <div className="dq-record-count">

              <span className="status-badge status-neutral">
                {filteredDictionary.length}
                {" definitions displayed"}
              </span>

            </div>

            <ReportTable
              rows={filteredDictionary}
            />

          </section>

          <div className="dq-information">

            <CheckCircle2 size={19} />

            <div>

              <strong>
                Validation transparency
              </strong>

              <p>
                All displayed results are derived
                from retrieved project reports.
                Missing or unrecognized metrics
                are not replaced with assumed
                passing results.
              </p>

            </div>

          </div>

          <div className="dq-source-footer">

            <span>
              Source: MediPulse 360
              Validation Reports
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