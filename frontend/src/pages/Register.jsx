import React, { useState } from 'react';
import { Alert, Button, Col, Form, Row, Spinner } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api';

const initialForm = {
    username: '',
    password: '',
    email: '',
    first_name: '',
    last_name: '',
    major: '',
    company_name: '',
};

const Register = () => {
    const [role, setRole] = useState('student');
    const [formData, setFormData] = useState(initialForm);
    const [message, setMessage] = useState('');
    const [success, setSuccess] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const navigate = useNavigate();

    const handleChange = (event) => {
        setFormData((current) => ({ ...current, [event.target.name]: event.target.value }));
    };

    const handleSubmit = async (event) => {
        event.preventDefault();
        setMessage('');
        setSubmitting(true);
        try {
            const endpoint = role === 'student' ? 'auth/register/student/' : 'auth/register/recruiter/';
            await api.post(endpoint, formData);
            setSuccess(true);
            setMessage('Your account is ready. Taking you to sign in…');
            window.setTimeout(() => navigate('/login'), 1200);
        } catch (error) {
            const responseData = error.response?.data;
            const details = responseData
                ? Object.values(responseData).flat().join(' ')
                : 'We couldn’t complete registration. Please check your connection and try again.';
            setSuccess(false);
            setMessage(details);
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <Row className="auth-layout g-0">
            <Col md={5} className="auth-aside d-flex flex-column justify-content-between">
                <div>
                    <div className="eyebrow">A good next step starts here</div>
                    <h2>Make room for what’s next.</h2>
                    <p className="mt-3">Create a profile to bring students and forward-thinking employers a little closer.</p>
                </div>
                <div className="small text-white-50 mt-5">Simple setup. Meaningful connections.</div>
            </Col>
            <Col md={7} className="auth-form-panel">
                <div className="mb-4">
                    <div className="eyebrow">Join the community</div>
                    <h1>Create an account</h1>
                    <p className="text-secondary mb-0">Choose how you’ll use CampusBridge.</p>
                </div>
                {message && <Alert variant={success ? 'success' : 'danger'} role="status">{message}</Alert>}
                <div className="d-flex gap-2 mb-4" role="group" aria-label="Account type">
                    <Button type="button" variant={role === 'student' ? 'primary' : 'outline-secondary'} onClick={() => setRole('student')}>I’m a student</Button>
                    <Button type="button" variant={role === 'recruiter' ? 'primary' : 'outline-secondary'} onClick={() => setRole('recruiter')}>I’m a recruiter</Button>
                </div>
                <Form onSubmit={handleSubmit}>
                    <Row>
                        <Form.Group as={Col} md={6} className="mb-3">
                            <Form.Label>Username</Form.Label>
                            <Form.Control autoComplete="username" name="username" required value={formData.username} onChange={handleChange} />
                        </Form.Group>
                        <Form.Group as={Col} md={6} className="mb-3">
                            <Form.Label>Password</Form.Label>
                            <Form.Control autoComplete="new-password" type="password" name="password" minLength={8} required value={formData.password} onChange={handleChange} />
                        </Form.Group>
                        <Form.Group className="mb-3">
                            <Form.Label>Email address</Form.Label>
                            <Form.Control autoComplete="email" type="email" name="email" required value={formData.email} onChange={handleChange} />
                        </Form.Group>
                        {role === 'student' ? (
                            <>
                                <Form.Group as={Col} md={6} className="mb-3">
                                    <Form.Label>First name</Form.Label>
                                    <Form.Control autoComplete="given-name" name="first_name" required value={formData.first_name} onChange={handleChange} />
                                </Form.Group>
                                <Form.Group as={Col} md={6} className="mb-3">
                                    <Form.Label>Last name</Form.Label>
                                    <Form.Control autoComplete="family-name" name="last_name" required value={formData.last_name} onChange={handleChange} />
                                </Form.Group>
                                <Form.Group className="mb-3">
                                    <Form.Label>Degree stream</Form.Label>
                                    <Form.Control name="major" required placeholder="e.g. Computer Science" value={formData.major} onChange={handleChange} />
                                </Form.Group>
                            </>
                        ) : (
                            <Form.Group className="mb-3">
                                <Form.Label>Company name</Form.Label>
                                <Form.Control name="company_name" required placeholder="e.g. Northstar Analytics" value={formData.company_name} onChange={handleChange} />
                            </Form.Group>
                        )}
                    </Row>
                    <Button type="submit" variant="success" className="w-100 mt-2" disabled={submitting}>
                        {submitting ? <><Spinner size="sm" className="me-2" />Creating account…</> : 'Create my account'}
                    </Button>
                </Form>
                <p className="mt-4 mb-0 text-secondary">
                    Already registered? <Link className="quiet-link" to="/login">Sign in</Link>
                </p>
            </Col>
        </Row>
    );
};

export default Register;
