import { useState, useMemo } from "react";

import {
  BedDouble,
  Building2,
  X,
  Info,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

import "./BedStatusMap.css";
import "./ExecutiveCharts.css";

export default function BedStatusMap({
  beds,
  allBeds,
}) {
  const [selectedBedId, setSelectedBedId] =
    useState(null);

  const selectedBed = beds.find(
    (bed) => bed.bed_id === selectedBedId
  );

  const statusColors = {
    available: {
      background: "#F0FDF4",
      color: "#15803D",
      border: "#BBF7D0",
    },
    occupied: {
      background: "#F0FDFA",
      color: "#0F766E",
      border: "#99F6E4",
    },
    maintenance: {
      background: "#FFFBEB",
      color: "#D97706",
      border: "#FDE68A",
    },
    unknown: {
      background: "#F8FAFC",
      color: "#64748B",
      border: "#E2E8F0",
    },
  };

  function getColors(status) {
    return (
      statusColors[
        String(status).toLowerCase()
      ] || statusColors.unknown
    );
  }

  function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? "—"
      : date.toLocaleString("en-IN");
  }

  const wardGroups = useMemo(() => {
    const groups = {};

    beds.forEach((bed) => {
      const id = bed.ward_id || "Unknown";

      if (!groups[id]) {
        groups[id] = {
          id,
          name: bed.ward_name || id,
          beds: [],
        };
      }

      groups[id].beds.push(bed);
    });

    return Object.values(groups)
      .sort((a, b) =>
        a.name.localeCompare(b.name)
      )
      .map((ward) => ({
        ...ward,
        beds: [...ward.beds].sort((a, b) =>
          String(a.bed_id).localeCompare(
            String(b.bed_id),
            undefined,
            { numeric: true }
          )
        ),
      }));
  }, [beds]);

  const capacityData = useMemo(() => {
    const groups = {};

    allBeds.forEach((bed) => {
      const id = bed.ward_id || "Unknown";

      if (!groups[id]) {
        groups[id] = {
          name: bed.ward_name || id,
          occupied: 0,
          available: 0,
          maintenance: 0,
          unknown: 0,
        };
      }

      const status = String(
        bed.status
      ).toLowerCase();

      if (
        ["occupied", "available", "maintenance"]
          .includes(status)
      ) {
        groups[id][status] += 1;
      } else {
        groups[id].unknown += 1;
      }
    });

    return Object.values(groups).sort(
      (a, b) => a.name.localeCompare(b.name)
    );
  }, [allBeds]);

  return (
    <section className="executive-analytics">

      {/* Ward capacity chart */}

      <article className="chart-card">

        <div className="chart-card-header">

          <div>
            <h2 className="card-title">
              Ward Capacity Comparison
            </h2>

            <p className="card-subtitle">
              Hospital-wide bed distribution by ward
            </p>
          </div>

          <div className="executive-chart-icon">
            <Building2 size={22} />
          </div>

        </div>

        <div
          style={{
            width: "100%",
            height: "350px",
            minWidth: 0,
          }}
        >

          <ResponsiveContainer
            width="100%"
            height="100%"
          >

            <BarChart
              data={capacityData}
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
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                tick={{
                  fontSize: 11,
                  fill: "#64748B",
                }}
              />

              <YAxis
                type="category"
                dataKey="name"
                width={135}
                axisLine={false}
                tickLine={false}
                tick={{
                  fontSize: 11,
                  fill: "#64748B",
                }}
              />

              <Tooltip
                formatter={(value, name) => [
                  `${value} beds`,
                  name,
                ]}
                contentStyle={{
                  borderRadius: "10px",
                  border: "1px solid #E2E8F0",
                  fontSize: "12px",
                }}
              />

              <Legend
                iconType="circle"
                iconSize={9}
                wrapperStyle={{
                  fontSize: "12px",
                  paddingTop: "15px",
                }}
              />

              <Bar
                dataKey="occupied"
                name="Occupied"
                stackId="capacity"
                fill="#0D9488"
                barSize={24}
              />

              <Bar
                dataKey="available"
                name="Available"
                stackId="capacity"
                fill="#94A3B8"
                barSize={24}
              />

              <Bar
                dataKey="maintenance"
                name="Maintenance"
                stackId="capacity"
                fill="#D97706"
                barSize={24}
              />

              {capacityData.some(
                (ward) => ward.unknown > 0
              ) && (
                <Bar
                  dataKey="unknown"
                  name="Unknown"
                  stackId="capacity"
                  fill="#64748B"
                  barSize={24}
                />
              )}

            </BarChart>

          </ResponsiveContainer>

        </div>

      </article>

      {/* Interactive bed status map */}

      <article className="chart-card">

        <div className="chart-card-header">

          <div>
            <h2 className="card-title">
              Interactive Bed Status Map
            </h2>

            <p className="card-subtitle">
              Select any bed to inspect its assignment
            </p>
          </div>

          <span className="status-badge status-neutral">
            {beds.length} beds displayed
          </span>

        </div>

        <div className="bed-map-legend">

          {[
            "Available",
            "Occupied",
            "Maintenance",
          ].map((status) => (
            <div
              className="bed-map-legend-item"
              key={status}
            >

              <span
                style={{
                  background:
                    getColors(status).color,
                }}
              />

              {status}

            </div>
          ))}

        </div>

        {/* Selected bed information */}

        {selectedBed && (
          <div className="bed-detail-panel">

            <div className="bed-detail-header">

              <div className="bed-detail-title">

                <BedDouble size={24} />

                <div>
                  <h3>{selectedBed.bed_id}</h3>

                  <p>
                    {selectedBed.ward_name}
                  </p>
                </div>

              </div>

              <button
                className="btn btn-secondary"
                aria-label="Close bed details"
                onClick={() =>
                  setSelectedBedId(null)
                }
              >
                <X size={18} />
              </button>

            </div>

            <div className="bed-detail-grid">

              {[
                ["Status", selectedBed.status],
                ["Bed Type", selectedBed.bed_type],
                [
                  "Department",
                  selectedBed.department_name,
                ],
                [
                  "Patient ID",
                  selectedBed.patient_id,
                ],
                [
                  "Visit ID",
                  selectedBed.visit_id,
                ],
                [
                  "Occupied Since",
                  formatDate(
                    selectedBed.occupied_since
                  ),
                ],
                [
                  "Released At",
                  formatDate(
                    selectedBed.released_at
                  ),
                ],
              ].map(([label, value]) => (
                <div
                  className="bed-detail-field"
                  key={label}
                >

                  <span>{label}</span>

                  <strong>{value || "—"}</strong>

                </div>
              ))}

            </div>

          </div>
        )}

        {wardGroups.length === 0 ? (
          <div className="empty-state">

            <BedDouble size={32} />

            <h3>No matching beds</h3>

            <p>Change the selected filters.</p>

          </div>
        ) : (
          <div className="bed-ward-list">

            {wardGroups.map((ward) => (
              <div
                className="bed-ward-section"
                key={ward.id}
              >

                <div className="bed-ward-header">

                  <div>
                    <Building2 size={18} />

                    <h3>{ward.name}</h3>
                  </div>

                  <span>
                    {ward.beds.length} beds displayed
                  </span>

                </div>

                <div className="bed-map-grid">

                  {ward.beds.map((bed) => {
                    const colors = getColors(
                      bed.status
                    );

                    const active =
                      selectedBedId === bed.bed_id;

                    return (
                      <button
                        key={bed.bed_id}
                        type="button"
                        className={`bed-map-tile ${
                          active
                            ? "bed-map-selected"
                            : ""
                        }`}
                        style={{
                          background:
                            colors.background,
                          color: colors.color,
                          borderColor:
                            colors.border,
                        }}
                        title={`${bed.bed_id} — ${bed.status}`}
                        aria-label={`${bed.bed_id}, ${bed.status}`}
                        aria-pressed={active}
                        onClick={() =>
                          setSelectedBedId(
                            active
                              ? null
                              : bed.bed_id
                          )
                        }
                      >

                        <BedDouble size={24} />

                        <strong>
                          {bed.bed_id}
                        </strong>

                        <span>
                          {bed.status || "Unknown"}
                        </span>

                      </button>
                    );
                  })}

                </div>

              </div>
            ))}

          </div>
        )}

        <div className="executive-chart-note">

          <Info size={15} />

          Bed assignments reflect the latest
          retrieved snapshot.

        </div>

      </article>

    </section>
  );
}