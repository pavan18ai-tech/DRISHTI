import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, ShieldAlert } from "lucide-react";

const statusClasses = {
  active: "unknown",
  acknowledged: "empty",
  resolved: "occupied",
};

async function fetchJson(path, options) {
  const response = await fetch(path, options);

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    const message =
      typeof error?.detail === "string"
        ? error.detail
        : `Request failed (HTTP ${response.status}).`;

    throw new Error(message);
  }

  return response.json();
}

export default function Alerts() {
  const [alertRecords, setAlertRecords] = useState([]);
  const [classrooms, setClassrooms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [pendingAlertId, setPendingAlertId] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };

    async function loadAlerts() {
      try {
        const [records, rooms] = await Promise.all([
          fetchJson("/api/alerts", options),
          fetchJson("/api/classrooms", options),
        ]);

        setAlertRecords(records);
        setClassrooms(rooms);
      } catch (error) {
        if (!controller.signal.aborted) {
          setLoadError(error.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadAlerts();
    return () => controller.abort();
  }, []);

  async function updateAlert(alertId, action) {
    setPendingAlertId(alertId);
    setActionError("");

    try {
      const updatedAlert = await fetchJson(
        `/api/alerts/${encodeURIComponent(alertId)}/${action}`,
        { method: "PATCH" }
      );

      setAlertRecords((previousAlerts) =>
        previousAlerts.map((alert) =>
          alert.id === updatedAlert.id ? updatedAlert : alert
        )
      );
    } catch (error) {
      setActionError(`Could not ${action} the alert. ${error.message}`);
    } finally {
      setPendingAlertId(null);
    }
  }

  function countByStatus(status) {
    return alertRecords.filter((alert) => alert.alertStatus === status).length;
  }

  function getClassroomName(classroomId) {
    return classrooms.find((room) => room.classroomId === classroomId)
      ?.classroomName ?? classroomId;
  }

  const cards = [
    {
      title: "Active Alerts",
      value: countByStatus("active"),
      icon: AlertTriangle,
      description: "Awaiting acknowledgement",
    },
    {
      title: "Acknowledged",
      value: countByStatus("acknowledged"),
      icon: Clock,
      description: "Reviewed alerts",
    },
    {
      title: "Resolved",
      value: countByStatus("resolved"),
      icon: CheckCircle2,
      description: "Closed alerts",
    },
    {
      title: "Total Alerts",
      value: alertRecords.length,
      icon: ShieldAlert,
      description: "Available alert records",
    },
  ];

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">SMART CLASSROOM INTELLIGENCE</p>
          <h1>Alerts &amp; Notifications</h1>
          <p className="muted">Review classroom energy and system alerts.</p>
        </div>
        <span className="demo-badge">● SIMULATED DATA</span>
      </header>

      {loadError && <p role="alert">Could not load alerts. {loadError}</p>}
      {actionError && <p role="alert">{actionError}</p>}

      <section className="stats-grid">
        {cards.map(({ title, value, icon: Icon, description }) => (
          <div className="stat-card" key={title}>
            <div className="stat-card-top">
              <span>{title}</span>
              <Icon size={21} />
            </div>
            <div className="stat-value">
              {loading || loadError ? "—" : value}
            </div>
            <div className="stat-description">{description}</div>
          </div>
        ))}
      </section>

      <section className="panel classroom-panel" aria-busy={loading}>
        <div className="panel-heading">
          <div>
            <h2>Alert History</h2>
            <p className="muted">
              Acknowledge or resolve an alert to update its status.
            </p>
          </div>
          {!loading && !loadError && (
            <span className="record-count">{alertRecords.length} records</span>
          )}
        </div>

        {loading && <p role="status">Loading alerts…</p>}

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Alert</th>
                <th>Classroom</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Created At</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {alertRecords.map((alert) => (
                <tr key={alert.id}>
                  <td>
                    <strong>{alert.alertType.replaceAll("_", " ")}</strong>
                    <small>{alert.id}</small>
                    <small>{alert.message}</small>
                  </td>
                  <td>
                    {getClassroomName(alert.classroomId)}
                    <small>{alert.classroomId}</small>
                  </td>
                  <td>
                    <span className={`status-badge ${alert.severity}`}>
                      {alert.severity}
                    </span>
                  </td>
                  <td>
                    <span className={`status-badge ${statusClasses[alert.alertStatus]}`}>
                      {alert.alertStatus}
                    </span>
                  </td>
                  <td>{new Date(alert.createdAt).toLocaleString()}</td>
                  <td>
                    {alert.alertStatus === "active" && (
                      <button
                        type="button"
                        className="alert-action"
                        disabled={pendingAlertId !== null}
                        onClick={() => updateAlert(alert.id, "acknowledge")}
                      >
                        Acknowledge
                      </button>
                    )}
                    {alert.alertStatus !== "resolved" && (
                      <button
                        type="button"
                        className="alert-action resolve-action"
                        disabled={pendingAlertId !== null}
                        onClick={() => updateAlert(alert.id, "resolve")}
                      >
                        Resolve
                      </button>
                    )}
                    {pendingAlertId === alert.id && <small>Saving…</small>}
                    {alert.alertStatus === "resolved" && (
                      <span className="muted">Completed</span>
                    )}
                  </td>
                </tr>
              ))}
              {!loading && !loadError && alertRecords.length === 0 && (
                <tr>
                  <td colSpan={6}>No alerts available.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}