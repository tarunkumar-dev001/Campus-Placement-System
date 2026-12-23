import React from 'react';
import { Pagination } from 'react-bootstrap';

const PaginationControls = ({ page, pageCount, onChange, label = 'Results' }) => {
    if (pageCount <= 1) return null;

    return (
        <Pagination className="justify-content-center mt-4" aria-label={`${label} pages`}>
            <Pagination.Prev
                disabled={page <= 1}
                onClick={() => onChange(page - 1)}
            />
            <Pagination.Item active>{page} / {pageCount}</Pagination.Item>
            <Pagination.Next
                disabled={page >= pageCount}
                onClick={() => onChange(page + 1)}
            />
        </Pagination>
    );
};

export default PaginationControls;
