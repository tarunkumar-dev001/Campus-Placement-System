import React, { useEffect, useMemo, useState } from 'react';
import { Alert, Badge, Button, Form, Spinner } from 'react-bootstrap';
import api, { getPageCount, getResults } from '../../api';
import PaginationControls from '../../components/PaginationControls';

const AvailableJobs = () => {
    const [jobs, setJobs] = useState([]);
    const [recommendedJobs, setRecommendedJobs] = useState([]);
    const [query, setQuery] = useState('');
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [notice, setNotice] = useState('');
    const [applyingTo, setApplyingTo] = useState(null);
    const [appliedIds, setAppliedIds] = useState([]);
    const [page, setPage] = useState(1);
    const [pageCount, setPageCount] = useState(1);
    const [totalJobs, setTotalJobs] = useState(0);

    useEffect(() => {
        let mounted = true;
        setLoading(true);
        setError('');
        api.get('student/jobs/', { params: { search: query.trim() || undefined, page } })
            .then((response) => {
                if (!mounted) return;
                setJobs(getResults(response.data));
                setPageCount(getPageCount(response.data));
                setTotalJobs(Array.isArray(response.data) ? response.data.length : response.data.count);
            })
            .catch(() => {
                if (mounted) setError('We couldn’t load job listings. Please try again in a moment.');
            })
            .finally(() => {
                if (mounted) setLoading(false);
            });
        return () => {
            mounted = false;
        };
    }, [query, page]);

    useEffect(() => {
        let mounted = true;
        api.get('student/jobs/recommended/')
            .then((response) => {
                if (mounted) setRecommendedJobs(getResults(response.data));
            })
            .catch(() => {
                if (mounted) setNotice('Job listings are available; recommendations will appear when your profile has skills.');
            });
        return () => {
            mounted = false;
        };
    }, []);

    const recommendedIds = useMemo(() => new Set(recommendedJobs.map((job) => job.id)), [recommendedJobs]);

    const handleApply = async (jobId) => {
        setApplyingTo(jobId);
        setNotice('');
        setError('');
        try {
            await api.post('student/jobs/apply/', { job: jobId });
            setAppliedIds((current) => [...current, jobId]);
            setNotice('Application submitted. You can follow its progress from your student workspace.');
        } catch (applicationError) {
            const detail = applicationError.response?.data?.job?.[0]
                || applicationError.response?.data?.non_field_errors?.[0]
                || 'We couldn’t submit your application. You may already have applied.';
            setError(detail);
        } finally {
            setApplyingTo(null);
        }
    };

    if (loading) return <div className="loading-state"><Spinner animation="border" size="sm" /> Finding current opportunities…</div>;

    return (
        <div>
            <header className="page-heading d-md-flex justify-content-between align-items-end gap-3">
                <div>
                    <div className="eyebrow">Explore opportunities</div>
                    <h1>Find your next role</h1>
                    <p>Browse active openings selected for early-career talent.</p>
                </div>
                <Form.Control className="mt-3 mt-md-0" style={{ maxWidth: '360px' }} aria-label="Search jobs" placeholder="Search role, company, skill…" value={query} onChange={(event) => { setQuery(event.target.value); setPage(1); }} />
            </header>
            {notice && <Alert variant="success" role="status">{notice}</Alert>}
            {error && <Alert variant="danger" role="alert">{error}</Alert>}
            {jobs.length === 0 && !error ? (
                <div className="empty-state">{totalJobs ? 'No roles match your search. Try another keyword.' : 'There are no active roles at the moment. Check back soon.'}</div>
            ) : (
                <div className="row g-3">
                    {jobs.map((job) => {
                        const recommended = recommendedIds.has(job.id);
                        const applied = appliedIds.includes(job.id);
                        return (
                            <div className="col-md-6" key={job.id}>
                                <article className="app-card job-card h-100">
                                    <div className="d-flex justify-content-between align-items-start gap-2">
                                        <div>
                                            <div className="eyebrow">{job.company_name || 'Campus employer'}</div>
                                            <h2 className="h5 fw-bold mb-1">{job.title}</h2>
                                        </div>
                                        {recommended && <Badge bg="success">Good match</Badge>}
                                    </div>
                                    <div className="text-secondary small mt-2">{job.location} · {job.experience_needed}</div>
                                    <p className="text-secondary mt-3 mb-3">{job.description}</p>
                                    <div className="mb-3">
                                        {(job.required_skills || '').split(',').map((skill) => skill.trim()).filter(Boolean).map((skill) => <span className="skill-chip" key={skill}>{skill}</span>)}
                                    </div>
                                    <div className="d-flex justify-content-between align-items-center gap-2 mt-auto">
                                        <span className="fw-semibold small">{job.salary_package || 'Compensation shared during hiring'}</span>
                                        <Button variant={applied ? 'outline-success' : 'primary'} disabled={applied || applyingTo === job.id} onClick={() => handleApply(job.id)}>
                                            {applyingTo === job.id ? <><Spinner size="sm" className="me-2" />Applying</> : applied ? 'Applied' : 'Apply'}
                                        </Button>
                                    </div>
                                </article>
                            </div>
                        );
                    })}
                </div>
            )}
            <PaginationControls page={page} pageCount={pageCount} onChange={setPage} label="Job listing" />
        </div>
    );
};

export default AvailableJobs;
