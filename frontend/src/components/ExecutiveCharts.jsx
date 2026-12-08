import { useState, useEffect, useMemo } from "react";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";

import {
  BrainCircuit,
  BedDouble,
  Activity,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import api from "../api";
import "./ExecutiveCharts.css";

export default function ExecutiveCharts({
  data,
  retrievedAt,
}) {
  const [forecast, setForecast] = useState([]);
  const [forecastLoading, setForecastLoading] =
    useState(true);
  const [forecastError, setForecastError] =
    useState("");
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    let cancelled = false;

    async function loadForecast() {
      setForecastLoading(true);
      setForecastError("");

      try {
        const response = await api.get("/forecasts");

        const records =
          response.data.bed_demand_forecast;

        if (!Array.isArray(records)) {
          throw new Error("Invalid forecast data");
        }

        if (!cancelled) {
          setForecast(records);
        }
      } catch {
        if (!cancelled) {
          setForecast([]);
          setForecastError(
            "Unable to retrieve bed demand forecasts."
          );
        }
      } finally {
        if (!cancelled) {
          setForecastLoading(false);
        }
      }
    }

    loadForecast();

    return () => {
      cancelled = true;
    };
  }, [retrievedAt, retryCount]);

  const dailyForecast = useMemo(() => {
    const grouped = {};

    forecast.forEach((record) => {
      const date = record.forecast_date;
      const demand = Number(
        record.predicted_bed_demand
      );

      if (!date || !Number.isFinite(demand)) {
        return;
      }

      grouped[date] =
        (grouped[date] || 0) + demand;
    });

    return Object.entries(grouped)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, demand]) => ({
        date,
        demand: Math.round(demand),
        label: new Date(
          `${date.slice(0, 10)}T00:00:00`
        ).toLocaleDateString("en-IN", {
          day: "numeric",
          month: "short",
        }),
      }));
  }, [forecast]);

  const totalBeds = Number(data.total_beds);
  const occupiedBeds = Number(data.occupied_beds);
  const availableBeds = Number(data.available_beds);

  const maintenanceBeds =
    totalBeds - occupiedBeds - availableBeds;

  const bedDistribution = [
    {
      name: "Occupied",
      value: occupiedBeds,
      color: "#0D9488",
    },
    {
      name: "Available",
      value: availableBeds,
      color: "#94A3B8",
    },
    {
      name: "Maintenance",
      value: maintenanceBeds,
      color: "#D97706",
    },
  ];

  const riskMetrics = [
    {
      label: "Emergency waiting breach",
      description: "Visits exceeding 30 minutes",
      value: data.waiting_breach_percentage,
      color: "#D97706",
    },
    {
      label: "Laboratory SLA breach",
      description: "Completed tests exceeding SLA",
      value: data.sla_breach_percentage,
      color: "#D97706",
    },
    {
      label: "30-day readmission rate",
      description: "Eligible discharged inpatients",
      value: data.readmission_rate_percentage,
      color: "#2563EB",
    },
  ];

  return (
    <section className="executive-analytics">

      <div>
        <h2 className="card-title">
          Operational Analytics
        </h2>

        <p className="card-subtitle">
          Capacity intelligence and performance monitoring
        </p>
      </div>

      <div className="chart-grid-wide">

        {/* Bed demand forecast */}

        <article className="chart-card">

          <div className="chart-card-header">

            <div>
              <h3 className="card-title">
                7-Day Bed Demand Forecast
              </h3>

              <p className="card-subtitle">
                Predicted hospital-wide bed demand
              </p>
            </div>

            <div className="executive-chart-icon">
              <BrainCircuit size={22} />
            </div>

          </div>

          {forecastLoading ? (
            <div className="loading-state">
              <div className="spinner" />
              <p>Loading forecast...</p>
            </div>
          ) : forecastError ? (
            <div className="error-state">
              <AlertCircle size={30} />
              <p>{forecastError}</p>

              <button
                className="btn btn-secondary"
                onClick={() =>
                  setRetryCount((count) => count + 1)
                }
              >
                <RefreshCw size={15} />
                Retry
              </button>
            </div>
          ) : dailyForecast.length === 0 ? (
            <div className="empty-state">
              No forecast records available.
            </div>
          ) : (
            <div className="chart-container">

              <ResponsiveContainer
                width="100%"
                height="100%"
              >
                <AreaChart
                  data={dailyForecast}
                  margin={{
                    top: 15,
                    right: 15,
                    left: -15,
                    bottom: 5,
                  }}
                >

                  <defs>
                    <linearGradient
                      id="bedDemandGradient"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop
                        offset="0%"
                        stopColor="#0D9488"
                        stopOpacity={0.3}
                      />
                      <stop
                        offset="100%"
                        stopColor="#0D9488"
                        stopOpacity={0.02}
                      />
                    </linearGradient>
                  </defs>

                  <CartesianGrid
                    strokeDasharray="4 4"
                    stroke="#E2E8F0"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="label"
                    tick={{
                      fontSize: 11,
                      fill: "#64748B",
                    }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <YAxis
                    domain={[0, "auto"]}
                    allowDecimals={false}
                    tick={{
                      fontSize: 11,
                      fill: "#64748B",
                    }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <Tooltip
                    formatter={(value) => [
                      `${value} beds`,
                      "Predicted demand",
                    ]}
                    contentStyle={{
                      borderRadius: "10px",
                      border: "1px solid #E2E8F0",
                      fontSize: "12px",
                    }}
                  />

                  <Area
                    type="linear"
                    dataKey="demand"
                    stroke="#0D9488"
                    strokeWidth={3}
                    fill="url(#bedDemandGradient)"
                    dot={{
                      r: 4,
                      fill: "#0D9488",
                      stroke: "#FFFFFF",
                      strokeWidth: 2,
                    }}
                    activeDot={{ r: 6 }}
                  />

                </AreaChart>
              </ResponsiveContainer>

            </div>
          )}

          <div className="executive-chart-note">
            <span className="executive-legend-dot" />

            Experimental model · Saved forecast results
          </div>

        </article>

        {/* Bed capacity distribution */}

        <article className="chart-card">

          <div className="chart-card-header">

            <div>
              <h3 className="card-title">
                Bed Capacity Distribution
              </h3>

              <p className="card-subtitle">
                Current hospital snapshot
              </p>
            </div>

            <div className="executive-chart-icon">
              <BedDouble size={22} />
            </div>

          </div>

          <div className="executive-donut">

            <ResponsiveContainer
              width="100%"
              height="100%"
            >
              <PieChart>

                <Pie
                  data={bedDistribution}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius="65%"
                  outerRadius="88%"
                  paddingAngle={2}
                  stroke="none"
                >
                  {bedDistribution.map((item) => (
                    <Cell
                      key={item.name}
                      fill={item.color}
                    />
                  ))}
                </Pie>

                <Tooltip
                  formatter={(value, name) => [
                    `${value} beds`,
                    name,
                  ]}
                  contentStyle={{
                    borderRadius: "10px",
                    fontSize: "12px",
                  }}
                />

              </PieChart>
            </ResponsiveContainer>

            <div className="executive-donut-center">
              <strong>{totalBeds}</strong>
              <span>Total beds</span>
            </div>

          </div>

          <div className="executive-bed-legend">

            {bedDistribution.map((item) => (
              <div
                className="executive-legend-row"
                key={item.name}
              >

                <span
                  className="executive-legend-dot"
                  style={{ background: item.color }}
                />

                <span>{item.name}</span>

                <strong>{item.value}</strong>

                <span className="executive-legend-percent">
                  {totalBeds > 0
                    ? (
                        item.value /
                        totalBeds *
                        100
                      ).toFixed(1)
                    : "0.0"}
                  %
                </span>

              </div>
            ))}

          </div>

        </article>

      </div>

      {/* Operational risk summary */}

      <article className="chart-card">

        <div className="chart-card-header">

          <div>
            <h3 className="card-title">
              Operational Risk Summary
            </h3>

            <p className="card-subtitle">
              Service performance and quality indicators
            </p>
          </div>

          <div className="executive-chart-icon">
            <Activity size={22} />
          </div>

        </div>

        <div className="executive-risk-grid">

          {riskMetrics.map((metric) => {
            const valid =
              metric.value !== null &&
              metric.value !== undefined &&
              Number.isFinite(Number(metric.value));

            const value = valid
              ? Number(metric.value)
              : 0;

            return (
              <div
                className="executive-risk-item"
                key={metric.label}
              >

                <div className="executive-risk-top">

                  <h4>{metric.label}</h4>

                  <strong style={{ color: metric.color }}>
                    {valid
                      ? `${value.toFixed(2)}%`
                      : "N/A"}
                  </strong>

                </div>

                <p>{metric.description}</p>

                <div
                  className="executive-progress-track"
                  role="progressbar"
                  aria-label={metric.label}
                  aria-valuenow={valid ? value : undefined}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >

                  <div
                    className="executive-progress-fill"
                    style={{
                      width: `${Math.max(
                        0,
                        Math.min(value, 100)
                      )}%`,
                      background: metric.color,
                    }}
                  />

                </div>

              </div>
            );
          })}

        </div>

      </article>

    </section>
  );
}