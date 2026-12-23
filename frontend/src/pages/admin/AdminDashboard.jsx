import React, { useEffect, useMemo, useState } from 'react';
import {
    Alert,
    Badge,
    Button,
    Form,
    Spinner,
    Table,
    Tabs,
    Tab,
} from 'react-bootstrap';
import api, { getPageCount, getResults } from '../../api';
import PaginationControls from '../../components/PaginationControls';

const metricCards = [
    { key: 'total_students', label: 'Students', note: 'Student profiles' },
    { key: 'total_companies', label: 'Employers', note: 'Registered organizations' },
    { key: 'total_jobs', label: 'Opportunities', note: 'Roles listed' },
    { key: 'applications_to_review', label: 'New applications', note: 'Waiting for first review' },
    { key: 'total_placements', label: 'Placements', note: 'Recorded outcomes' },
    { key: 'placement_rate', label: 'Placement rate', note: 'Of registered students', suffix: '%' },
];

const sections = {
    users: { endpoint: 'admin/users/', label: 'Users' },
    jobs: { endpoint: 'admin/jobs/', label: 'Jobs' },
    placements: { endpoint: 'admin/placements/', label: 'Placements' },
};

const AdminDashboard = () => {
    const [stats, setStats] = useState(null);
    const [activeTab, setActiveTab] = useState('analytics');
    const [rows, setRows] = useState([]);
    const [eligibleApplications, setEligibleApplications] = useState([]);
    const [selectedApplication, setSelectedApplication] = useState('');
    const [packageOffered, setPackageOffered] = useState('');
    const [editedPackages, setEditedPackages] = useState({});
    const [search, setSearch] = useState('');
    const [page, setPage] = useState(1);
    const [pageCount, setPageCount] = useState(1);
    const [loading, setLoading] = useState(true);
    const [savingId, setSavingId] = useState(null);
    const [error, setError] = useState('');
    const [notice, setNotice] = useState('');

    useEffect(() => {
        let mounted = true;
        api.get('admin/dashboard/')
            .then((response) => {
                if (mounted) setStats(response.data);
            })
            .catch(() => {
                if (mounted) setError('Analytics could not be loaded. Confirm administrator access and try again.');
            })
            .finally(() => {
                if (mounted) setLoading(false);
            });
        return () => {
            mounted = false;
        };
    }, []);

    useEffect(() => {
        if (!sections[activeTab]) {
            setRows([]);
            setPageCount(1);
            return undefined;
        }
        let mounted = true;
        setLoading(true);
        setError('');
        const section = sections[activeTab];
        api.get(section.endpoint, {
            params: { page, search: search.trim() || undefined },
        })
            .then((response) => {
                if (!mounted) return;
                setRows(getResults(response.data));
                setPageCount(getPageCount(response.data));
            })
            .catch(() => {
                if (mounted) setError(`${section.label} could not be loaded. Please try again.`);
            })
            .finally(() => {
                if (mounted) setLoading(false);
            });
        return () => {
            mounted = false;
        };
    }, [activeTab, page, search]);

    useEffect(() => {
        if (activeTab !== 'placements') return undefined;
        let mounted = true;
        api.get('admin/placements/eligible/', { params: { page_size: 100 } })
            .then((response) => {
                if (!mounted) return;
                const eligible = getResults(response.data);
                setEligibleApplications(eligible);
                setSelectedApplication((current) => (
                    eligible.some((item) => String(item.id) === current)
                        ? current
                        : String(eligible[0]?.id || '')
                ));
            })
            .catch(() => {
                if (mounted) setError('Eligible selected applicants could not be loaded.');
            });
        return () => {
            mounted = false;
        };
    }, [activeTab, rows]);

    const statusEntries = useMemo(
        () => Object.entries(stats?.application_statuses || {}),
        [stats],
    );

    const handleTabChange = (nextTab) => {
        setActiveTab(nextTab);
        setPage(1);
        setSearch('');
        setError('');
        setNotice('');
    };

    const handleModeration = async (item, kind) => {
        const isUser = kind === 'user';
        const endpoint = isUser
            ? `admin/users/${item.id}/status/`
            : `admin/jobs/${item.id}/status/`;
        setSavingId(`${kind}-${item.id}`);
        setError('');
        setNotice('');
        try {
            const isActive = !item.is_active;
            await api.patch(endpoint, { is_active: isActive });
            setRows((current) => current.map((row) => (
                row.id === item.id ? { ...row, is_active: isActive } : row
            )));
            setNotice(isActive
                ? `${isUser ? 'Account' : 'Listing'} reactivated.`
                : `${isUser ? 'Account' : 'Listing'} suspended. Existing records were retained.`);
        } catch (requestError) {
            const detail = requestError.response?.data?.is_active?.[0]
                || 'The moderation change could not be saved.';
            setError(detail);
        } finally {
            setSavingId(null);
        }
    };

    const refreshPlacementData = async () => {
        const [placementsResponse, eligibleResponse, dashboardResponse] = await Promise.all([
            api.get('admin/placements/', { params: { page, search: search.trim() || undefined } }),
            api.get('admin/placements/eligible/', { params: { page_size: 100 } }),
            api.get('admin/dashboard/'),
        ]);
        setRows(getResults(placementsResponse.data));
        setPageCount(getPageCount(placementsResponse.data));
        setEligibleApplications(getResults(eligibleResponse.data));
        setStats(dashboardResponse.data);
    };

    const createPlacement = async (event) => {
        event.preventDefault();
        const eligible = eligibleApplications.find(
            (item) => String(item.id) === selectedApplication,
        );
        if (!eligible || !packageOffered.trim()) {
            setError('Choose a selected applicant and enter the offered package.');
            return;
        }
        setSavingId('new-placement');
        setError('');
        setNotice('');
        try {
            await api.post('admin/placements/', {
                student: eligible.student,
                job: eligible.job,
                package_offered: packageOffered.trim(),
            });
            await refreshPlacementData();
            setPackageOffered('');
            setNotice('Placement outcome recorded. The student has been notified.');
        } catch (requestError) {
            const detail = requestError.response?.data?.detail
                || requestError.response?.data?.non_field_errors?.[0]
                || 'The placement could not be saved.';
            setError(typeof detail === 'string' ? detail : 'The placement could not be saved.');
        } finally {
            setSavingId(null);
        }
    };

    const updatePackage = async (placement) => {
        const packageValue = (editedPackages[placement.id] ?? placement.package_offered).trim();
        if (!packageValue) {
            setError('Package details cannot be empty.');
            return;
        }
        setSavingId(`placement-${placement.id}`);
        setError('');
        setNotice('');
        try {
            await api.patch(`admin/placements/${placement.id}/`, {
                package_offered: packageValue,
            });
            setRows((current) => current.map((row) => (
                row.id === placement.id ? { ...row, package_offered: packageValue } : row
            )));
            setNotice('Placement details updated.');
        } catch {
            setError('Placement details could not be updated.');
        } finally {
            setSavingId(null);
        }
    };

    const exportPlacements = async () => {
        setError('');
        try {
            const response = await api.get('admin/placements/export/', {
                responseType: 'blob',
            });
            const downloadUrl = URL.createObjectURL(response.data);
            const link = document.createElement('a');
            link.href = downloadUrl;
            link.download = 'placement-outcomes.csv';
            link.click();
            setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
        } catch {
            setError('The placement report could not be exported.');
        }
    };

    if (loading && !stats) {
        return <div className="loading-state"><Spinner animation="border" size="sm" /> Preparing placement overview…</div>;
    }

    return (
        <div>
            <header className="page-heading">
                <div className="eyebrow">Placement administration</div>
                <h1>Campus outcomes at a glance</h1>
                <p>Manage accounts, review employer listings, and record successful outcomes.</p>
            </header>
            {error && <Alert variant="danger" role="alert">{error}</Alert>}
            {notice && <Alert variant="success" role="status">{notice}</Alert>}
            <div className="row g-3 mb-4">
                {metricCards.map((metric) => (
                    <div className="col-6 col-lg-4" key={metric.key}>
                        <article className="stat-card h-100">
                            <div className="stat-label">{metric.label}</div>
                            <div className="stat-value">
                                {stats?.[metric.key] ?? 0}{metric.suffix || ''}
                            </div>
                            <div className="text-secondary small mt-1">{metric.note}</div>
                        </article>
                    </div>
                ))}
            </div>

            <Tabs activeKey={activeTab} onSelect={handleTabChange} className="mb-3">
                <Tab eventKey="analytics" title="Analytics">
                    <section className="app-card">
                        <div className="eyebrow">Application pipeline</div>
                        <h2 className="h5 fw-bold">Progress by status</h2>
                        <div className="d-flex flex-wrap gap-2 mt-3">
                            {statusEntries.map(([status, count]) => (
                                <Badge bg="light" text="dark" className="border p-2" key={status}>
                                    {status.replaceAll('_', ' ')}: {count}
                                </Badge>
                            ))}
                        </div>
                        <p className="text-secondary small mt-3 mb-0">
                            {stats?.active_jobs ?? 0} roles are currently accepting applications.
                        </p>
                    </section>
                </Tab>
                <Tab eventKey="users" title="Users">
                    <div className="app-card">
                        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                            <div>
                                <h2 className="h5 fw-bold mb-1">Account moderation</h2>
                                <p className="text-secondary small mb-0">Suspend or restore access without deleting user records.</p>
                            </div>
                            <Form.Control
                                aria-label="Search users"
                                placeholder="Search name, username, email…"
                                value={search}
                                onChange={(event) => { setSearch(event.target.value); setPage(1); }}
                                style={{ maxWidth: 340 }}
                            />
                        </div>
                        {loading ? <Spinner animation="border" size="sm" /> : (
                            <div className="table-responsive">
                                <Table hover align="middle">
                                    <thead><tr><th>Account</th><th>Role</th><th>Organization / major</th><th>Status</th><th /></tr></thead>
                                    <tbody>
                                        {rows.map((user) => (
                                            <tr key={user.id}>
                                                <td><strong>{user.display_name}</strong><div className="small text-secondary">@{user.username} · {user.email || 'No email'}</div></td>
                                                <td className="text-capitalize">{user.role}</td>
                                                <td>{user.organization || '—'}</td>
                                                <td><Badge bg={user.is_active ? 'success' : 'secondary'}>{user.is_active ? 'Active' : 'Suspended'}</Badge></td>
                                                <td className="text-end">
                                                    <Button
                                                        size="sm"
                                                        variant={user.is_active ? 'outline-danger' : 'outline-success'}
                                                        disabled={user.is_superuser || savingId === `user-${user.id}`}
                                                        onClick={() => handleModeration(user, 'user')}
                                                    >
                                                        {savingId === `user-${user.id}` ? <Spinner size="sm" /> : user.is_active ? 'Suspend' : 'Restore'}
                                                    </Button>
                                                </td>
                                            </tr>
                                        ))}
                                        {!rows.length && <tr><td colSpan="5" className="text-center text-secondary py-4">No accounts found.</td></tr>}
                                    </tbody>
                                </Table>
                            </div>
                        )}
                        <PaginationControls page={page} pageCount={pageCount} onChange={setPage} label="User" />
                    </div>
                </Tab>
                <Tab eventKey="jobs" title="Job listings">
                    <div className="app-card">
                        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                            <div>
                                <h2 className="h5 fw-bold mb-1">Listing moderation</h2>
                                <p className="text-secondary small mb-0">Pause or restore listings while keeping applications intact.</p>
                            </div>
                            <Form.Control
                                aria-label="Search job listings"
                                placeholder="Search role, company, location…"
                                value={search}
                                onChange={(event) => { setSearch(event.target.value); setPage(1); }}
                                style={{ maxWidth: 340 }}
                            />
                        </div>
                        {loading ? <Spinner animation="border" size="sm" /> : (
                            <div className="table-responsive">
                                <Table hover align="middle">
                                    <thead><tr><th>Role</th><th>Employer</th><th>Location</th><th>Applicants</th><th>Status</th><th /></tr></thead>
                                    <tbody>
                                        {rows.map((job) => (
                                            <tr key={job.id}>
                                                <td><strong>{job.title}</strong></td>
                                                <td>{job.company_name}</td>
                                                <td>{job.location}</td>
                                                <td>{job.application_count}</td>
                                                <td><Badge bg={job.is_active ? 'success' : 'secondary'}>{job.is_active ? 'Active' : 'Paused'}</Badge></td>
                                                <td className="text-end">
                                                    <Button
                                                        size="sm"
                                                        variant={job.is_active ? 'outline-danger' : 'outline-success'}
                                                        disabled={savingId === `job-${job.id}`}
                                                        onClick={() => handleModeration(job, 'job')}
                                                    >
                                                        {savingId === `job-${job.id}` ? <Spinner size="sm" /> : job.is_active ? 'Pause' : 'Restore'}
                                                    </Button>
                                                </td>
                                            </tr>
                                        ))}
                                        {!rows.length && <tr><td colSpan="6" className="text-center text-secondary py-4">No listings found.</td></tr>}
                                    </tbody>
                                </Table>
                            </div>
                        )}
                        <PaginationControls page={page} pageCount={pageCount} onChange={setPage} label="Job listing" />
                    </div>
                </Tab>
                <Tab eventKey="placements" title="Placements">
                    <div className="app-card">
                        <div className="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-3">
                            <div>
                                <h2 className="h5 fw-bold mb-1">Placement outcomes</h2>
                                <p className="text-secondary small mb-0">Only selected applicants are eligible for a placement record.</p>
                            </div>
                            <Button variant="outline-primary" onClick={exportPlacements}>Export CSV</Button>
                        </div>
                        <Form onSubmit={createPlacement} className="row g-2 align-items-end mb-4">
                            <div className="col-lg-7">
                                <Form.Label htmlFor="eligible-application">Selected applicant</Form.Label>
                                <Form.Select
                                    id="eligible-application"
                                    value={selectedApplication}
                                    onChange={(event) => setSelectedApplication(event.target.value)}
                                    disabled={!eligibleApplications.length}
                                >
                                    {!eligibleApplications.length && <option value="">No eligible selected applicants</option>}
                                    {eligibleApplications.map((item) => (
                                        <option key={item.id} value={item.id}>
                                            {item.student_name} (@{item.student_username}) · {item.job_title} at {item.company_name}
                                        </option>
                                    ))}
                                </Form.Select>
                            </div>
                            <div className="col-lg-3">
                                <Form.Label htmlFor="package-offered">Package offered</Form.Label>
                                <Form.Control
                                    id="package-offered"
                                    value={packageOffered}
                                    onChange={(event) => setPackageOffered(event.target.value)}
                                    placeholder="e.g. 9 LPA"
                                    maxLength={100}
                                    required
                                />
                            </div>
                            <div className="col-lg-2 d-grid">
                                <Button type="submit" disabled={!eligibleApplications.length || savingId === 'new-placement'}>
                                    {savingId === 'new-placement' ? <Spinner size="sm" /> : 'Record outcome'}
                                </Button>
                            </div>
                        </Form>
                        <div className="d-flex justify-content-between align-items-center gap-2 mb-3">
                            <h3 className="h6 fw-bold mb-0">Recorded placements</h3>
                            <Form.Control
                                aria-label="Search placements"
                                placeholder="Search student, role, employer…"
                                value={search}
                                onChange={(event) => { setSearch(event.target.value); setPage(1); }}
                                style={{ maxWidth: 340 }}
                            />
                        </div>
                        {loading ? <Spinner animation="border" size="sm" /> : (
                            <div className="table-responsive">
                                <Table hover align="middle">
                                    <thead><tr><th>Student</th><th>Role / employer</th><th>Package</th><th /></tr></thead>
                                    <tbody>
                                        {rows.map((placement) => (
                                            <tr key={placement.id}>
                                                <td><strong>{placement.student_name}</strong><div className="small text-secondary">@{placement.student_username}</div></td>
                                                <td>{placement.job_title}<div className="small text-secondary">{placement.company_name}</div></td>
                                                <td>
                                                    <Form.Control
                                                        aria-label={`Package for ${placement.student_name}`}
                                                        value={editedPackages[placement.id] ?? placement.package_offered}
                                                        onChange={(event) => setEditedPackages((current) => ({ ...current, [placement.id]: event.target.value }))}
                                                    />
                                                </td>
                                                <td className="text-end">
                                                    <Button size="sm" variant="outline-primary" disabled={savingId === `placement-${placement.id}`} onClick={() => updatePackage(placement)}>
                                                        {savingId === `placement-${placement.id}` ? <Spinner size="sm" /> : 'Save'}
                                                    </Button>
                                                </td>
                                            </tr>
                                        ))}
                                        {!rows.length && <tr><td colSpan="4" className="text-center text-secondary py-4">No placement outcomes recorded yet.</td></tr>}
                                    </tbody>
                                </Table>
                            </div>
                        )}
                        <PaginationControls page={page} pageCount={pageCount} onChange={setPage} label="Placement" />
                    </div>
                </Tab>
            </Tabs>
        </div>
    );
};

export default AdminDashboard;
