import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  LabelList,
} from "recharts";

import {
  Activity,
  ChartPie,
} from "lucide-react";

import "./ExecutiveCharts.css";

export default function PatientFlowCharts({
  summary,
}) {
  const eventDistribution = [
    {
      name: "Emergency Arrivals",
      shortName: "Emergency",
      value: Number(summary.emergency_arrivals ?? 0),
      color: "#D97706",
    },
    {
      name: "Admissions",
      shortName: "Admissions",
      value: Number(summary.admissions ?? 0),
      color: "#0D9488",
    },
    {
      name: "Discharges",
      shortName: "Discharges",
      value: Number(summary.discharges ?? 0),
      color: "#2563EB",
    },
    {
      name: "Bed Status Changes",
      shortName: "Bed changes",
      value: Number(summary.bed_status_changes ?? 0),
      color: "#0F766E",
    },
  ];

  const totalEvents = eventDistribution.reduce(
    (total, event) => total + event.value,
    0
  );

  const tooltipStyle = {
    borderRadius: "10px",
    border: "1px solid #E2E8F0",
    fontSize: "12px",
    background: "#FFFFFF",
  };

  return (
    <section className="executive-analytics">

      <div>
        <h2 className="card-title">
          Patient Flow Analytics
        </h2>

        <p className="card-subtitle">
          Distribution of processed streaming events
        </p>
      </div>

      <div className="chart-grid">

        {/* Patient flow bar chart */}

        <article className="chart-card">

          <div className="chart-card-header">

            <div>
              <h3 className="card-title">
                Patient Flow Distribution
              </h3>

              <p className="card-subtitle">
                Processed events by type
              </p>
            </div>

            <div className="executive-chart-icon">
              <Activity size={22} />
            </div>

          </div>

          {totalEvents === 0 ? (
            <div className="empty-state">
              No processed events available.
            </div>
          ) : (
            <div className="chart-container">

              <ResponsiveContainer
                width="100%"
                height="100%"
              >

                <BarChart
                  data={eventDistribution}
                  layout="vertical"
                  margin={{
                    top: 10,
                    right: 40,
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
                    allowDecimals={false}
                    domain={[0, "auto"]}
                    axisLine={false}
                    tickLine={false}
                    tick={{
                      fontSize: 11,
                      fill: "#64748B",
                    }}
                  />

                  <YAxis
                    type="category"
                    dataKey="shortName"
                    width={100}
                    axisLine={false}
                    tickLine={false}
                    tick={{
                      fontSize: 11,
                      fill: "#64748B",
                    }}
                  />

                  <Tooltip
                    cursor={{ fill: "#F1F5F9" }}
                    formatter={(value) => [
                      `${value} events`,
                      "Processed records",
                    ]}
                    contentStyle={tooltipStyle}
                  />

                  <Bar
                    dataKey="value"
                    barSize={30}
                    radius={[0, 6, 6, 0]}
                  >

                    {eventDistribution.map((event) => (
                      <Cell
                        key={event.name}
                        fill={event.color}
                      />
                    ))}

                    <LabelList
                      dataKey="value"
                      position="right"
                      fill="#0F172A"
                      fontSize={12}
                      fontWeight={600}
                    />

                  </Bar>

                </BarChart>

              </ResponsiveContainer>

            </div>
          )}

          <div className="executive-chart-note">
            Kafka and PySpark processed event totals
          </div>

        </article>

        {/* Streaming event donut chart */}

        <article className="chart-card">

          <div className="chart-card-header">

            <div>
              <h3 className="card-title">
                Streaming Event Summary
              </h3>

              <p className="card-subtitle">
                Event composition by category
              </p>
            </div>

            <div className="executive-chart-icon">
              <ChartPie size={22} />
            </div>

          </div>

          {totalEvents === 0 ? (
            <div className="empty-state">
              No event distribution available.
            </div>
          ) : (
            <div className="executive-donut">

              <ResponsiveContainer
                width="100%"
                height="100%"
              >

                <PieChart>

                  <Pie
                    data={eventDistribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius="65%"
                    outerRadius="88%"
                    paddingAngle={2}
                    stroke="none"
                  >

                    {eventDistribution.map((event) => (
                      <Cell
                        key={event.name}
                        fill={event.color}
                      />
                    ))}

                  </Pie>

                  <Tooltip
                    formatter={(value, name) => [
                      `${value} events`,
                      name,
                    ]}
                    contentStyle={tooltipStyle}
                  />

                </PieChart>

              </ResponsiveContainer>

              <div className="executive-donut-center">

                <strong>
                  {totalEvents.toLocaleString("en-IN")}
                </strong>

                <span>Total events</span>

              </div>

            </div>
          )}

          <div className="executive-bed-legend">

            {eventDistribution.map((event) => (
              <div
                className="executive-legend-row"
                key={event.name}
              >

                <span
                  className="executive-legend-dot"
                  style={{
                    background: event.color,
                  }}
                />

                <span>{event.name}</span>

                <strong>{event.value}</strong>

                <span className="executive-legend-percent">
                  {totalEvents > 0
                    ? (
                        event.value /
                        totalEvents *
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

    </section>
  );
}