import React, { useState, useEffect } from 'react';
import { Alert, Card, Badge, Button, Form, Spinner } from 'react-bootstrap';
import { useParams, Link } from 'react-router-dom';
import api, { getPageCount, getResults } from '../../api';
import ResumeAccessButton from '../../components/ResumeAccessButton';
import PaginationControls from '../../components/PaginationControls';

const getMinimumInterviewTime = () => {
    const date = new Date(Date.now() + 60 * 60 * 1000);
    date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
    return date.toISOString().slice(0, 16);
};

const JobApplications = () => {
    const { id } = useParams();
    const [applications, setApplications] = useState([]);
    const [recommendations, setRecommendations] = useState([]);
    const [job, setJob] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [notice, setNotice] = useState('');
    const [updatingId, setUpdatingId] = useState(null);
    const [updatingInterviewId, setUpdatingInterviewId] = useState(null);
    const [scheduleId, setScheduleId] = useState(null);
    const [interviewTime, setInterviewTime] = useState(getMinimumInterviewTime);
    const [interviewLocation, setInterviewLocation] = useState('Online');
    const [meetingUrl, setMeetingUrl] = useState('');
    const [search, setSearch] = useState('');
    const [statusFilter, setStatusFilter] = useState('');
    const [page, setPage] = useState(1);
    const [pageCount, setPageCount] = useState(1);
    const [totalApplications, setTotalApplications] = useState(0);
    const [refreshVersion, setRefreshVersion] = useState(0);

    useEffect(() => {
        let mounted = true;
        const fetchData = async () => {
            try {
                const [jobResponse, applicationsResponse, recommendationsResponse] = await Promise.all([
                    api.get(`recruiter/jobs/${id}/`),
                    api.get(`recruiter/jobs/${id}/applications/`, {
                        params: {
                            page,
                            search: search.trim() || undefined,
                            status: statusFilter || undefined,
                        },
                    }),
                    api.get(`recruiter/jobs/${id}/recommendations/`),
                ]);
                if (!mounted) return;
                setJob(jobResponse.data);
                setApplications(getResults(applicationsResponse.data));
                setPageCount(getPageCount(applicationsResponse.data));
                setTotalApplications(Array.isArray(applicationsResponse.data)
                    ? applicationsResponse.data.length
                    : applicationsResponse.data.count);
                setRecommendations(getResults(recommendationsResponse.data));
            } catch {
                if (mounted) setError('We couldn’t load this role’s candidates. Confirm that you own this listing and try again.');
            } finally {
                if (mounted) setLoading(false);
            }
        };
        fetchData();
        return () => {
            mounted = false;
        };
    }, [id, page, search, statusFilter, refreshVersion]);

    const handleUpdateStatus = async (appId, newStatus) => {
        setError('');
        setNotice('');
        setUpdatingId(appId);
        try {
            await api.patch(`recruiter/applications/${appId}/status/`, { status: newStatus });
            setNotice('Candidate status updated.');
            setRefreshVersion((current) => current + 1);
        } catch {
            setError('We couldn’t update this application. Please try again.');
        } finally {
            setUpdatingId(null);
        }
    };

    const handleScheduleInterview = async (event, appId) => {
        event.preventDefault();
        setError('');
        setNotice('');
        setUpdatingId(appId);
        try {
            await api.post(`applications/${appId}/interviews/`, {
                scheduled_at: new Date(interviewTime).toISOString(),
                duration_minutes: 30,
                location: interviewLocation,
                meeting_url: meetingUrl,
            });
            setScheduleId(null);
            setNotice('Interview scheduled. The student has been notified.');
            setRefreshVersion((current) => current + 1);
        } catch (requestError) {
            const detail = requestError.response?.data?.scheduled_at?.[0]
                || requestError.response?.data?.detail
                || 'The interview could not be scheduled. Check the time and try again.';
            setError(typeof detail === 'string' ? detail : 'The interview could not be scheduled.');
        } finally {
            setUpdatingId(null);
        }
    };

    const handleInterviewStatus = async (interviewId, status) => {
        setError('');
        setUpdatingInterviewId(interviewId);
        try {
            await api.patch(`recruiter/interviews/${interviewId}/status/`, { status });
            setNotice('Interview status updated. The student has been notified.');
            setRefreshVersion((current) => current + 1);
        } catch {
            setError('Interview status could not be updated.');
        } finally {
            setUpdatingInterviewId(null);
        }
    };

    if (loading) return <div className="loading-state"><Spinner animation="border" size="sm" /> Loading candidate activity…</div>;
    if (!job) return <Alert variant="danger">{error || 'This role could not be found.'}</Alert>;

    const recommendedStudentIds = recommendations.map(r => r.id);

    return (
        <div>
            <header className="page-heading">
                <div className="eyebrow">{job.company_name}</div>
                <h1>{job.title}</h1>
                <p>{job.location} · {totalApplications} candidate{totalApplications === 1 ? '' : 's'} · {job.required_skills}</p>
            </header>
            <Link to="/recruiter/dashboard" className="quiet-link d-inline-block mb-3">← Back to recruiter workspace</Link>
            {notice && <Alert variant="success" role="status">{notice}</Alert>}
            {error && <Alert variant="danger" role="alert">{error}</Alert>}
            <div className="row">
                <div className="col-md-7">
                    <h2 className="h5 fw-bold mb-3">Applicants</h2>
                    <div className="row g-2 mb-3">
                        <div className="col-md-7">
                            <Form.Control
                                aria-label="Search applicants"
                                placeholder="Search name or major"
                                value={search}
                                onChange={(event) => { setSearch(event.target.value); setPage(1); }}
                            />
                        </div>
                        <div className="col-md-5">
                            <Form.Select
                                aria-label="Filter applicants by status"
                                value={statusFilter}
                                onChange={(event) => { setStatusFilter(event.target.value); setPage(1); }}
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
                    {applications.length === 0 && <div className="empty-state">No applications yet. Candidates will appear here when they apply.</div>}
                    {applications.map(app => {
                        const isRecommended = recommendedStudentIds.includes(app.student);
                        return (
                            <Card key={app.id} className="app-card mb-3">
                                <Card.Body className="p-0">
                                    <div className="d-flex justify-content-between">
                                        <Card.Title>
                                            {app.student_details ? `${app.student_details.first_name} ${app.student_details.last_name}` : `Applicant ID: ${app.student}`}
                                            {isRecommended && <Badge bg="success" className="ms-2">Skill match</Badge>}
                                        </Card.Title>
                                        <Badge bg={app.status === 'applied' ? 'warning' : app.status === 'rejected' ? 'danger' : 'success'}>
                                            {app.status.replaceAll('_', ' ')}
                                        </Badge>
                                    </div>
                                    <div className="small text-secondary mb-3">Applied {new Date(app.applied_on).toLocaleDateString()}</div>
                                    {app.student_details && (
                                        <div className="mb-2">
                                            <p className="mb-1 small"><strong>Major:</strong> {app.student_details.major} · <strong>GPA:</strong> {app.student_details.gpa || 'Not provided'}</p>
                                            <p className="mb-2 small"><strong>Skills:</strong> {app.student_details.skills || 'Not provided'}</p>
                                            {app.student_details.resume && (
                                                <ResumeAccessButton url={app.student_details.resume} />
                                            )}
                                        </div>
                                    )}
                                    <p className="small"><strong>Cover note:</strong> {app.cover_letter || 'No note provided'}</p>
                                    <Form.Select
                                        size="sm"
                                        className="mt-2"
                                        style={{ maxWidth: '280px' }}
                                        value={app.status}
                                        disabled={updatingId === app.id}
                                        onChange={(e) => handleUpdateStatus(app.id, e.target.value)}
                                    >
                                        <option value="applied">Applied</option>
                                        <option value="shortlisted">Shortlisted</option>
                                        <option value="interview_scheduled">Interview Scheduled</option>
                                        <option value="selected">Selected</option>
                                        <option value="rejected">Rejected</option>
                                    </Form.Select>
                                    {['applied', 'shortlisted', 'interview_scheduled'].includes(app.status) && (
                                        <div className="mt-3">
                                            {scheduleId === app.id ? (
                                                <Form onSubmit={(event) => handleScheduleInterview(event, app.id)} className="row g-2">
                                                    <div className="col-12">
                                                        <Form.Label htmlFor={`interview-time-${app.id}`}>Interview time</Form.Label>
                                                        <Form.Control
                                                            id={`interview-time-${app.id}`}
                                                            type="datetime-local"
                                                            min={getMinimumInterviewTime()}
                                                            value={interviewTime}
                                                            onChange={(event) => setInterviewTime(event.target.value)}
                                                            required
                                                        />
                                                    </div>
                                                    <div className="col-md-6">
                                                        <Form.Label htmlFor={`interview-location-${app.id}`}>Location</Form.Label>
                                                        <Form.Control
                                                            id={`interview-location-${app.id}`}
                                                            value={interviewLocation}
                                                            onChange={(event) => setInterviewLocation(event.target.value)}
                                                            maxLength={255}
                                                        />
                                                    </div>
                                                    <div className="col-md-6">
                                                        <Form.Label htmlFor={`interview-url-${app.id}`}>Meeting URL</Form.Label>
                                                        <Form.Control
                                                            id={`interview-url-${app.id}`}
                                                            type="url"
                                                            value={meetingUrl}
                                                            onChange={(event) => setMeetingUrl(event.target.value)}
                                                        />
                                                    </div>
                                                    <div className="col-12 d-flex gap-2">
                                                        <Button size="sm" type="submit" disabled={updatingId === app.id}>
                                                            {updatingId === app.id ? <Spinner size="sm" /> : 'Confirm schedule'}
                                                        </Button>
                                                        <Button size="sm" variant="outline-secondary" type="button" onClick={() => setScheduleId(null)}>Cancel</Button>
                                                    </div>
                                                </Form>
                                            ) : (
                                                <Button size="sm" variant="outline-primary" onClick={() => { setScheduleId(app.id); setInterviewTime(getMinimumInterviewTime()); }}>
                                                    Schedule interview
                                                </Button>
                                            )}
                                        </div>
                                    )}
                                    {!!app.interviews?.length && (
                                        <div className="mt-3 pt-3 border-top">
                                            <h3 className="h6 fw-bold">Interviews</h3>
                                            {app.interviews.map((interview) => (
                                                <div className="small mb-2" key={interview.id}>
                                                    <div><strong>{new Date(interview.scheduled_at).toLocaleString()}</strong>{interview.location && ` · ${interview.location}`}</div>
                                                    {interview.meeting_url && <div><a href={interview.meeting_url} target="_blank" rel="noreferrer">Open meeting link</a></div>}
                                                    {interview.notes && <div className="text-secondary">{interview.notes}</div>}
                                                    <Form.Select
                                                        className="mt-2"
                                                        size="sm"
                                                        aria-label={`Interview status for ${app.student_details?.first_name || 'applicant'}`}
                                                        style={{ maxWidth: 220 }}
                                                        value={interview.status}
                                                        disabled={updatingInterviewId === interview.id}
                                                        onChange={(event) => handleInterviewStatus(interview.id, event.target.value)}
                                                    >
                                                        <option value="scheduled">Scheduled</option>
                                                        <option value="completed">Completed</option>
                                                        <option value="cancelled">Cancelled</option>
                                                    </Form.Select>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                    {!!app.status_history?.length && (
                                        <details className="mt-3 pt-3 border-top">
                                            <summary className="small fw-semibold">Status history ({app.status_history.length})</summary>
                                            <ol className="small text-secondary mt-2 mb-0">
                                                {app.status_history.map((event) => (
                                                    <li key={event.id}>
                                                        {event.new_status.replaceAll('_', ' ')} · {new Date(event.created_at).toLocaleString()}
                                                        {event.note && ` — ${event.note}`}
                                                    </li>
                                                ))}
                                            </ol>
                                        </details>
                                    )}
                                </Card.Body>
                            </Card>
                        )
                    })}
                </div>
                <div className="col-md-5">
                    <h2 className="h5 fw-bold mb-1">More potential matches</h2>
                    <p className="text-secondary small">Based on skills shared in candidate profiles.</p>
                    {recommendations.length === 0 && <div className="empty-state">No skill matches yet. Recommendations improve as profiles are completed.</div>}
                    {recommendations.map(student => (
                        <Card key={student.id} className="app-card mb-2">
                            <Card.Body className="p-0">
                                <strong>{student.first_name} {student.last_name}</strong> - {student.major}
                                <p className="mb-1 small text-muted mt-1"><strong>Skills:</strong> {student.skills}</p>
                            </Card.Body>
                        </Card>
                    ))}
                </div>
                <PaginationControls page={page} pageCount={pageCount} onChange={setPage} label="Applicant" />
            </div>
        </div>
    );
};

export default JobApplications;
