import { useCallback, useEffect, useState } from 'react';
import Layout from '../components/Layout';
import DataTable from '../components/DataTable';
import PageStatus from '../components/PageStatus';
import { getJobs } from '../services/api';

export default function JobsPage({ onMenu }) {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchJobs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getJobs();
      setJobs(data);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchJobs();
  }, [fetchJobs]);

  const columns = [
    { key: 'title', label: 'Job title', render: (row) => <strong className="table-primary">{row.title}</strong> },
    { key: 'department', label: 'Department' },
    { key: 'status', label: 'Status', render: (row) => <span className="status-badge">{row.status}</span> },
    { key: 'description', label: 'Description', render: (row) => <span className="description-cell">{row.description || '—'}</span> },
  ];

  return (
    <Layout title="Jobs" subtitle={`${jobs.length} job${jobs.length === 1 ? '' : 's'} in your workspace`} onMenu={onMenu}>
      <article className="panel full-panel">
        <div className="panel-heading"><div><h2>All Positions</h2><p>Recruitment roles from the backend</p></div></div>
        <PageStatus
          loading={loading}
          error={error}
          onRetry={fetchJobs}
          message="Could not load jobs"
        >
          <DataTable columns={columns} rows={jobs} emptyMessage="No jobs have been created yet." />
        </PageStatus>
      </article>
    </Layout>
  );
}
