import React, { useState } from 'react';
import { Alert, Button, Spinner } from 'react-bootstrap';
import api from '../api';

const ResumeAccessButton = ({ url }) => {
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleOpen = async () => {
        setError('');
        setLoading(true);
        const viewer = window.open('about:blank', '_blank');
        if (viewer) viewer.opener = null;
        try {
            const response = await api.get(url, { responseType: 'blob' });
            const objectUrl = window.URL.createObjectURL(response.data);
            if (viewer) {
                viewer.location.href = objectUrl;
            } else {
                const download = document.createElement('a');
                download.href = objectUrl;
                download.download = 'resume.pdf';
                download.click();
            }
            window.setTimeout(() => window.URL.revokeObjectURL(objectUrl), 60000);
        } catch {
            if (viewer) viewer.close();
            setError('Resume could not be opened. Check your access and try again.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div>
            <Button type="button" variant="outline-primary" size="sm" onClick={handleOpen} disabled={loading}>
                {loading ? <><Spinner size="sm" className="me-2" />Opening…</> : 'View resume'}
            </Button>
            {error && <Alert variant="danger" className="mt-2 mb-0 py-2 small" role="alert">{error}</Alert>}
        </div>
    );
};

export default ResumeAccessButton;
