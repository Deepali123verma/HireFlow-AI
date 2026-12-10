import { useCallback, useEffect, useState } from 'react';
import Layout from '../components/Layout';
import StatCard from '../components/StatCard';
import DataTable from '../components/DataTable';
import PageStatus from '../components/PageStatus';
import { getCandidates, getJobs } from '../services/api';

const formatDate = (value) => {
  if (!value) return '—';
  return new Date(value).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
};

export default function DashboardPage({ onMenu }) {
  const [jobs, setJobs] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [candidatesLoading, setCandidatesLoading] = useState(true);
  const [jobsError, setJobsError] = useState(null);
  const [candidatesError, setCandidatesError] = useState(null);

  const fetchJobs = useCallback(async () => {
    setJobsLoading(true);
    setJobsError(null);
    try {
      const data = await getJobs();
      setJobs(data);
    } catch (error) {
      setJobsError(error);
    } finally {
      setJobsLoading(false);
    }
  }, []);

  const fetchCandidates = useCallback(async () => {
    setCandidatesLoading(true);
    setCandidatesError(null);
    try {
      const data = await getCandidates();
      setCandidates(data);
    } catch (error) {
      setCandidatesError(error);
    } finally {
      setCandidatesLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchJobs();
    fetchCandidates();
  }, [fetchJobs, fetchCandidates]);

  const activeJobs = jobs.filter((job) => job.status?.toLowerCase() === 'open').length;
  const hiredCandidates = candidates.filter((candidate) => candidate.current_stage === 'Hired').length;

  const jobColumns = [
    { key: 'title', label: 'Position' },
    { key: 'department', label: 'Department' },
    { key: 'status', label: 'Status', render: (row) => <span className="status-badge">{row.status}</span> },
    { key: 'created_at', label: 'Created', render: (row) => formatDate(row.created_at) },
  ];

  const candidateColumns = [
    { key: 'name', label: 'Candidate' },
    { key: 'email', label: 'Email' },
    { key: 'job_id', label: 'Job ID' },
    { key: 'current_stage', label: 'Stage', render: (row) => <span className="stage-badge">{row.current_stage}</span> },
  ];

  return (
    <Layout title="Recruitment Overview" subtitle="Monitor your hiring pipeline and open positions" onMenu={onMenu}>
      <section className="stats-grid">
        <StatCard label="Total Jobs" value={jobs.length} detail="All positions" tone="blue" />
        <StatCard label="Total Candidates" value={candidates.length} detail="In the pipeline" tone="violet" />
        <StatCard label="Active Jobs" value={activeJobs} detail="Currently open" tone="green" />
        <StatCard label="Hired Candidates" value={hiredCandidates} detail="Successfully hired" tone="amber" />
      </section>

      <section className="dashboard-grid">
        <article className="panel">
          <div className="panel-heading">
            <div><h2>Recent Jobs</h2><p>Latest open positions</p></div>
          </div>
          {jobsLoading ? (
            <PageStatus loading inline message="Loading jobs..." />
          ) : jobsError ? (
            <PageStatus error={jobsError} inline message="Could not load jobs" onRetry={fetchJobs} />
          ) : (
            <DataTable columns={jobColumns} rows={jobs.slice(-5).reverse()} emptyMessage="No jobs have been created yet." />
          )}
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div><h2>Recent Candidates</h2><p>Latest applicant activity</p></div>
          </div>
          {candidatesLoading ? (
            <PageStatus loading inline message="Loading candidates..." />
          ) : candidatesError ? (
            <PageStatus error={candidatesError} inline message="Could not load candidates" onRetry={fetchCandidates} />
          ) : (
            <DataTable columns={candidateColumns} rows={candidates.slice(-5).reverse()} emptyMessage="No candidates have been added yet." />
          )}
        </article>
      </section>
    </Layout>
  );
}
