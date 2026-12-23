import React, { useContext, useEffect, useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Alert, Badge, Navbar, Nav, NavDropdown, Container, Button, Spinner } from 'react-bootstrap';
import AuthContext from '../context/AuthContextValue';
import api, { getResults } from '../api';

const NavigationBar = () => {
    const { user, logout } = useContext(AuthContext);
    const userId = user?.id;
    const navigate = useNavigate();
    const location = useLocation();
    const [notifications, setNotifications] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);
    const [notificationsLoading, setNotificationsLoading] = useState(false);
    const [notificationError, setNotificationError] = useState('');

    useEffect(() => {
        if (!userId) {
            setNotifications([]);
            setUnreadCount(0);
            return undefined;
        }
        let mounted = true;
        api.get('notifications/', { params: { unread: 'true', page_size: 5 } })
            .then((response) => {
                if (!mounted) return;
                setNotifications(getResults(response.data));
                setUnreadCount(Array.isArray(response.data) ? response.data.length : response.data.count);
            })
            .catch(() => {
                if (mounted) setNotificationError('Notifications are temporarily unavailable.');
            });
        return () => {
            mounted = false;
        };
    }, [userId, location.pathname]);

    const refreshNotifications = async () => {
        setNotificationsLoading(true);
        setNotificationError('');
        try {
            const response = await api.get('notifications/', { params: { unread: 'true', page_size: 5 } });
            setNotifications(getResults(response.data));
            setUnreadCount(Array.isArray(response.data) ? response.data.length : response.data.count);
        } catch {
            setNotificationError('Notifications are temporarily unavailable.');
        } finally {
            setNotificationsLoading(false);
        }
    };

    const openNotification = async (notification) => {
        try {
            await api.patch(`notifications/${notification.id}/read/`);
            setNotifications((current) => current.filter((item) => item.id !== notification.id));
            setUnreadCount((current) => Math.max(0, current - 1));
            navigate(notification.link || '/');
        } catch {
            setNotificationError('This notification could not be marked as read.');
        }
    };

    const markAllRead = async () => {
        setNotificationError('');
        try {
            await api.post('notifications/read-all/');
            setNotifications([]);
            setUnreadCount(0);
        } catch {
            setNotificationError('Notifications could not be marked as read.');
        }
    };

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    return (
        <Navbar className="site-navbar" variant="dark" expand="lg" sticky="top">
            <Container>
                <Navbar.Brand as={Link} to="/">
                    <span className="brand-mark" aria-hidden="true">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                            <path d="m2.5 8.5 9.5-5 9.5 5-9.5 5-9.5-5Z" />
                            <path d="M6.5 10.7v4.8c3.3 2.4 7.7 2.4 11 0v-4.8M21.5 8.5v5" />
                        </svg>
                    </span>
                    CampusBridge
                </Navbar.Brand>
                <Navbar.Toggle aria-controls="campus-navigation" />
                <Navbar.Collapse id="campus-navigation">
                    <Nav className="me-auto">
                        <Nav.Link as={Link} to="/" active={location.pathname === '/'}>Home</Nav.Link>
                        {user?.role === 'student' && (
                            <>
                                <Nav.Link as={Link} to="/student/dashboard" active={location.pathname === '/student/dashboard'}>My space</Nav.Link>
                                <Nav.Link as={Link} to="/student/jobs" active={location.pathname === '/student/jobs'}>Explore roles</Nav.Link>
                                <Nav.Link as={Link} to="/student/applications" active={location.pathname === '/student/applications'}>Applications</Nav.Link>
                            </>
                        )}
                        {user?.role === 'recruiter' && (
                            <>
                                <Nav.Link as={Link} to="/recruiter/dashboard" active={location.pathname === '/recruiter/dashboard'}>Recruiter space</Nav.Link>
                                <Nav.Link as={Link} to="/recruiter/post-job">Post a role</Nav.Link>
                            </>
                        )}
                        {user?.role === 'admin' && <Nav.Link as={Link} to="/admin/dashboard">Placement overview</Nav.Link>}
                    </Nav>
                    <Nav>
                        {user ? (
                            <>
                                <NavDropdown
                                    title={<>Notifications {unreadCount > 0 && <Badge bg="danger">{unreadCount > 99 ? '99+' : unreadCount}</Badge>}</>}
                                    id="notifications-menu"
                                    align="end"
                                    onToggle={(show) => { if (show) refreshNotifications(); }}
                                >
                                    {notificationError && <Alert variant="danger" className="m-2 py-1 small">{notificationError}</Alert>}
                                    {notificationsLoading && <div className="px-3 py-2"><Spinner size="sm" /> Loading…</div>}
                                    {!notificationsLoading && notifications.length === 0 && (
                                        <NavDropdown.ItemText className="text-secondary">You’re all caught up.</NavDropdown.ItemText>
                                    )}
                                    {notifications.map((notification) => (
                                        <NavDropdown.Item
                                            key={notification.id}
                                            onClick={() => openNotification(notification)}
                                        >
                                            <strong>{notification.title}</strong>
                                            <div className="small text-secondary text-wrap">{notification.message}</div>
                                            <div className="small text-secondary">{new Date(notification.created_at).toLocaleString()}</div>
                                        </NavDropdown.Item>
                                    ))}
                                    {unreadCount > 0 && (
                                        <>
                                            <NavDropdown.Divider />
                                            <NavDropdown.Item onClick={markAllRead}>Mark all as read</NavDropdown.Item>
                                        </>
                                    )}
                                </NavDropdown>
                                <Navbar.Text className="me-3 d-none d-lg-inline">
                                    {user.username}
                                </Navbar.Text>
                                <Button variant="outline-light" size="sm" onClick={handleLogout}>Sign out</Button>
                            </>
                        ) : (
                            <>
                                <Nav.Link as={Link} to="/login">Sign in</Nav.Link>
                                <Button as={Link} to="/register" variant="light" size="sm" className="ms-lg-2">Get started</Button>
                            </>
                        )}
                    </Nav>
                </Navbar.Collapse>
            </Container>
        </Navbar>
    );
};

export default NavigationBar;
