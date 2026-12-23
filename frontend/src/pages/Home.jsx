import React from 'react';
import { Link } from 'react-router-dom';
import { Button, Col, Row } from 'react-bootstrap';

const Home = () => {
    return (
        <div>
            <section className="home-hero">
                <div className="hero-content">
                    <div className="eyebrow">Campus recruitment, thoughtfully connected</div>
                    <h1>Make the next step in your career feel closer.</h1>
                    <p className="hero-copy">
                        A shared space for students to discover meaningful roles,
                        recruiters to meet emerging talent, and placement teams to
                        keep every opportunity moving.
                    </p>
                    <div className="hero-actions">
                        <Button as={Link} to="/register" variant="light" size="lg">Create your account</Button>
                        <Button as={Link} to="/login" variant="outline-light" size="lg">Sign in</Button>
                    </div>
                    <div className="hero-note">One clear journey from campus to career.</div>
                </div>
            </section>

            <section>
                <div className="section-heading">
                    <div>
                        <div className="eyebrow">A better experience for everyone</div>
                        <h2>Built around the people in the process</h2>
                        <p>Less searching and chasing. More thoughtful connections.</p>
                    </div>
                </div>
                <Row className="g-3">
                    <Col md={4}>
                        <article className="feature-card">
                            <span className="feature-icon">01</span>
                            <h3>For students</h3>
                            <p>Build your profile, explore opportunities, and keep track of every application in one place.</p>
                        </article>
                    </Col>
                    <Col md={4}>
                        <article className="feature-card">
                            <span className="feature-icon">02</span>
                            <h3>For recruiters</h3>
                            <p>Share open roles, review interested candidates, and move applications forward with clarity.</p>
                        </article>
                    </Col>
                    <Col md={4}>
                        <article className="feature-card">
                            <span className="feature-icon">03</span>
                            <h3>For placement teams</h3>
                            <p>Get a simple overview of students, employers, open jobs, applications, and placements.</p>
                        </article>
                    </Col>
                </Row>
            </section>
        </div>
    );
};

export default Home;
