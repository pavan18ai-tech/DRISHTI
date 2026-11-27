import { useEffect, useState } from "react";
import { Search, Users, Building2 } from "lucide-react";

async function fetchJson(path, signal) {
  const response = await fetch(path, { signal });

  if (!response.ok) {
    throw new Error(`${path} returned HTTP ${response.status}.`);
  }

  return response.json();
}

export default function ClassroomMonitoring() {
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [classrooms, setClassrooms] = useState([]);
  const [occupancyLogs, setOccupancyLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadClassrooms() {
      try {
        const [rooms, occupancy] = await Promise.all([
          fetchJson("/api/classrooms", controller.signal),
          fetchJson("/api/occupancy", controller.signal),
        ]);

        if (!controller.signal.aborted) {
          setClassrooms(rooms);
          setOccupancyLogs(occupancy);
        }
      } catch (requestError) {
        if (!controller.signal.aborted) {
          setError(requestError.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadClassrooms();
    return () => controller.abort();
  }, []);

  const occupancyByClassroom = new Map(
    occupancyLogs.map((reading) => [reading.classroomId, reading])
  );

  const classroomRows = classrooms.map((classroom) => {
    const occupancy = occupancyByClassroom.get(classroom.classroomId);

    return {
      ...classroom,
      occupancyStatus: occupancy?.occupancyStatus ?? "unknown",
      personCount: occupancy?.personCount ?? null,
    };
  });

  const occupiedCount = classroomRows.filter(
    (classroom) => classroom.occupancyStatus === "occupied"
  ).length;

  const search = searchTerm.trim().toLowerCase();
  const filteredClassrooms = classroomRows.filter((classroom) => {
    const matchesSearch =
      classroom.classroomName.toLowerCase().includes(search) ||
      classroom.classroomId.toLowerCase().includes(search);

    const matchesStatus =
      statusFilter === "all" || classroom.occupancyStatus === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const dataReady = !loading && !error;

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">SMART CLASSROOM INTELLIGENCE</p>
          <h1>Classroom Monitoring</h1>
          <p className="muted">
            View classroom occupancy and building information.
          </p>
        </div>

        <span className="demo-badge">● SIMULATED DATA</span>
      </header>

      {loading && <p role="status">Loading classrooms…</p>}
      {error && <p role="alert">Could not load classrooms. {error}</p>}

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-top">
            <span>Total Classrooms</span>
            <Building2 size={21} />
          </div>
          <div className="stat-value">
            {dataReady ? classrooms.length : "—"}
          </div>
          <div className="stat-description">Registered classrooms</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <span>Occupied</span>
            <Users size={21} />
          </div>
          <div className="stat-value">
            {dataReady ? occupiedCount : "—"}
          </div>
          <div className="stat-description">Marked as occupied</div>
        </div>
      </section>

      <section className="panel classroom-panel" aria-busy={loading}>
        <div className="panel-heading">
          <div>
            <h2>Classroom Directory</h2>
            <p className="muted">
              Search and filter registered classrooms.
            </p>
          </div>

          {dataReady && (
            <span className="record-count">
              {filteredClassrooms.length} classrooms
            </span>
          )}
        </div>

        <div className="classroom-filters">
          <div className="search-box">
            <Search size={18} />
            <input
              type="text"
              aria-label="Search by classroom name or ID"
              placeholder="Search by name or classroom ID..."
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            aria-label="Filter by occupancy status"
          >
            <option value="all">All statuses</option>
            <option value="occupied">Occupied</option>
            <option value="empty">Empty</option>
            <option value="unknown">Unknown</option>
          </select>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Classroom</th>
                <th>Building</th>
                <th>Floor</th>
                <th>Occupancy</th>
                <th>People</th>
                <th>Active</th>
              </tr>
            </thead>

            <tbody>
              {filteredClassrooms.map((classroom) => (
                <tr key={classroom.classroomId}>
                  <td>
                    <strong>{classroom.classroomName}</strong>
                    <small>{classroom.classroomId}</small>
                  </td>
                  <td>{classroom.building ?? "—"}</td>
                  <td>{classroom.floor ?? "—"}</td>
                  <td>
                    <span className={`status-badge ${classroom.occupancyStatus}`}>
                      {classroom.occupancyStatus}
                    </span>
                  </td>
                  <td>{classroom.personCount ?? "—"}</td>
                  <td>{classroom.isActive ? "Yes" : "No"}</td>
                </tr>
              ))}

              {dataReady && filteredClassrooms.length === 0 && (
                <tr>
                  <td colSpan={6}>No matching classrooms found.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}