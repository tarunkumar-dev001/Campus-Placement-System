import React, { useState, useContext } from 'react';
import { Form, Button, Alert, Col, Row, Spinner } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import AuthContext from '../context/AuthContextValue';

const dashboardForRole = {
    student: '/student/dashboard',
    recruiter: '/recruiter/dashboard',
    admin: '/admin/dashboard',
};

const Login = () => {
    const [credentials, setCredentials] = useState({ username: '', password: '' });
    const [error, setError] = useState('');
    const [submitting, setSubmitting] = useState(false);
    const { login } = useContext(AuthContext);
    const navigate = useNavigate();

    const handleChange = (e) => setCredentials({...credentials, [e.target.name]: e.target.value});

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setSubmitting(true);
        try {
            const user = await login(credentials.username, credentials.password);
            navigate(dashboardForRole[user.role] || '/', { replace: true });
        } catch (loginError) {
            const status = loginError.response?.status;
            if (status === 400 || status === 401) {
                setError('Those sign-in details were not recognized. Check your username and password and try again.');
            } else if (!loginError.response) {
                setError('The sign-in service is unreachable. Make sure the Django backend is running, then try again.');
            } else {
                setError('The sign-in service could not complete your request. Please try again shortly.');
            }
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <Row className="auth-layout g-0">
            <Col md={5} className="auth-aside d-flex flex-column justify-content-between">
                <div>
                    <div className="eyebrow">Welcome to CampusBridge</div>
                    <h2>Your campus-to-career journey, all in one place.</h2>
                    <p className="mt-3">Pick up where you left off and stay close to the opportunities that matter.</p>
                </div>
                <div className="small text-white-50 mt-5">A clearer path from potential to opportunity.</div>
            </Col>
            <Col md={7} className="auth-form-panel">
                <div className="mb-4">
                    <div className="eyebrow">Your workspace awaits</div>
                    <h1>Sign in</h1>
                    <p className="text-secondary mb-0">Use your campus placement account to continue.</p>
                </div>
                {error && <Alert variant="danger" role="alert">{error}</Alert>}
                <Form onSubmit={handleSubmit}>
                    <Form.Group className="mb-3">
                        <Form.Label>Username</Form.Label>
                        <Form.Control autoComplete="username" name="username" required value={credentials.username} onChange={handleChange} />
                    </Form.Group>
                    <Form.Group className="mb-4">
                        <Form.Label>Password</Form.Label>
                        <Form.Control autoComplete="current-password" type="password" name="password" required value={credentials.password} onChange={handleChange} />
                    </Form.Group>
                    <Button type="submit" variant="primary" className="w-100" disabled={submitting}>
                        {submitting ? <><Spinner size="sm" className="me-2" />Signing in…</> : 'Continue to your workspace'}
                    </Button>
                </Form>
                <p className="mt-4 mb-0 text-secondary">
                    New to CampusBridge? <Link className="quiet-link" to="/register">Create an account</Link>
                </p>
            </Col>
        </Row>
    );
};

export default Login;
