import React, { useEffect, useState } from 'react';
import { Alert, Badge, Form, Spinner } from 'react-bootstrap';
import api, { getPageCount, getResults } from '../../api';
import PaginationControls from '../../components/PaginationControls';

const MyApplications = () => {
    const [applications, setApplications] = useState([]);
    const [page, setPage] = useState(1);
    const [pageCount, setPageCount] = useState(1);
    const [search, setSearch] = useState('');
    const [statusFilter, setStatusFilter] = useState('');
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    useEffect(() => {
        let mounted = true;
        api.get('student/applications/', {
            params: {
                page,
                search: search.trim() || undefined,
                status: statusFilter || undefined,
            },
        })
            .then((response) => {
                if (!mounted) return;
                setApplications(getResults(response.data));
                setPageCount(getPageCount(response.data));
                setError('');
            })
            .catch(() => {
                if (mounted) setError('We couldn’t load your application history. Please refresh and try again.');
            })
            .finally(() => {
                if (mounted) setLoading(false);
            });
        return () => {
            mounted = false;
        };
    }, [page, search, statusFilter]);

    if (loading) return <div className="loading-state"><Spinner animation="border" size="sm" /> Loading your applications…</div>;

    return (
        <div>
            <header className="page-heading">
                <div className="eyebrow">Your next steps</div>
                <h1>My applications</h1>
                <p>Keep track of the opportunities you’ve applied for.</p>
            </header>
            <div className="row g-2 mb-3">
                <div className="col-md-8">
                    <Form.Control
                        aria-label="Search applications"
                        placeholder="Search role or company"
                        value={search}
                        onChange={(event) => { setLoading(true); setSearch(event.target.value); setPage(1); }}
                    />
                </div>
                <div className="col-md-4">
                    <Form.Select
                        aria-label="Filter by application status"
                        value={statusFilter}
                        onChange={(event) => { setLoading(true); setStatusFilter(event.target.value); setPage(1); }}
                    >
                        <option value="">All statuses</option>
                        <option value="applied">Applied</option>
                        <option value="shortlisted">Shortlisted</option>
                        <option value="interview_scheduled">Interview scheduled</option>
                        <option value="selected">Selected</option>
                        <option value="rejected">Rejected</option>
                    </Form.Select>
                </div>
            </div>
            {error && <Alert variant="danger" role="alert">{error}</Alert>}
            {!error && applications.length === 0 && <div className="empty-state">Your applications will show up here once you apply to a role.</div>}
            <div className="d-grid gap-3">
                {applications.map((application) => {
                    const job = application.job_details;
                    const color = application.status === 'rejected' ? 'danger'
                        : application.status === 'selected' ? 'success'
                            : application.status === 'applied' ? 'primary' : 'info';
                    return (
                        <article className="app-card" key={application.id}>
                            <div className="d-flex flex-wrap justify-content-between align-items-start gap-3">
                                <div>
                                    <div className="eyebrow">{job?.company_name || 'Campus employer'}</div>
                                    <h2 className="h5 fw-bold mb-1">{job?.title || 'Opportunity'}</h2>
                                    <div className="text-secondary small">{job?.location}</div>
                                </div>
                                <Badge bg={color}>{application.status.replaceAll('_', ' ')}</Badge>
                            </div>
                            <div className="text-secondary small mt-3">
                                Submitted {new Date(application.applied_on).toLocaleDateString()}
                            </div>
                            {!!application.interviews?.length && (
                                <div className="mt-3 pt-3 border-top">
                                    <h3 className="h6 fw-bold">Interview details</h3>
                                    {application.interviews.map((interview) => (
                                        <div className="small mb-2" key={interview.id}>
                                            <strong>{new Date(interview.scheduled_at).toLocaleString()}</strong>
                                            {' · '}{interview.status.replaceAll('_', ' ')}
                                            {interview.location && ` · ${interview.location}`}
                                            {interview.meeting_url && (
                                                <div><a href={interview.meeting_url} target="_blank" rel="noreferrer">Join interview</a></div>
                                            )}
                                            {interview.notes && <div className="text-secondary">{interview.notes}</div>}
                                        </div>
                                    ))}
                                </div>
                            )}
                            {!!application.status_history?.length && (
                                <details className="mt-3 pt-3 border-top">
                                    <summary className="fw-semibold small">View status history</summary>
                                    <ol className="small text-secondary mt-2 mb-0">
                                        {application.status_history.map((event) => (
                                            <li className="mb-1" key={event.id}>
                                                {event.new_status.replaceAll('_', ' ')} · {new Date(event.created_at).toLocaleString()}
                                                {event.note && ` — ${event.note}`}
                                            </li>
                                        ))}
                                    </ol>
                                </details>
                            )}
                        </article>
                    );
                })}
            </div>
            <PaginationControls
                page={page}
                pageCount={pageCount}
                onChange={(nextPage) => { setLoading(true); setPage(nextPage); }}
                label="Application"
            />
        </div>
    );
};

export default MyApplications;
