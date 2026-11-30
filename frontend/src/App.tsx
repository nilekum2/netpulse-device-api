import { useEffect, useState, type FormEvent } from "react";
import {
  createDevice,
  deleteDevice,
  listDevices,
  updateDevice,
  type Device,
  type DeviceCreate,
  type DeviceStatus,
  type DeviceType,
  type DeviceUpdate,
} from "./api/devices";
import "./App.css";

function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [editingDevice, setEditingDevice] = useState<Device | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  async function loadDevices() {
    try {
      setDevices(await listDevices());
      setLoadError(null);
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Unable to load devices.");
    } finally {
      setIsLoading(false);
    }
  }

  function refreshDevices() {
    setIsLoading(true);
    setLoadError(null);
    void loadDevices();
  }

  useEffect(() => {
    let isActive = true;
    listDevices()
      .then((items) => {
        if (isActive) setDevices(items);
      })
      .catch((error: unknown) => {
        if (isActive) {
          setLoadError(error instanceof Error ? error.message : "Unable to load devices.");
        }
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    const location = String(formData.get("location") ?? "").trim();
    const deviceFields: DeviceUpdate = {
      name: String(formData.get("name") ?? "").trim(),
      device_type: String(formData.get("device_type")) as DeviceType,
      ip_address: String(formData.get("ip_address") ?? "").trim(),
      status: String(formData.get("status")) as DeviceStatus,
      location: location || null,
    };
    const device: DeviceCreate = {
      device_id: String(formData.get("device_id") ?? "").trim(),
      ...deviceFields,
    };

    setSubmitError(null);
    setActionError(null);
    setNotice(null);
    setIsSubmitting(true);
    try {
      if (editingDevice) {
        const updated = await updateDevice(editingDevice.device_id, deviceFields);
        setDevices((current) => current.map((item) => (
          item.device_id === updated.device_id ? updated : item
        )));
        setNotice(`${updated.name} was updated.`);
        setEditingDevice(null);
      } else {
        const created = await createDevice(device);
        setDevices((current) => [created, ...current]);
        setNotice(`${created.name} was added to the device registry.`);
      }
      form.reset();
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : "Unable to create device.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function beginEdit(device: Device) {
    setEditingDevice(device);
    setSubmitError(null);
    setActionError(null);
    setNotice(null);
  }

  function cancelEdit() {
    setEditingDevice(null);
    setSubmitError(null);
    setNotice(null);
  }

  async function handleDelete(device: Device) {
    if (!window.confirm(`Delete ${device.name} (${device.device_id})?`)) return;

    setDeletingId(device.device_id);
    setActionError(null);
    setNotice(null);
    try {
      await deleteDevice(device.device_id);
      setDevices((current) => current.filter((item) => item.device_id !== device.device_id));
      if (editingDevice?.device_id === device.device_id) setEditingDevice(null);
      setNotice(`${device.name} was deleted.`);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Unable to delete device.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="workspace">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true">N</span>
          <span>NETPULSE</span>
        </a>
        <div className="topbar-meta">
          <span className="environment"><span /> LOCAL ENVIRONMENT</span>
          <a className="docs-link" href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
            API documentation <span aria-hidden="true">&#8599;</span>
          </a>
        </div>
      </header>

      <main id="top" className="main-content">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">NETWORK OPERATIONS <span>/</span> INVENTORY</p>
            <h1 id="page-title">Device registry</h1>
            <p className="page-description">Register infrastructure and keep the current fleet in view.</p>
          </div>
          <div className="fleet-summary" aria-live="polite">
            <span className="summary-label">REGISTERED DEVICES</span>
            <strong>{isLoading || loadError ? "--" : devices.length.toString().padStart(2, "0")}</strong>
          </div>
        </section>

        <div className="content-grid">
          <section className="form-panel" aria-labelledby="register-heading">
            <div className="section-heading">
              <span className="section-index">01</span>
              <div>
                <h2 id="register-heading">Register a device</h2>
                <p>New equipment joins the registry immediately.</p>
              </div>
            </div>

            <form
              key={editingDevice?.device_id ?? "new-device"}
              className="device-form"
              onSubmit={handleSubmit}
            >
              <label>
                <span>Device ID <b>*</b></span>
                <input
                  name="device_id"
                  placeholder="RTR-101"
                  defaultValue={editingDevice?.device_id ?? ""}
                  required
                  maxLength={100}
                  readOnly={editingDevice !== null}
                />
              </label>
              <label>
                <span>Device name <b>*</b></span>
                <input
                  name="name"
                  placeholder="Branch Router"
                  defaultValue={editingDevice?.name ?? ""}
                  required
                  maxLength={100}
                />
              </label>
              <div className="field-row">
                <label>
                  <span>Type <b>*</b></span>
                  <select name="device_type" defaultValue={editingDevice?.device_type ?? "router"}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  <span>Initial status</span>
                  <select name="status" defaultValue={editingDevice?.status ?? "online"}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <label>
                <span>IPv4 address <b>*</b></span>
                <input
                  name="ip_address"
                  placeholder="192.168.10.1"
                  defaultValue={editingDevice?.ip_address ?? ""}
                  required
                  inputMode="decimal"
                  pattern="[0-9]{1,3}(\.[0-9]{1,3}){3}"
                  title="Enter an IPv4 address, for example 192.168.10.1"
                />
              </label>
              <label>
                <span>Location <small>OPTIONAL</small></span>
                <input
                  name="location"
                  placeholder="Server room"
                  defaultValue={editingDevice?.location ?? ""}
                  maxLength={200}
                />
              </label>

              {submitError && <p className="form-message error-message" role="alert">{submitError}</p>}
              {notice && <p className="form-message success-message" role="status">{notice}</p>}

              <button className="submit-button" type="submit" disabled={isSubmitting}>
                {isSubmitting ? (editingDevice ? "Saving changes..." : "Adding device...") : (editingDevice ? "Save changes" : "Add device")}
                {!isSubmitting && !editingDevice && <span aria-hidden="true">+</span>}
              </button>
              {editingDevice && (
                <button className="cancel-button" type="button" onClick={cancelEdit} disabled={isSubmitting}>
                  Cancel edit
                </button>
              )}
            </form>
          </section>

          <section className="registry-panel" aria-labelledby="registry-heading">
            <div className="registry-heading">
              <div className="section-heading">
                <span className="section-index">02</span>
                <div>
                  <h2 id="registry-heading">Current fleet</h2>
                  <p>Devices registered with the API.</p>
                </div>
              </div>
              <button className="reload-button" type="button" onClick={refreshDevices} disabled={isLoading}>
                <span aria-hidden="true">&#8635;</span> Reload
              </button>
            </div>

            {actionError && <p className="form-message error-message action-message" role="alert">{actionError}</p>}

            {isLoading ? (
              <div className="table-state" role="status">Loading devices...</div>
            ) : loadError ? (
              <div className="table-state table-error" role="alert">
                <strong>Could not reach the device registry.</strong>
                <span>{loadError}</span>
                <button type="button" onClick={refreshDevices}>Try again</button>
              </div>
            ) : devices.length === 0 ? (
              <div className="table-state empty-state">
                <span className="empty-mark" aria-hidden="true">+</span>
                <strong>No devices registered</strong>
                <span>Use the form to add the first device to this fleet.</span>
              </div>
            ) : (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">DEVICE</th>
                      <th scope="col">TYPE</th>
                      <th scope="col">IP ADDRESS</th>
                      <th scope="col">STATUS</th>
                      <th scope="col">LOCATION</th>
                      <th scope="col">ACTIONS</th>
                    </tr>
                  </thead>
                  <tbody>
                    {devices.map((device) => (
                      <tr key={device.device_id}>
                        <td>
                          <span className="device-name">{device.name}</span>
                          <span className="device-id">{device.device_id}</span>
                        </td>
                        <td className="type-cell">{device.device_type}</td>
                        <td className="ip-cell">{device.ip_address}</td>
                        <td>
                          <span className={`status status-${device.status}`}>
                            <span />{device.status}
                          </span>
                        </td>
                        <td className="location-cell">{device.location || "-"}</td>
                        <td className="device-actions">
                          <button type="button" onClick={() => beginEdit(device)} disabled={deletingId !== null}>
                            Edit
                          </button>
                          <button
                            type="button"
                            className="delete-action"
                            onClick={() => void handleDelete(device)}
                            disabled={deletingId !== null}
                            aria-label={`Delete ${device.name}`}
                          >
                            {deletingId === device.device_id ? "Deleting..." : "Delete"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="table-footer">
              <span>NETPULSE DEVICE SERVICE</span>
              <span>{devices.length} {devices.length === 1 ? "RECORD" : "RECORDS"}</span>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}

export default App;
