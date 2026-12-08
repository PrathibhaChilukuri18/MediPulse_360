import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell,
  ReferenceLine,
} from "recharts";

import {
  UsersRound,
  BedDouble,
  Clock,
  Activity,
} from "lucide-react";

import "./ExecutiveCharts.css";

export default function DepartmentCharts({
  departments,
}) {
  function numeric(value) {
    if (value === null || value === undefined) {
      return null;
    }

    const number = Number(value);

    return Number.isFinite(number)
      ? number
      : null;
  }

  const chartData = departments.map((item) => {
    const total = numeric(item.total_beds);
    const occupied = numeric(item.occupied_beds);
    const available = numeric(item.available_beds);

    return {
      name: item.department_name,
      inpatient: numeric(item.inpatient_visits),
      outpatient: numeric(item.outpatient_visits),
      occupied,
      available,
      maintenance:
        total !== null &&
        occupied !== null &&
        available !== null
          ? total - occupied - available
          : null,
      waiting: numeric(item.avg_waiting_minutes),
      load: numeric(
        item.department_load_percentage
      ),
    };
  });

  const tooltipStyle = {
    borderRadius: "10px",
    border: "1px solid #E2E8F0",
    fontSize: "12px",
    background: "#FFFFFF",
  };

  const charts = [
    {
      title: "Patient Volume by Department",
      subtitle: "Inpatient and outpatient visits",
      icon: UsersRound,
      unit: "visits",
      series: [
        {
          key: "inpatient",
          name: "Inpatient",
          color: "#0D9488",
        },
        {
          key: "outpatient",
          name: "Outpatient",
          color: "#93C5FD",
        },
      ],
      stacked: true,
    },
    {
      title: "Department Bed Capacity",
      subtitle: "Occupied, available and maintenance beds",
      icon: BedDouble,
      unit: "beds",
      series: [
        {
          key: "occupied",
          name: "Occupied",
          color: "#0D9488",
        },
        {
          key: "available",
          name: "Available",
          color: "#94A3B8",
        },
        {
          key: "maintenance",
          name: "Maintenance",
          color: "#D97706",
        },
      ],
      stacked: true,
    },
    {
      title: "Average Patient Waiting Time",
      subtitle: "Average recorded waiting minutes",
      icon: Clock,
      unit: "min",
      series: [
        {
          key: "waiting",
          name: "Average waiting",
          color: "#2563EB",
        },
      ],
    },
    {
      title: "Department Load Percentage",
      subtitle: "Capacity utilization by department",
      icon: Activity,
      unit: "%",
      series: [
        {
          key: "load",
          name: "Department load",
          color: "#0D9488",
        },
      ],
      isLoad: true,
    },
  ];

  return (
    <section className="executive-analytics">

      <div>
        <h2 className="card-title">
          Department Analytics
        </h2>

        <p className="card-subtitle">
          Comparative performance and capacity intelligence
        </p>
      </div>

      {chartData.length === 0 ? (
        <div className="card empty-state">
          <h3>No matching departments</h3>
          <p>Change the filters to view analytics.</p>
        </div>
      ) : (
        <div className="chart-grid">

          {charts.map((chart) => {
            const Icon = chart.icon;

            return (
              <article
                className="chart-card"
                key={chart.title}
              >

                <div className="chart-card-header">

                  <div>
                    <h3 className="card-title">
                      {chart.title}
                    </h3>

                    <p className="card-subtitle">
                      {chart.subtitle}
                    </p>
                  </div>

                  <div className="executive-chart-icon">
                    <Icon size={22} />
                  </div>

                </div>

                <div
                  style={{
                    width: "100%",
                    height: "340px",
                    minWidth: 0,
                  }}
                >

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <BarChart
                      data={chartData}
                      layout="vertical"
                      margin={{
                        top: 10,
                        right: 25,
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
                        domain={
                          chart.isLoad
                            ? [0, 100]
                            : [0, "auto"]
                        }
                        allowDecimals={false}
                        axisLine={false}
                        tickLine={false}
                        tick={{
                          fontSize: 11,
                          fill: "#64748B",
                        }}
                        tickFormatter={(value) =>
                          chart.isLoad
                            ? `${value}%`
                            : value
                        }
                      />

                      <YAxis
                        type="category"
                        dataKey="name"
                        width={115}
                        axisLine={false}
                        tickLine={false}
                        tick={{
                          fontSize: 11,
                          fill: "#64748B",
                        }}
                      />

                      <Tooltip
                        cursor={{
                          fill: "#F1F5F9",
                        }}
                        contentStyle={tooltipStyle}
                        formatter={(value, name) => [
                          `${Number(value).toLocaleString(
                            "en-IN",
                            {
                              maximumFractionDigits: 2,
                            }
                          )}${chart.unit === "%" ? "" : " "}${chart.unit}`,
                          name,
                        ]}
                      />

                      <Legend
                        wrapperStyle={{
                          fontSize: "11px",
                          paddingTop: "15px",
                        }}
                        iconType="circle"
                        iconSize={9}
                      />

                      {chart.isLoad && (
                        <>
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
                        </>
                      )}

                      {chart.series.map((series) => (
                        <Bar
                          key={series.key}
                          dataKey={series.key}
                          name={series.name}
                          fill={series.color}
                          stackId={
                            chart.stacked
                              ? "total"
                              : undefined
                          }
                          barSize={22}
                          radius={
                            chart.stacked
                              ? 0
                              : [0, 5, 5, 0]
                          }
                        >

                          {chart.isLoad &&
                            chartData.map((item) => (
                              <Cell
                                key={item.name}
                                fill={
                                  item.load >= 90
                                    ? "#DC2626"
                                    : item.load >= 75
                                      ? "#D97706"
                                      : "#0D9488"
                                }
                              />
                            ))}

                        </Bar>
                      ))}

                    </BarChart>

                  </ResponsiveContainer>

                </div>

                {chart.isLoad && (
                  <div className="executive-chart-note">

                    <span
                      className="executive-legend-dot"
                      style={{
                        background: "#D97706",
                      }}
                    />
                    High: 75%

                    <span
                      className="executive-legend-dot"
                      style={{
                        background: "#DC2626",
                      }}
                    />
                    Critical: 90%

                  </div>
                )}

              </article>
            );
          })}

        </div>
      )}

    </section>
  );
}