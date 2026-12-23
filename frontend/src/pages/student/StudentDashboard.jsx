import React, { useEffect, useRef, useState } from 'react';
import { Alert, Button, Card, Form, Spinner } from 'react-bootstrap';
import api from '../../api';
import ResumeAccessButton from '../../components/ResumeAccessButton';

const StudentDashboard = () => {
    const uploadFormRef = useRef(null);
    const [profile, setProfile] = useState(null);
    const [resumeFile, setResumeFile] = useState(null);
    const [message, setMessage] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);

    useEffect(() => {
        let mounted = true;
        api.get('student/profile/')
            .then((response) => {
                if (mounted) setProfile(response.data);
            })
            .catch(() => {
                if (mounted) setError('We couldn’t load your profile. Please refresh and try again.');
            })
            .finally(() => {
                if (mounted) setLoading(false);
            });
        return () => {
            mounted = false;
        };
    }, []);

    const handleUpload = async (event) => {
        event.preventDefault();
        if (!resumeFile) return;

        setMessage('');
        setError('');
        setUploading(true);
        const formData = new FormData();
        formData.append('resume', resumeFile);
        try {
            const response = await api.patch('student/profile/', formData);
            setProfile(response.data);
            setResumeFile(null);
            uploadFormRef.current?.reset();
            setMessage('Your resume was uploaded and your profile has been updated.');
        } catch (uploadError) {
            const responseData = uploadError.response?.data;
            setError(responseData ? Object.values(responseData).flat().join(' ') : 'Resume upload failed. Please try again.');
        } finally {
            setUploading(false);
        }
    };

    if (loading) return <div className="loading-state"><Spinner animation="border" size="sm" /> Loading your profile…</div>;
    if (!profile) return <Alert variant="danger">{error || 'Your profile could not be loaded.'}</Alert>;

    return (
        <div>
            <header className="page-heading">
                <div className="eyebrow">Student workspace</div>
                <h1>Good to see you, {profile.first_name}</h1>
                <p>Keep your profile current and discover roles that fit your direction.</p>
            </header>
            {message && <Alert variant="success" role="status">{message}</Alert>}
            {error && <Alert variant="danger" role="alert">{error}</Alert>}

            <div className="row g-3">
                <div className="col-lg-7">
                    <Card className="app-card h-100">
                        <Card.Body className="p-0">
                            <div className="d-flex justify-content-between align-items-start">
                                <div>
                                    <div className="eyebrow">Your profile</div>
                                    <h2 className="h4 fw-bold">{profile.first_name} {profile.last_name}</h2>
                                </div>
                                <span className="stat-accent">{profile.degree || 'Student'}</span>
                            </div>
                            <hr className="my-4" />
                            <div className="row g-3">
                                <div className="col-sm-6">
                                    <div className="stat-label">Area of study</div>
                                    <div className="fw-semibold mt-1">{profile.major || 'Add your major'}</div>
                                </div>
                                <div className="col-sm-6">
                                    <div className="stat-label">Graduation year</div>
                                    <div className="fw-semibold mt-1">{profile.graduation_year || 'Not added'}</div>
                                </div>
                                <div className="col-sm-6">
                                    <div className="stat-label">GPA</div>
                                    <div className="fw-semibold mt-1">{profile.gpa || 'Not added'}</div>
                                </div>
                                <div className="col-sm-6">
                                    <div className="stat-label">Resume</div>
                                    {profile.resume ? <div className="mt-2"><ResumeAccessButton url={profile.resume} /></div> : <div className="fw-semibold mt-1">Not uploaded</div>}
                                </div>
                            </div>
                            <div className="mt-4">
                                <div className="stat-label mb-2">Skills</div>
                                {profile.skills ? profile.skills.split(',').map((skill) => <span className="skill-chip" key={skill}>{skill.trim()}</span>) : <span className="text-secondary">Upload a resume to add your skills.</span>}
                            </div>
                        </Card.Body>
                    </Card>
                </div>
                <div className="col-lg-5">
                    <Card className="app-card h-100">
                        <Card.Body className="p-0">
                            <div className="eyebrow">Profile strength</div>
                            <h2 className="h5 fw-bold">Put your experience forward</h2>
                            <p className="text-secondary">A current resume helps recruiters understand your strengths and improves job recommendations.</p>
                            <Form ref={uploadFormRef} onSubmit={handleUpload}>
                                <Form.Group className="mb-3">
                                    <Form.Label>Resume file</Form.Label>
                                    <Form.Control type="file" accept=".pdf,application/pdf" onChange={(event) => setResumeFile(event.target.files?.[0] || null)} />
                                    <Form.Text className="text-muted">PDF only · maximum 5 MB</Form.Text>
                                </Form.Group>
                                <Button type="submit" variant="success" disabled={!resumeFile || uploading}>
                                    {uploading ? <><Spinner size="sm" className="me-2" />Uploading…</> : profile.resume ? 'Replace resume' : 'Upload resume'}
                                </Button>
                            </Form>
                        </Card.Body>
                    </Card>
                </div>
            </div>
        </div>
    );
};

export default StudentDashboard;
