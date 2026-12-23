import React, { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner } from 'react-bootstrap';
import { Link, useLocation } from 'react-router-dom';
import api, { getResults } from '../../api';

const RecruiterDashboard = () => {
    const [company, setCompany] = useState(null);
    const [jobs, setJobs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [notice, setNotice] = useState('');
    const [updatingJobId, setUpdatingJobId] = useState(null);
    const location = useLocation();

    useEffect(() => {
        let mounted = true;
        const fetchData = async () => {
            try {
                const [companyResponse, jobsResponse] = await Promise.all([
                    api.get('recruiter/profile/'),
                    api.get('recruiter/jobs/', { params: { page_size: 100 } }),
                ]);
                if (mounted) {
                    setCompany(companyResponse.data);
                    setJobs(getResults(jobsResponse.data));
                }
            } catch {
                if (mounted) setError('We couldn’t load your recruiter workspace. Please refresh and try again.');
            } finally {
                if (mounted) setLoading(false);
            }
        };
        fetchData();
        return () => {
            mounted = false;
        };
    }, []);

    const totalApplications = jobs.reduce((total, job) => total + (job.application_count || 0), 0);
    const applicationsToReview = jobs.reduce((total, job) => total + (job.new_application_count || 0), 0);

    const handleToggleJob = async (job) => {
        setError('');
        setNotice('');
        setUpdatingJobId(job.id);
        try {
            const isActive = !job.is_active;
            await api.patch(`recruiter/jobs/${job.id}/`, { is_active: isActive });
            setJobs((current) => current.map((item) => item.id === job.id ? { ...item, is_active: isActive } : item));
            setNotice(isActive ? `${job.title} is open for applications.` : `${job.title} has been paused.`);
        } catch {
            setError(`We couldn’t update “${job.title}”. Please try again.`);
        } finally {
            setUpdatingJobId(null);
        }
    };

    if (loading) return <div className="loading-state"><Spinner animation="border" size="sm" /> Loading recruiter workspace…</div>;
    if (!company) return <Alert variant="danger">{error || 'Recruiter information is unavailable.'}</Alert>;

    return (
        <div>
            <header className="page-heading d-md-flex justify-content-between align-items-end gap-3">
                <div>
                    <div className="eyebrow">Recruiter workspace</div>
                    <h1>{company.name}</h1>
                    <p>Manage your opportunities and meet the people ready to grow with you.</p>
                </div>
                <Button as={Link} to="/recruiter/post-job" variant="success">+ Post a role</Button>
            </header>
            {(location.state?.notice || notice) && <Alert variant="success" dismissible onClose={() => setNotice('')}>{notice || location.state.notice}</Alert>}
            {error && <Alert variant="danger" role="alert">{error}</Alert>}
            <div className="row g-3 mb-4">
                {[
                    { label: 'Open roles', value: jobs.filter((job) => job.is_active).length, note: 'Accepting applications' },
                    { label: 'All listings', value: jobs.length, note: 'Roles posted by your company' },
                    { label: 'Applications', value: totalApplications, note: 'Across all your roles' },
                    { label: 'To review', value: applicationsToReview, note: 'Awaiting your first update' },
                ].map((metric) => (
                    <div className="col-6 col-xl-3" key={metric.label}>
                        <article className="stat-card">
                            <span className="stat-accent">{metric.label}</span>
                            <div className="stat-value">{metric.value}</div>
                            <div className="stat-label mt-1">{metric.note}</div>
                        </article>
                    </div>
                ))}
            </div>
            <Card className="app-card mb-4">
                <Card.Body className="p-0">
                    <div className="d-flex flex-wrap justify-content-between gap-3">
                        <div>
                            <div className="eyebrow">Company profile</div>
                            <h2 className="h5 fw-bold mb-1">{company.name}</h2>
                            <div className="text-secondary small">{company.location || 'Location not set'}</div>
                        </div>
                        {company.website && <a className="quiet-link" href={company.website} target="_blank" rel="noreferrer">Visit company website ↗</a>}
                    </div>
                    <p className="text-secondary mb-0 mt-3">{company.description || 'Add a short introduction to help candidates learn about your company.'}</p>
                </Card.Body>
            </Card>

            <div className="section-heading mt-4">
                <div>
                    <h2>Your opportunities</h2>
                    <p>Review applications and keep each role up to date.</p>
                </div>
            </div>
            {jobs.length === 0 ? (
                <div className="empty-state">Your first role is a great place to start. Post an opportunity to meet promising candidates.</div>
            ) : (
                <div className="row g-3">
                    {jobs.map((job) => (
                        <div className="col-md-6" key={job.id}>
                            <article className="app-card job-card h-100">
                                <div className="d-flex justify-content-between align-items-start gap-2">
                                    <h3 className="h5 fw-bold">{job.title}</h3>
                                    <Badge bg={job.is_active ? 'success' : 'secondary'}>{job.is_active ? 'Active' : 'Paused'}</Badge>
                                </div>
                                <p className="text-secondary small">{job.location} · {job.experience_needed}</p>
                                <p className="mb-3">{job.description}</p>
                                <div className="mb-3">{(job.required_skills || '').split(',').map((skill) => skill.trim()).filter(Boolean).map((skill) => <span className="skill-chip" key={skill}>{skill}</span>)}</div>
                                <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mt-auto pt-3 border-top">
                                    <div className="small text-secondary">
                                        <span className="fw-semibold text-dark">{job.application_count || 0}</span> applicant{job.application_count === 1 ? '' : 's'}
                                        <span className="d-block mt-1">Posted {new Date(job.posted_on).toLocaleDateString()}</span>
                                    </div>
                                    <div className="d-flex gap-2">
                                        <Button
                                            variant="outline-secondary"
                                            disabled={updatingJobId === job.id}
                                            onClick={() => handleToggleJob(job)}
                                        >
                                            {updatingJobId === job.id ? <Spinner size="sm" /> : job.is_active ? 'Pause' : 'Reopen'}
                                        </Button>
                                        <Button as={Link} to={`/recruiter/jobs/${job.id}/applications`} variant="outline-primary">
                                            Review candidates{job.new_application_count ? ` · ${job.new_application_count} new` : ''}
                                        </Button>
                                    </div>
                                </div>
                            </article>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
};

export default RecruiterDashboard;
