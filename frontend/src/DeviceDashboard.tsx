import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Check,
  CircleHelp,
  LoaderCircle,
  MapPin,
  Pencil,
  Plus,
  RefreshCw,
  Router,
  Search,
  Server,
  ShieldCheck,
  Trash2,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react'
import { API_BASE_URL, createDevice, deleteDevice, getAlerts, getHealth, listDevices, updateDevice, updateDeviceStatus } from './api/client'
import type { AlertResponse, DeviceCreate, DeviceResponse, DeviceType } from './api/types'
import './dashboard.css'

const emptyDevice: DeviceCreate = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
  location: '',
}

function deviceIcon(type: DeviceType) {
  if (type === 'router') return <Router aria-hidden="true" />
  if (type === 'server') return <Server aria-hidden="true" />
  return <Activity aria-hidden="true" />
}

function formatAlertTime(timestamp: string) {
  return new Intl.DateTimeFormat(undefined, {
    hour: 'numeric',
    minute: '2-digit',
    month: 'short',
    day: 'numeric',
  }).format(new Date(timestamp))
}

function fetchDashboardData() {
  return Promise.all([getHealth(), listDevices(), getAlerts()])
}

function DeviceDashboard() {
  const [devices, setDevices] = useState<DeviceResponse[]>([])
  const [alerts, setAlerts] = useState<AlertResponse[]>([])
  const [health, setHealth] = useState<'checking' | 'online' | 'offline'>('checking')
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [updatingDevice, setUpdatingDevice] = useState<string | null>(null)
  const [deletingDevice, setDeletingDevice] = useState<string | null>(null)
  const [editingDevice, setEditingDevice] = useState<DeviceResponse | null>(null)
  const [form, setForm] = useState<DeviceCreate>(emptyDevice)
  const [search, setSearch] = useState('')
  const [loadError, setLoadError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')

  const loadDashboard = useCallback(async () => {
    try {
      const [healthResponse, deviceResponse, alertResponse] = await fetchDashboardData()
      setLoadError('')
      setHealth(healthResponse.status === 'ok' ? 'online' : 'offline')
      setDevices(deviceResponse)
      setAlerts(alertResponse)
    } catch (error) {
      setHealth('offline')
      setLoadError(error instanceof Error ? error.message : 'Could not load the device API.')
    } finally {
      setIsLoading(false)
    }
  }, [])

  function handleRefresh() {
    setIsLoading(true)
    void loadDashboard()
  }

  useEffect(() => {
    let cancelled = false
    void fetchDashboardData()
      .then(([healthResponse, deviceResponse, alertResponse]) => {
        if (cancelled) return
        setHealth(healthResponse.status === 'ok' ? 'online' : 'offline')
        setDevices(deviceResponse)
        setAlerts(alertResponse)
      })
      .catch((error: unknown) => {
        if (cancelled) return
        setHealth('offline')
        setLoadError(error instanceof Error ? error.message : 'Could not load the device API.')
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.length - onlineCount
  const filteredDevices = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return devices
    return devices.filter((device) =>
      [device.name, device.device_id, device.ip_address, device.location ?? '']
        .join(' ')
        .toLowerCase()
        .includes(query),
    )
  }, [devices, search])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsSubmitting(true)
    setFormError('')
    setNotice('')
    try {
      const deviceData = {
        name: form.name.trim(),
        device_type: form.device_type,
        ip_address: form.ip_address.trim(),
        status: form.status,
        location: form.location?.trim() || undefined,
      }
      if (editingDevice) {
        await updateDevice(editingDevice.device_id, deviceData)
        setNotice(`Updated ${form.name.trim()}.`)
        setEditingDevice(null)
      } else {
        await createDevice({ ...deviceData, device_id: form.device_id.trim() })
        setNotice(`${form.name.trim()} added to the fleet.`)
      }
      setForm(emptyDevice)
      setIsLoading(true)
      await loadDashboard()
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Could not register this device.')
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleStatusToggle(device: DeviceResponse) {
    const nextStatus = device.status === 'online' ? 'offline' : 'online'
    setUpdatingDevice(device.device_id)
    setNotice('')
    try {
      await updateDeviceStatus(device.device_id, nextStatus)
      setNotice(`${device.name} marked ${nextStatus}.`)
      setIsLoading(true)
      await loadDashboard()
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : 'Could not update device status.')
    } finally {
      setUpdatingDevice(null)
    }
  }

  async function handleDelete(device: DeviceResponse) {
    if (!window.confirm(`Remove ${device.name} from the fleet?`)) return
    setDeletingDevice(device.device_id)
    setNotice('')
    try {
      await deleteDevice(device.device_id)
      setNotice(`${device.name} removed from the fleet.`)
      if (editingDevice?.device_id === device.device_id) {
        setEditingDevice(null)
        setForm(emptyDevice)
      }
      setIsLoading(true)
      await loadDashboard()
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : 'Could not delete this device.')
    } finally {
      setDeletingDevice(null)
    }
  }

  function handleEdit(device: DeviceResponse) {
    setEditingDevice(device)
    setForm({ ...device })
    setFormError('')
    document.getElementById('register-heading')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  function cancelEdit() {
    setEditingDevice(null)
    setForm(emptyDevice)
    setFormError('')
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="NetPulse overview">
          <span className="brand-mark"><Activity aria-hidden="true" /></span>
          <span>netpulse<span className="brand-period">.</span></span>
        </a>
        <nav className="primary-nav" aria-label="Main navigation">
          <a className="nav-link is-active" href="#overview">Overview</a>
          <a className="nav-link" href="#devices">Devices</a>
          <a className="nav-link" href="#alerts">Alerts</a>
        </nav>
        <div className={`connection-state connection-${health}`} aria-live="polite">
          <span className="connection-dot" />
          <span>{health === 'checking' ? 'Connecting' : health === 'online' ? 'API connected' : 'API unavailable'}</span>
        </div>
      </header>

      <main id="overview" className="main-content">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Network operations <span>/</span> Overview</p>
            <h1>Device fleet</h1>
            <p className="page-description">A clear view of the infrastructure your team depends on.</p>
          </div>
          <div className="heading-actions">
            <a className="docs-link" href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">
              API reference <ArrowUpRight aria-hidden="true" />
            </a>
            <button className="icon-button" type="button" onClick={handleRefresh} disabled={isLoading} aria-label="Refresh dashboard" title="Refresh dashboard">
              <RefreshCw className={isLoading ? 'is-spinning' : ''} aria-hidden="true" />
            </button>
          </div>
        </section>

        <section className="metrics" aria-label="Fleet summary">
          <article className="metric">
            <div className="metric-topline"><span>Registered devices</span><span className="metric-icon"><Activity aria-hidden="true" /></span></div>
            <strong>{isLoading ? '—' : devices.length.toString().padStart(2, '0')}</strong>
            <span className="metric-caption">Across all locations</span>
          </article>
          <article className="metric metric-online">
            <div className="metric-topline"><span>Online</span><span className="metric-icon"><Wifi aria-hidden="true" /></span></div>
            <strong>{isLoading ? '—' : onlineCount.toString().padStart(2, '0')}</strong>
            <span className="metric-caption">Reporting normally</span>
          </article>
          <article className="metric metric-offline">
            <div className="metric-topline"><span>Offline</span><span className="metric-icon"><WifiOff aria-hidden="true" /></span></div>
            <strong>{isLoading ? '—' : offlineCount.toString().padStart(2, '0')}</strong>
            <span className="metric-caption">Needs attention</span>
          </article>
          <article className="metric metric-alerts">
            <div className="metric-topline"><span>Recent alerts</span><span className="metric-icon"><AlertTriangle aria-hidden="true" /></span></div>
            <strong>{isLoading ? '—' : alerts.length.toString().padStart(2, '0')}</strong>
            <span className="metric-caption">Status transitions</span>
          </article>
        </section>

        {loadError && (
          <div className="banner banner-error" role="alert">
            <CircleHelp aria-hidden="true" /><span>{loadError}</span>
            <button type="button" onClick={handleRefresh} aria-label="Retry loading"><RefreshCw aria-hidden="true" /></button>
          </div>
        )}
        {notice && (
          <div className="banner banner-success" role="status">
            <Check aria-hidden="true" /><span>{notice}</span>
            <button type="button" onClick={() => setNotice('')} aria-label="Dismiss message"><X aria-hidden="true" /></button>
          </div>
        )}

        <div className="workspace-grid">
          <section className="panel device-panel" id="devices">
            <div className="panel-heading">
              <div><p className="eyebrow">Inventory</p><h2>All devices <span className="count-badge">{devices.length}</span></h2></div>
              <label className="search-box">
                <Search aria-hidden="true" /><span className="visually-hidden">Search devices</span>
                <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search devices" />
                {search && <button type="button" aria-label="Clear search" onClick={() => setSearch('')}><X aria-hidden="true" /></button>}
              </label>
            </div>
            <div className="table-scroll">
              <table className="device-table">
                <thead><tr><th>Device</th><th>IP address</th><th>Location</th><th>Status</th><th><span className="visually-hidden">Actions</span></th></tr></thead>
                <tbody>
                  {isLoading && devices.length === 0 && <tr><td className="table-message" colSpan={5}><LoaderCircle className="is-spinning" aria-hidden="true" /> Loading inventory</td></tr>}
                  {!isLoading && filteredDevices.length === 0 && <tr><td className="table-message" colSpan={5}>{search ? 'No devices match your search.' : 'No devices registered yet. Add your first device to get started.'}</td></tr>}
                  {filteredDevices.map((device) => (
                    <tr key={device.device_id}>
                      <td><div className="device-cell"><span className="device-type-icon">{deviceIcon(device.device_type)}</span><span className="device-name-wrap"><strong>{device.name}</strong><small>{device.device_id} <span>·</span> {device.device_type}</small></span></div></td>
                      <td className="mono-cell">{device.ip_address}</td>
                      <td className="location-cell">{device.location ? <><MapPin aria-hidden="true" />{device.location}</> : <span className="muted">—</span>}</td>
                      <td><span className={`status-pill status-${device.status}`}><span />{device.status}</span></td>
                      <td className="action-cell">
                        <div className="row-actions">
                          <button className="row-action" type="button" onClick={() => handleEdit(device)} disabled={deletingDevice === device.device_id || health !== 'online'} aria-label={`Edit ${device.name}`} title="Edit device">
                            <Pencil aria-hidden="true" />
                          </button>
                          <button className="row-action" type="button" onClick={() => void handleStatusToggle(device)} disabled={updatingDevice === device.device_id || deletingDevice === device.device_id || health !== 'online'} aria-label={`Mark ${device.name} ${device.status === 'online' ? 'offline' : 'online'}`} title={`Mark ${device.status === 'online' ? 'offline' : 'online'}`}>
                            {updatingDevice === device.device_id ? <LoaderCircle className="is-spinning" aria-hidden="true" /> : device.status === 'online' ? <WifiOff aria-hidden="true" /> : <Wifi aria-hidden="true" />}
                          </button>
                          <button className="row-action row-delete" type="button" onClick={() => void handleDelete(device)} disabled={deletingDevice === device.device_id || updatingDevice === device.device_id || health !== 'online'} aria-label={`Delete ${device.name}`} title="Delete device">
                            {deletingDevice === device.device_id ? <LoaderCircle className="is-spinning" aria-hidden="true" /> : <Trash2 aria-hidden="true" />}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="table-footer"><span>{search ? `${filteredDevices.length} of ${devices.length} devices` : `${devices.length} devices total`}</span><span><ShieldCheck aria-hidden="true" /> Synced with NetPulse API</span></div>
          </section>

          <aside className="side-column">
            <section className="panel form-panel" aria-labelledby="register-heading">
              <div className="panel-heading form-heading">
                <div><p className="eyebrow">Fleet management</p><h2 id="register-heading">{editingDevice ? 'Edit device' : 'Register device'}</h2></div>
                <span className="add-icon">{editingDevice ? <Pencil aria-hidden="true" /> : <Plus aria-hidden="true" />}</span>
              </div>
              <form className="device-form" onSubmit={handleSubmit}>
                <label>Device name<input required maxLength={100} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="e.g. Core router" /></label>
                <div className="form-row">
                  {editingDevice ? <label>Device ID<input disabled value={form.device_id} /></label> : <label>Device ID<input required maxLength={100} value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} placeholder="RTR-101" /></label>}
                  <label>Type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
                </div>
                <label>IP address<input required inputMode="decimal" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="192.168.1.1" /></label>
                <label>Location <span className="optional-label">Optional</span><input maxLength={200} value={form.location ?? ''} onChange={(event) => setForm({ ...form, location: event.target.value })} placeholder="Building or room" /></label>
                <label>Status<select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceCreate['status'] })}><option value="online">Online</option><option value="offline">Offline</option></select></label>
                {formError && <p className="form-error" role="alert"><AlertTriangle aria-hidden="true" />{formError}</p>}
                {editingDevice && <button className="cancel-button" type="button" onClick={cancelEdit}>Cancel edit</button>}
                <button className="submit-button" type="submit" disabled={isSubmitting || health !== 'online'}>
                  {isSubmitting ? <LoaderCircle className="is-spinning" aria-hidden="true" /> : <Plus aria-hidden="true" />}
                  {isSubmitting ? 'Saving…' : editingDevice ? 'Save changes' : 'Add device'}
                </button>
                {health !== 'online' && <p className="form-hint">Connect to the API to register devices.</p>}
              </form>
            </section>

            <section className="panel alerts-panel" id="alerts">
              <div className="panel-heading alerts-heading"><div><p className="eyebrow">Activity</p><h2>Recent alerts</h2></div><span className="alerts-count">{alerts.length}</span></div>
              {alerts.length === 0 ? (
                <div className="empty-alerts"><span><Check aria-hidden="true" /></span><p>All quiet</p><small>No status transitions recorded.</small></div>
              ) : (
                <ul className="alert-list">
                  {alerts.slice(0, 4).map((alert) => <li key={`${alert.device_id}-${alert.timestamp}`}><span className="alert-marker"><AlertTriangle aria-hidden="true" /></span><span className="alert-copy"><strong>{alert.device_id}</strong><small>{alert.message}</small></span><time dateTime={alert.timestamp}>{formatAlertTime(alert.timestamp)}</time></li>)}
                </ul>
              )}
            </section>
          </aside>
        </div>
        <footer className="page-footer"><span>NetPulse <span className="footer-separator">/</span> Device API</span><span>Monitoring infrastructure, one signal at a time.</span></footer>
      </main>
    </div>
  )
}

export default DeviceDashboard