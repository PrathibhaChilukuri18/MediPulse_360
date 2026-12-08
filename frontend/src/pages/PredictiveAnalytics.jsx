import {
  useState,
  useEffect,
  useCallback,
} from "react";

import {
  BrainCircuit,
  CalendarDays,
  Building2,
  Activity,
  Pill,
  RefreshCw,
  AlertCircle,
  BedDouble,
  Clock,
  Info,
} from "lucide-react";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  Cell,
} from "recharts";

import api from "../api";
import KpiCard from "../components/KpiCard";

import "../components/ExecutiveCharts.css";
import "./PredictiveAnalytics.css";

function number(value, decimals = 0) {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return "—";
  }

  const result = Number(value);

  return Number.isFinite(result)
    ? result.toLocaleString("en-IN", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })
    : "—";
}

function dateLabel(value) {
  if (!value) return "—";

  const date = new Date(
    `${String(value).slice(0, 10)}T00:00:00`
  );

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
      });
}

function riskTone(value) {
  const risk = String(value).toLowerCase();

  if (
    ["critical", "overloaded"].includes(risk)
  ) {
    return "status-critical";
  }

  if (
    ["high", "moderate", "medium"].includes(risk)
  ) {
    return "status-warning";
  }

  if (["normal", "low"].includes(risk)) {
    return "status-success";
  }

  return "status-neutral";
}

function riskColor(value) {
  const risk = String(value).toLowerCase();

  if (
    ["critical", "overloaded"].includes(risk)
  ) {
    return "#DC2626";
  }

  if (
    ["high", "moderate", "medium"].includes(risk)
  ) {
    return "#D97706";
  }

  return "#0D9488";
}

function RiskBadge({ value }) {
  return (
    <span
      className={`status-badge ${riskTone(value)}`}
    >
      {value || "Unknown"}
    </span>
  );
}

export default function PredictiveAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [department, setDepartment] =
    useState("All");

  const [riskFilter, setRiskFilter] =
    useState("All");

  const fetchForecasts = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get(
        "/forecasts"
      );

      setData(response.data);
    } catch {
      setError(
        "Unable to retrieve predictive analytics."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchForecasts();
  }, [fetchForecasts]);

  const summary = data?.summary || {};

  const bedForecasts =
    data?.bed_demand_forecast || [];

  const emergencyForecasts =
    data?.emergency_waiting_forecast || [];

  const departmentRisks =
    data?.department_risk_summary || [];

  const pharmacyAnomalies =
    data?.pharmacy_anomalies || [];

  const departments = [
    ...new Map(
      bedForecasts.map((row) => [
        row.department_id,
        row.department_name,
      ])
    ).entries(),
  ].sort((a, b) =>
    String(a[1]).localeCompare(String(b[1]))
  );

  const filteredForecasts =
    bedForecasts.filter(
      (row) =>
        department === "All" ||
        row.department_id === department
    );

  const dailyGroups = {};

  filteredForecasts.forEach((row) => {
    const date = row.forecast_date;

    if (!dailyGroups[date]) {
      dailyGroups[date] = {
        date,
        demand: 0,
        capacity: 0,
      };
    }

    dailyGroups[date].demand +=
      Number(row.predicted_bed_demand || 0);

    dailyGroups[date].capacity +=
      Number(row.total_beds || 0);
  });

  const dailyForecast = Object.values(
    dailyGroups
  ).sort((a, b) =>
    String(a.date).localeCompare(String(b.date))
  );

  const emergency = [
    ...emergencyForecasts,
  ].sort((a, b) =>
    String(b.forecast_date).localeCompare(
      String(a.forecast_date)
    )
  )[0];

  const emergencyProbability = Math.min(
    100,
    Math.max(
      0,
      Number(
        emergency?.spike_probability_percentage || 0
      )
    )
  );

  const filteredDepartmentRisks =
    departmentRisks.filter(
      (row) =>
        department === "All" ||
        row.department_id === department
    );

  const overloadChart = [
    ...filteredDepartmentRisks,
  ].sort(
    (a, b) =>
      Number(b.peak_occupancy_percentage || 0) -
      Number(a.peak_occupancy_percentage || 0)
  );

  const filteredPharmacy =
    pharmacyAnomalies.filter(
      (row) =>
        riskFilter === "All" ||
        String(row.risk_level).toLowerCase() ===
          riskFilter.toLowerCase()
    );

  const pharmacyColumns = [
    ...new Set(
      pharmacyAnomalies.flatMap((row) =>
        Object.keys(row)
      )
    ),
  ].filter(
    (column) =>
      ![
        "source_file",
        "processed_at",
        "generated_at",
        "created_at",
      ].includes(column)
  );

  function formatCell(value, key) {
    if (value === null || value === undefined) {
      return "—";
    }

    if (typeof value === "number") {
      return number(
        value,
        Number.isInteger(value) ? 0 : 2
      );
    }

    if (
      key.includes("date") &&
      /^\d{4}-\d{2}-\d{2}$/.test(String(value))
    ) {
      return dateLabel(value);
    }

    return String(value);
  }

  return (
    <div className="page-container">

      <div className="page-header">

        <div className="page-header-content">

          <h1 className="page-heading">
            Predictive Analytics
          </h1>

          <p className="page-description">
            Machine learning and proactive
            hospital planning
          </p>

        </div>

        <button
          className="btn btn-secondary"
          onClick={fetchForecasts}
          disabled={loading}
        >
          <RefreshCw size={16} />

          {loading
            ? "Refreshing..."
            : "Refresh forecasts"}
        </button>

      </div>

      {loading && !data && (
        <div className="card loading-state">

          <div className="spinner" />

          <h3>Loading predictive analytics</h3>

          <p>
            Retrieving saved machine learning
            outputs...
          </p>

        </div>
      )}

      {error && (
        <div className="card error-state">

          <AlertCircle
            size={32}
            color="#DC2626"
          />

          <h3>Forecasts unavailable</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={fetchForecasts}
            disabled={loading}
          >
            Try again
          </button>

        </div>
      )}

      {data && (
        <>

          <section className="card prediction-banner">

            <div className="prediction-banner-icon">
              <BrainCircuit size={30} />
            </div>

            <div className="prediction-banner-content">

              <h2>
                Predictive Intelligence Engine
              </h2>

              <p>
                Machine learning forecasts and
                operational risk detection
              </p>

            </div>

            <span className="status-badge status-warning">
              {data.model_status || "Experimental"}
            </span>

          </section>

          <div className="kpi-grid">

            <KpiCard
              title="Forecast Horizon"
              value={number(summary.forecast_days)}
              unit="days"
              description="Bed demand forecast horizon"
              icon={CalendarDays}
              tone="teal"
            />

            <KpiCard
              title="Departments Monitored"
              value={number(
                summary.departments_monitored
              )}
              description="Department risk predictions"
              icon={Building2}
              tone="blue"
            />

            <KpiCard
              title="High Risk Departments"
              value={number(
                summary.high_risk_departments
              )}
              description="Predicted overload risk"
              icon={Activity}
              tone={
                Number(summary.high_risk_departments) > 0
                  ? "amber"
                  : "teal"
              }
            />

            <KpiCard
              title="Medicines Monitored"
              value={number(
                summary.medicines_monitored
              )}
              description="Pharmacy anomaly monitoring"
              icon={Pill}
              tone="blue"
            />

          </div>

          <div className="prediction-disclaimer">

            <Info size={19} />

            <div>

              <strong>
                Experimental forecasting models
              </strong>

              <p>
                These predictions use synthetic
                healthcare data and saved model
                outputs. They are intended for
                analytics demonstration, not
                clinical decision-making.
                Refresh retrieves existing forecasts
                and does not retrain the models.
              </p>

            </div>

          </div>

          <div className="filter-toolbar">

            <div className="filter-group">

              <label htmlFor="forecast-department">
                Forecast Department
              </label>

              <select
                id="forecast-department"
                className="form-control"
                value={department}
                onChange={(event) =>
                  setDepartment(event.target.value)
                }
              >

                <option value="All">
                  All departments
                </option>

                {departments.map(([id, name]) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}

              </select>

            </div>

            <button
              className="btn btn-secondary"
              onClick={() => setDepartment("All")}
            >
              Reset filter
            </button>

          </div>

          <section className="chart-card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Seven-Day Bed Demand Forecast
                </h2>

                <p className="card-subtitle">
                  Predicted daily bed requirements
                </p>

              </div>

              <div className="executive-chart-icon">
                <BedDouble size={22} />
              </div>

            </div>

            {dailyForecast.length === 0 ? (
              <div className="empty-state">
                No forecast records available.
              </div>
            ) : (
              <div className="prediction-chart">

                <ResponsiveContainer
                  width="100%"
                  height="100%"
                >

                  <AreaChart
                    data={dailyForecast}
                    margin={{
                      top: 15,
                      right: 25,
                      left: 0,
                      bottom: 10,
                    }}
                  >

                    <defs>

                      <linearGradient
                        id="bedForecastGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >

                        <stop
                          offset="0%"
                          stopColor="#0D9488"
                          stopOpacity={0.25}
                        />

                        <stop
                          offset="100%"
                          stopColor="#0D9488"
                          stopOpacity={0.02}
                        />

                      </linearGradient>

                    </defs>

                    <CartesianGrid
                      stroke="#E2E8F0"
                      strokeDasharray="4 4"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="date"
                      tickFormatter={dateLabel}
                      axisLine={false}
                      tickLine={false}
                      tick={{
                        fontSize: 12,
                        fill: "#64748B",
                      }}
                    />

                    <YAxis
                      allowDecimals={false}
                      axisLine={false}
                      tickLine={false}
                      tick={{
                        fontSize: 12,
                        fill: "#64748B",
                      }}
                    />

                    <Tooltip
                      labelFormatter={dateLabel}
                      formatter={(value) => [
                        `${number(value)} beds`,
                        "Predicted demand",
                      ]}
                    />

                    <Area
                      type="monotone"
                      dataKey="demand"
                      stroke="#0D9488"
                      strokeWidth={3}
                      fill="url(#bedForecastGradient)"
                      dot={{
                        r: 4,
                        fill: "#0D9488",
                        stroke: "#FFFFFF",
                        strokeWidth: 2,
                      }}
                    />

                  </AreaChart>

                </ResponsiveContainer>

              </div>
            )}

            <div className="executive-chart-note">
              <Info size={15} />
              Saved seven-day bed demand predictions
            </div>

          </section>

          <div className="prediction-two-column">

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Emergency Waiting Risk
                  </h2>

                  <p className="card-subtitle">
                    Predicted waiting-time spike
                    probability
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <Clock size={22} />
                </div>

              </div>

              {emergency ? (
                <>

                  <div className="prediction-gauge">

                    <svg
                      viewBox="0 0 240 150"
                      role="img"
                      aria-label={
                        `Spike probability ${number(
                          emergencyProbability,
                          2
                        )} percent`
                      }
                    >

                      <path
                        d="M 25 120 A 95 95 0 0 1 215 120"
                        fill="none"
                        stroke="#E2E8F0"
                        strokeWidth="18"
                        strokeLinecap="round"
                      />

                      <path
                        d="M 25 120 A 95 95 0 0 1 215 120"
                        fill="none"
                        stroke={riskColor(
                          emergency.risk_level
                        )}
                        strokeWidth="18"
                        strokeLinecap="round"
                        pathLength="100"
                        strokeDasharray={
                          `${emergencyProbability} 100`
                        }
                      />

                      <text
                        x="120"
                        y="95"
                        textAnchor="middle"
                        fontSize="30"
                        fontWeight="700"
                        fill="#0F172A"
                      >
                        {number(
                          emergencyProbability,
                          2
                        )}%
                      </text>

                      <text
                        x="120"
                        y="116"
                        textAnchor="middle"
                        fontSize="12"
                        fill="#64748B"
                      >
                        Spike probability
                      </text>

                    </svg>

                  </div>

                  <div className="prediction-risk-details">

                    <div>
                      <span>Risk Level</span>
                      <RiskBadge
                        value={emergency.risk_level}
                      />
                    </div>

                    <div>
                      <span>Forecast Date</span>
                      <strong>
                        {dateLabel(
                          emergency.forecast_date
                        )}
                      </strong>
                    </div>

                    <div>
                      <span>Spike Threshold</span>
                      <strong>
                        {number(
                          emergency.waiting_spike_threshold_minutes
                        )} min
                      </strong>
                    </div>

                  </div>

                </>
              ) : (
                <div className="empty-state">
                  No emergency forecast available.
                </div>
              )}

            </section>

            <section className="chart-card">

              <div className="chart-card-header">

                <div>

                  <h2 className="card-title">
                    Department Overload Risk
                  </h2>

                  <p className="card-subtitle">
                    Peak predicted occupancy
                    percentage
                  </p>

                </div>

                <div className="executive-chart-icon">
                  <Activity size={22} />
                </div>

              </div>

              {overloadChart.length === 0 ? (
                <div className="empty-state">
                  No department forecasts available.
                </div>
              ) : (
                <div className="prediction-chart">

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <BarChart
                      data={overloadChart}
                      layout="vertical"
                      margin={{
                        top: 10,
                        right: 20,
                        left: 5,
                        bottom: 10,
                      }}
                    >

                      <CartesianGrid
                        stroke="#E2E8F0"
                        strokeDasharray="4 4"
                        horizontal={false}
                      />

                      <XAxis
                        type="number"
                        domain={[
                          0,
                          (max) => Math.max(100, max),
                        ]}
                        tickFormatter={(v) => `${v}%`}
                        tick={{
                          fontSize: 11,
                          fill: "#64748B",
                        }}
                      />

                      <YAxis
                        type="category"
                        dataKey="department_name"
                        width={115}
                        tick={{
                          fontSize: 11,
                          fill: "#64748B",
                        }}
                      />

                      <Tooltip
                        formatter={(value) => [
                          `${number(value, 2)}%`,
                          "Peak occupancy",
                        ]}
                      />

                      <ReferenceLine
                        x={75}
                        stroke="#D97706"
                        strokeDasharray="5 5"
                      />

                      <ReferenceLine
                        x={90}
                        stroke="#DC2626"
                        strokeDasharray="5 5"
                      />

                      <Bar
                        dataKey="peak_occupancy_percentage"
                        barSize={20}
                        radius={[0, 4, 4, 0]}
                      >

                        {overloadChart.map((row) => (
                          <Cell
                            key={row.department_id}
                            fill={riskColor(
                              row.risk_level
                            )}
                          />
                        ))}

                      </Bar>

                    </BarChart>

                  </ResponsiveContainer>

                </div>
              )}

              <div className="executive-chart-note">
                High risk: 75% · Critical risk: 90%
              </div>

            </section>

          </div>

          <section className="card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Department Forecast Scorecard
                </h2>

                <p className="card-subtitle">
                  Predicted demand and remaining
                  bed capacity
                </p>

              </div>

            </div>

            <div className="table-container">

              <table className="data-table">

                <thead>

                  <tr>
                    <th>Department</th>
                    <th>Total Beds</th>
                    <th>Average Demand</th>
                    <th>Peak Demand</th>
                    <th>Peak Occupancy</th>
                    <th>Minimum Remaining</th>
                    <th>Risk Level</th>
                  </tr>

                </thead>

                <tbody>

                  {overloadChart.map((row) => (
                    <tr key={row.department_id}>

                      <td>
                        <strong>
                          {row.department_name}
                        </strong>
                      </td>

                      <td>
                        {number(row.total_beds)}
                      </td>

                      <td>
                        {number(
                          row.average_predicted_demand,
                          2
                        )}
                      </td>

                      <td>
                        {number(
                          row.peak_predicted_demand
                        )}
                      </td>

                      <td>
                        {number(
                          row.peak_occupancy_percentage,
                          2
                        )}%
                      </td>

                      <td>
                        {number(
                          row.minimum_remaining_capacity
                        )}
                      </td>

                      <td>
                        <RiskBadge
                          value={row.risk_level}
                        />
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>

          </section>

          <section className="card">

            <div className="chart-card-header">

              <div>

                <h2 className="card-title">
                  Pharmacy Demand Anomalies
                </h2>

                <p className="card-subtitle">
                  Unusual medicine consumption
                  detected by Isolation Forest
                </p>

              </div>

              <div className="executive-chart-icon">
                <Pill size={22} />
              </div>

            </div>

            <div className="filter-toolbar">

              <div className="filter-group">

                <label htmlFor="pharmacy-risk">
                  Anomaly Risk Level
                </label>

                <select
                  id="pharmacy-risk"
                  className="form-control"
                  value={riskFilter}
                  onChange={(event) =>
                    setRiskFilter(event.target.value)
                  }
                >

                  <option value="All">
                    All risk levels
                  </option>

                  {[
                    ...new Set(
                      pharmacyAnomalies
                        .map((row) => row.risk_level)
                        .filter(Boolean)
                    ),
                  ].map((risk) => (
                    <option key={risk} value={risk}>
                      {risk}
                    </option>
                  ))}

                </select>

              </div>

              <button
                className="btn btn-secondary"
                onClick={() => setRiskFilter("All")}
              >
                Reset filter
              </button>

            </div>

            {filteredPharmacy.length === 0 ? (
              <div className="empty-state">
                No matching pharmacy records.
              </div>
            ) : (
              <div className="table-container">

                <table className="data-table">

                  <thead>

                    <tr>

                      {pharmacyColumns.map((key) => (
                        <th key={key}>
                          {key
                            .replaceAll("_", " ")
                            .replace(
                              /\b\w/g,
                              (letter) =>
                                letter.toUpperCase()
                            )}
                        </th>
                      ))}

                    </tr>

                  </thead>

                  <tbody>

                    {filteredPharmacy.map(
                      (row, index) => (
                        <tr
                          key={row.medicine_id || index}
                        >

                          {pharmacyColumns.map((key) => (
                            <td key={key}>

                              {key === "risk_level" ? (
                                <RiskBadge
                                  value={row[key]}
                                />
                              ) : (
                                formatCell(
                                  row[key],
                                  key
                                )
                              )}

                            </td>
                          ))}

                        </tr>
                      )
                    )}

                  </tbody>

                </table>

              </div>
            )}

          </section>

          <div className="prediction-source-footer">

            <span>
              Source: MediPulse 360 ML model outputs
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