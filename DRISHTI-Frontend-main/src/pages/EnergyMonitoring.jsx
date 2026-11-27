
import { useState } from "react";
import { Zap, Activity, Fan, Lightbulb } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";

import { useApiQuery } from "../data/api";

function equipmentStatus(value) {
  if (value === true) return { label: "On", style: "occupied" };
  if (value === false) return { label: "Off", style: "empty" };
  return { label: "Unknown", style: "unknown" };
}

export default function EnergyMonitoring() {
  const [selectedClassroom, setSelectedClassroom] = useState("all");
  const classroomQuery = useApiQuery("/api/classrooms");
  const readingPath = selectedClassroom === "all"
    ? "/api/energy"
    : `/api/energy?classroomId=${encodeURIComponent(selectedClassroom)}`;
  const readingsQuery = useApiQuery(readingPath);

  const classrooms = classroomQuery.data ?? [];
  const filteredReadings = readingsQuery.data ?? [];
  const latestByClassroom = new Map();

  for (const reading of filteredReadings) {
    if (!latestByClassroom.has(reading.classroomId)) {
      latestByClassroom.set(reading.classroomId, reading);
    }
  }

  const latestReadings = [...latestByClassroom.values()];
  const totalPowerWatts = latestReadings.reduce((sum, reading) => sum + reading.powerWatts, 0);
  const totalEnergyKwh = latestReadings.reduce((sum, reading) => sum + reading.energyKwh, 0);
  const knownFanStatuses = latestReadings.filter((reading) => typeof reading.fanStatus === "boolean");
  const knownLightStatuses = latestReadings.filter((reading) => typeof reading.lightStatus === "boolean");
  const fansOn = knownFanStatuses.filter((reading) => reading.fanStatus).length;
  const lightsOn = knownLightStatuses.filter((reading) => reading.lightStatus).length;
  const hasReadings = latestReadings.length > 0;

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">SMART CLASSROOM INTELLIGENCE</p>
          <h1>Energy Monitoring</h1>
          <p className="muted">
            Review power readings and classroom energy usage.
          </p>
        </div>

        <span className="demo-badge">● SIMULATED DATA</span>
      </header>

      {classroomQuery.error && <p role="alert">Could not load classrooms. {classroomQuery.error}</p>}
      {readingsQuery.error && <p role="alert">Could not load energy readings. {readingsQuery.error}</p>}
      {readingsQuery.loading && <p role="status">Loading energy readings…</p>}

      <section className="panel energy-filter-panel">
        <label htmlFor="classroom-filter">Select classroom</label>
        <select
          id="classroom-filter"
          value={selectedClassroom}
          onChange={(event) => setSelectedClassroom(event.target.value)}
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
      </section>

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-top">
            <span>Reported Power</span>
            <Zap size={21} />
          </div>
          <div className="stat-value">{hasReadings ? `${totalPowerWatts} W` : "—"}</div>
          <div className="stat-description">
            Latest saved power reading per classroom
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Meter Total</span>
            <Activity size={21} />
          </div>
          <div className="stat-value">{hasReadings ? `${totalEnergyKwh.toFixed(2)} kWh` : "—"}</div>
          <div className="stat-description">
            Latest cumulative meter readings
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Fans Reported On</span>
            <Fan size={21} />
          </div>
          <div className="stat-value">{hasReadings ? fansOn : "—"}</div>
          <div className="stat-description">
            Of {knownFanStatuses.length} known fan statuses
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Lights Reported On</span>
            <Lightbulb size={21} />
          </div>
          <div className="stat-value">{hasReadings ? lightsOn : "—"}</div>
          <div className="stat-description">
            Of {knownLightStatuses.length} known light statuses
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Classroom Power Comparison</h2>
            <p className="muted">
              Latest saved power reading per classroom
            </p>
          </div>
          <Zap size={23} />
        </div>

        <div className="chart-container">
          {hasReadings ? (
            <ResponsiveContainer width="100%" height="100%">
            <BarChart data={latestReadings}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="classroomId" />
              <YAxis />
              <Tooltip />
              <Bar
                dataKey="powerWatts"
                name="Power (W)"
                fill="#0f766e"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
            </ResponsiveContainer>
          ) : readingsQuery.data && <p className="muted">No power readings available.</p>}
        </div>
      </section>

      <section className="panel classroom-panel">
        <div className="panel-heading">
          <div>
            <h2>Energy Readings</h2>
            <p className="muted">
              Equipment status and available measurements
            </p>
          </div>
          <span className="record-count">
            {readingsQuery.data ? `${filteredReadings.length} records` : "—"}
          </span>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Classroom ID</th>
                <th>Power (W)</th>
                <th>Meter Total (kWh)</th>
                <th>Recorded At</th>
                <th>Fan</th>
                <th>Light</th>
                <th>Source</th>
              </tr>
            </thead>

            <tbody>
              {filteredReadings.map((reading) => {
                const fan = equipmentStatus(reading.fanStatus);
                const light = equipmentStatus(reading.lightStatus);

                return (
                  <tr key={reading.id}>
                    <td>{reading.classroomId}</td>
                    <td>{reading.powerWatts ?? "Unavailable"}</td>
                    <td>{reading.energyKwh ?? "Unavailable"}</td>
                    <td>{new Date(reading.recordedAt).toLocaleString("en-IN")}</td>
                    <td><span className={`status-badge ${fan.style}`}>{fan.label}</span></td>
                    <td><span className={`status-badge ${light.style}`}>{light.label}</span></td>
                    <td>{reading.dataSource}</td>
                  </tr>
                );
              })}

              {readingsQuery.data && filteredReadings.length === 0 && (
                <tr>
                  <td colSpan={7}>No energy readings available.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
