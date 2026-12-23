import React, { useState } from 'react';
import { Alert, Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import api from '../../api';

const PostJob = () => {
    const [formData, setFormData] = useState({
        title: '',
        description: '',
        required_skills: '',
        experience_needed: 'Fresher',
        salary_package: '',
        location: '',
    });
    const [error, setError] = useState('');
    const [submitting, setSubmitting] = useState(false);
    const navigate = useNavigate();

    const handleChange = (event) => {
        setFormData((current) => ({ ...current, [event.target.name]: event.target.value }));
    };

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError('');
        setSubmitting(true);
        try {
            await api.post('recruiter/jobs/', formData);
            navigate('/recruiter/dashboard', { state: { notice: 'Your opportunity is now live.' } });
        } catch (requestError) {
            const responseData = requestError.response?.data;
            setError(responseData ? Object.values(responseData).flat().join(' ') : 'We couldn’t publish this role. Please try again.');
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div>
            <header className="page-heading">
                <div className="eyebrow">Create an opportunity</div>
                <h1>Tell candidates about the role</h1>
                <p>A clear description helps the right people see themselves on your team.</p>
            </header>
            <Link to="/recruiter/dashboard" className="quiet-link d-inline-block mb-3">← Back to recruiter workspace</Link>
            <Card className="app-card">
                <Card.Body className="p-0">
                    {error && <Alert variant="danger" role="alert">{error}</Alert>}
                    <Form onSubmit={handleSubmit}>
                        <Form.Group className="mb-3">
                            <Form.Label>Role title</Form.Label>
                            <Form.Control name="title" required maxLength={255} placeholder="e.g. Associate Product Designer" value={formData.title} onChange={handleChange} />
                        </Form.Group>
                        <Form.Group className="mb-3">
                            <Form.Label>What will this person do?</Form.Label>
                            <Form.Control as="textarea" rows={5} name="description" required placeholder="Share the work, the team, and what success looks like…" value={formData.description} onChange={handleChange} />
                        </Form.Group>
                        <Form.Group className="mb-3">
                            <Form.Label>Skills and experience</Form.Label>
                            <Form.Control name="required_skills" required placeholder="e.g. Figma, user research, prototyping" value={formData.required_skills} onChange={handleChange} />
                            <Form.Text className="text-muted">Separate each skill with a comma.</Form.Text>
                        </Form.Group>
                        <Row>
                            <Form.Group as={Col} md={4} className="mb-3">
                                <Form.Label>Experience</Form.Label>
                                <Form.Control name="experience_needed" value={formData.experience_needed} onChange={handleChange} />
                            </Form.Group>
                            <Form.Group as={Col} md={4} className="mb-3">
                                <Form.Label>Compensation</Form.Label>
                                <Form.Control name="salary_package" placeholder="e.g. ₹8–10 LPA" value={formData.salary_package} onChange={handleChange} />
                            </Form.Group>
                            <Form.Group as={Col} md={4} className="mb-3">
                                <Form.Label>Location</Form.Label>
                                <Form.Control name="location" required placeholder="e.g. Bengaluru · Hybrid" value={formData.location} onChange={handleChange} />
                            </Form.Group>
                        </Row>
                        <Button type="submit" variant="success" disabled={submitting}>
                            {submitting ? <><Spinner size="sm" className="me-2" />Publishing…</> : 'Publish opportunity'}
                        </Button>
                    </Form>
                </Card.Body>
            </Card>
        </div>
    );
};

export default PostJob;
