
import { useState } from "react";
import {
  Activity,
  Zap,
  Building2,
  Download,
} from "lucide-react";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";

import { fetchJson, useApiQuery } from "../data/api";

const csvFields = [
  "classroomId", "powerWatts", "energyKwh", "fanStatus",
  "lightStatus", "dataSource", "recordedAt",
];

function csvCell(value) {
  let text = String(value ?? "");
  if (typeof value === "string" && /^[\s\uFEFF]*[=+@-]|^[\t\r\n]/.test(text)) {
    text = "'" + text;
  }

  return '"' + text.replaceAll('"', '""') + '"';
}

function formatMetric(value, digits, unit) {
  return value == null ? "—" : `${value.toFixed(digits)} ${unit}`;
}

export default function AnalyticsReports() {
  const [selectedClassroom, setSelectedClassroom] = useState("all");
  const [groupBy, setGroupBy] = useState("day");
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  const filter = selectedClassroom === "all"
    ? ""
    : `classroomId=${encodeURIComponent(selectedClassroom)}`;
  const roomQuery = useApiQuery("/api/classrooms");
  const analyticsQuery = useApiQuery(
    `/api/analytics/energy?groupBy=${groupBy}${filter ? `&${filter}` : ""}`
  );
  const occupancyQuery = useApiQuery(`/api/occupancy${filter ? `?${filter}` : ""}`);
  const alertQuery = useApiQuery(`/api/alerts?alertType=energy_wastage${filter ? `&${filter}` : ""}`);

  const classrooms = roomQuery.data ?? [];
  const report = analyticsQuery.data;
  const energyTrend = report?.periods ?? [];
  const classroomEnergyUsage = report?.classrooms ?? [];
  const roomsInScope = classrooms.filter(
    (room) => selectedClassroom === "all" || room.classroomId === selectedClassroom
  );

  const statusByRoom = new Map(
    (occupancyQuery.data ?? []).map((record) => [record.classroomId, record.occupancyStatus])
  );

  function countOccupancy(status) {
    if (!roomQuery.data || !occupancyQuery.data) return "—";

    return roomsInScope.filter(
      (room) => (statusByRoom.get(room.classroomId) ?? "unknown") === status
    ).length;
  }

  async function downloadReport() {
    setExporting(true);
    setExportError("");

    try {
      const readings = await fetchJson(`/api/energy${filter ? `?${filter}` : ""}`);
      const rows = readings.map((reading) => csvFields.map((field) => csvCell(reading[field])).join(","));
      const csv = [csvFields.join(","), ...rows].join("\r\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = "drishti-energy-report.csv";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      setExportError(error.message);
    } finally {
      setExporting(false);
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">SMART CLASSROOM INTELLIGENCE</p>
          <h1>Analytics & Reports</h1>
          <p className="muted">
            Explore classroom energy data and occupancy summaries.
          </p>
        </div>

        <span className="demo-badge">● SIMULATED DATA</span>
      </header>

      {analyticsQuery.loading && <p role="status">Loading energy analytics…</p>}
      {analyticsQuery.error && <p role="alert">Could not load energy analytics. {analyticsQuery.error}</p>}
      {roomQuery.error && <p role="alert">Could not load classrooms. {roomQuery.error}</p>}
      {occupancyQuery.error && <p role="alert">Could not load occupancy. {occupancyQuery.error}</p>}
      {alertQuery.error && <p role="alert">Could not load wastage alerts. {alertQuery.error}</p>}
      {exportError && <p role="alert">Could not export the report. {exportError}</p>}

      <section className="panel analytics-toolbar">
        <div>
          <label htmlFor="analytics-classroom">
            Filter by classroom
          </label>

          <select
            id="analytics-classroom"
            value={selectedClassroom}
            onChange={(event) =>
              setSelectedClassroom(event.target.value)
            }
          >
            <option value="all">All classrooms</option>
            {classrooms.map((classroom) => (
              <option
                key={classroom.classroomId}
                value={classroom.classroomId}
              >
                {classroom.classroomName} ({classroom.classroomId})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="analytics-group">Group by</label>
          <select id="analytics-group" value={groupBy} onChange={(event) => setGroupBy(event.target.value)}>
            <option value="day">Day</option>
            <option value="week">Week</option>
            <option value="month">Month</option>
          </select>
        </div>

        <button
          type="button"
          className="report-button"
          onClick={downloadReport}
          disabled={exporting}
        >
          <Download size={17} />
          {exporting ? "Exporting…" : "Export CSV"}
        </button>
      </section>

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-top">
            <span>Recorded Energy</span>
            <Zap size={21} />
          </div>
          <div className="stat-value">
            {formatMetric(report?.totalEnergyKwh, 3, "kWh")}
          </div>
          <div className="stat-description">
            Consumption between meter readings
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Average Power</span>
            <Activity size={21} />
          </div>
          <div className="stat-value">
            {formatMetric(report?.averagePowerWatts, 0, "W")}
          </div>
          <div className="stat-description">
            Average of available selected readings
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Occupied Classrooms</span>
            <Building2 size={21} />
          </div>
          <div className="stat-value">{countOccupancy("occupied")}</div>
          <div className="stat-description">
            Latest saved occupancy records
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Wastage Alerts</span>
            <Zap size={21} />
          </div>
          <div className="stat-value">{alertQuery.data?.length ?? "—"}</div>
          <div className="stat-description">
            Energy-wastage alert records
          </div>
        </div>
      </section>

      <section className="dashboard-grid">
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Energy Trend</h2>
              <p className="muted">
                Consumption from saved meter readings
              </p>
            </div>
          </div>

          {report && energyTrend.length === 0 && <p className="muted">No measured energy intervals yet.</p>}
          {energyTrend.length > 0 && <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={energyTrend}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="periodStart" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="energyKwh"
                  name="Energy (kWh)"
                  stroke="#0f766e"
                  strokeWidth={3}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>}
        </div>

        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Occupancy Summary</h2>
              <p className="muted">
                Latest saved observations
              </p>
            </div>
          </div>

          <div className="occupancy-summary">
            <div>
              <span className="summary-dot occupied-dot" />
              <span>Occupied</span>
              <strong>
                {countOccupancy("occupied")}
              </strong>
            </div>

            <div>
              <span className="summary-dot empty-dot" />
              <span>Empty</span>
              <strong>
                {countOccupancy("empty")}
              </strong>
            </div>

            <div>
              <span className="summary-dot unknown-dot" />
              <span>Unknown</span>
              <strong>{countOccupancy("unknown")}</strong>
            </div>
          </div>
        </div>
      </section>

      <section className="panel classroom-panel">
        <div className="panel-heading">
          <div>
            <h2>Classroom Energy Comparison</h2>
            <p className="muted">
              Measured consumption by classroom
            </p>
          </div>
        </div>

        {report && classroomEnergyUsage.length === 0 && <p className="muted">No classroom consumption to compare yet.</p>}
        {classroomEnergyUsage.length > 0 && <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={classroomEnergyUsage}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="classroomId" />
              <YAxis />
              <Tooltip />
              <Bar
                dataKey="energyKwh"
                name="Energy (kWh)"
                fill="#0f766e"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>}
      </section>

      <section className="stats-grid" aria-label="Cost and wastage estimates">
        <div className="stat-card">
          <div className="stat-card-top"><span>Estimated Electricity Cost</span></div>
          <div className="stat-value">
            {report?.estimatedElectricityCost == null
              ? "—"
              : new Intl.NumberFormat("en-IN", { style: "currency", currency: report.currency })
                  .format(report.estimatedElectricityCost)}
          </div>
          <div className="stat-description">Energy charge at the configured tariff</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top"><span>Estimated Wasted Energy</span></div>
          <div className="stat-value">{formatMetric(report?.estimatedWastedEnergyKwh, 3, "kWh")}</div>
          {report && (
            <div className="stat-description">
              {report.occupancyAssessedIntervals ?? 0} of {report.measuredIntervals} intervals assessed
            </div>
          )}
        </div>
      </section>
    </main>
  );
}
