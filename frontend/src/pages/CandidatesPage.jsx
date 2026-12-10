import { useCallback, useEffect, useMemo, useState } from 'react';
import Layout from '../components/Layout';
import Modal from '../components/Modal';
import CandidateForm from '../components/CandidateForm';
import PageStatus from '../components/PageStatus';
import {
  createCandidate,
  deleteCandidate,
  updateCandidate,
  updateCandidateStage,
  getCandidates,
  getJobs,
} from '../services/api';

const stages = ['Applied', 'Screening', 'Interview', 'Selected', 'Rejected', 'Hired'];

export default function CandidatesPage({ onMenu, user }) {
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [candidateData, jobData] = await Promise.all([getCandidates(), getJobs()]);
      setCandidates(candidateData);
      setJobs(jobData);
    } catch (requestError) {
      setError(requestError);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const [search, setSearch] = useState('');
  const [jobFilter, setJobFilter] = useState('');
  const [stageFilter, setStageFilter] = useState('');
  const [formCandidate, setFormCandidate] = useState(undefined);
  const [formOpen, setFormOpen] = useState(false);
  const [detailsCandidate, setDetailsCandidate] = useState(null);
  const [deleteCandidateRecord, setDeleteCandidateRecord] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [actionError, setActionError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  const filteredCandidates = useMemo(() => {
    const query = search.trim().toLowerCase();
    return candidates.filter((candidate) => {
      const matchesSearch = !query
        || candidate.name?.toLowerCase().includes(query)
        || candidate.email?.toLowerCase().includes(query);
      const matchesJob = !jobFilter || String(candidate.job_id) === jobFilter;
      const matchesStage = !stageFilter || candidate.current_stage === stageFilter;
      return matchesSearch && matchesJob && matchesStage;
    });
  }, [candidates, search, jobFilter, stageFilter]);

  const jobName = (jobId) => jobs.find((job) => job.id === jobId)?.title || `Job #${jobId}`;

  const closeForm = () => {
    setFormOpen(false);
    setFormCandidate(undefined);
  };

  const submitCandidate = async (payload) => {
    setSubmitting(true);
    setActionError('');
    setSuccessMessage('');

    try {
      if (formCandidate) {
        await updateCandidate(formCandidate.id, payload);
        setSuccessMessage('Candidate updated successfully.');
      } else {
        await createCandidate(payload);
        setSuccessMessage('Candidate added successfully.');
      }
      closeForm();
      await fetchData();
    } catch (error) {
      setActionError(error.message || 'Unable to save the candidate.');
    } finally {
      setSubmitting(false);
    }
  };

  const confirmDelete = async () => {
    setSubmitting(true);
    setActionError('');

    try {
      await deleteCandidate(deleteCandidateRecord.id);
      setDeleteCandidateRecord(null);
      setSuccessMessage('Candidate deleted successfully.');
      await fetchData();
    } catch (error) {
      setActionError(error.message || 'Unable to delete the candidate.');
    } finally {
      setSubmitting(false);
    }
  };

  const changeStage = async (candidate, stage) => {
    setActionError('');
    setSuccessMessage('');

    try {
      await updateCandidateStage(candidate.id, stage);
      setSuccessMessage(`Hiring stage updated to ${stage}.`);
      await fetchData();
    } catch (error) {
      setActionError(error.message || 'Unable to update the hiring stage.');
    }
  };

  const canManageCandidates = ['Admin', 'Recruiter'].includes(user?.role);

  if (loading) {
    return (
      <Layout title="Candidates" onMenu={onMenu}>
        <PageStatus loading message="Loading candidates..." />
      </Layout>
    );
  }

  if (error) {
    return (
      <Layout title="Candidates" onMenu={onMenu}>
        <PageStatus
          error={error}
          onRetry={fetchData}
          message="Could not load candidates"
        />
      </Layout>
    );
  }

  return (
    <Layout
      title="Candidates"
      subtitle={`${candidates.length} candidate${candidates.length === 1 ? '' : 's'} in the pipeline`}
      onMenu={onMenu}
    >
      {successMessage && <div className="success-banner" role="status">{successMessage}</div>}
      {actionError && <div className="error-banner" role="alert">{actionError}</div>}

      <article className="panel full-panel">
        <div className="panel-heading candidate-heading">
          <div><h2>Candidate Directory</h2><p>Applicants and hiring stages</p></div>
          {canManageCandidates && (
            <button
              type="button"
              className="primary-button"
              onClick={() => {
                setFormCandidate(undefined);
                setFormOpen(true);
                setActionError('');
              }}
              disabled={jobs.length === 0}
            >
              + Add Candidate
            </button>
          )}
        </div>

        {jobs.length === 0 && (
          <div className="inline-warning">Create at least one job before adding a candidate.</div>
        )}

        <div className="candidate-toolbar">
          <label className="search-field">
            <span>Search</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search name or email"
            />
          </label>
          <label>
            <span>Job</span>
            <select value={jobFilter} onChange={(event) => setJobFilter(event.target.value)}>
              <option value="">All jobs</option>
              {jobs.map((job) => <option key={job.id} value={job.id}>{job.title}</option>)}
            </select>
          </label>
          <label>
            <span>Hiring stage</span>
            <select value={stageFilter} onChange={(event) => setStageFilter(event.target.value)}>
              <option value="">All stages</option>
              {stages.map((stage) => <option key={stage} value={stage}>{stage}</option>)}
            </select>
          </label>
          {(search || jobFilter || stageFilter) && (
            <button
              type="button"
              className="clear-button"
              onClick={() => { setSearch(''); setJobFilter(''); setStageFilter(''); }}
            >Clear filters</button>
          )}
        </div>

        {filteredCandidates.length === 0 ? (
          <div className="empty-state">
            {candidates.length === 0
              ? 'No candidates have been added yet.'
              : 'No candidates match the selected search and filters.'}
          </div>
        ) : (
          <div className="table-wrap candidate-table-wrap">
            <table className="candidate-table">
              <thead>
                <tr>
                  <th>Name</th><th>Email</th><th>Phone</th><th>Skills</th><th>Experience</th>
                  <th>Assigned Job</th><th>Current Stage</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredCandidates.map((candidate) => (
                  <tr key={candidate.id}>
                    <td><strong className="table-primary">{candidate.name}</strong></td>
                    <td>{candidate.email}</td>
                    <td>{candidate.phone || '—'}</td>
                    <td><span className="description-cell">{candidate.skills || '—'}</span></td>
                    <td>{candidate.experience == null ? '—' : `${candidate.experience} years`}</td>
                    <td>{jobName(candidate.job_id)}</td>
                    <td>
                      <select
                        className="stage-select"
                        value={candidate.current_stage}
                        aria-label={`Stage for ${candidate.name}`}
                        onChange={(event) => changeStage(candidate, event.target.value)}
                      >
                        {stages.map((stage) => <option key={stage} value={stage}>{stage}</option>)}
                      </select>
                    </td>
                    <td>
                      <div className="action-group">
                        <button type="button" onClick={() => setDetailsCandidate(candidate)}>View</button>
                        {canManageCandidates && (
                          <>
                            <button type="button" onClick={() => { setFormCandidate(candidate); setFormOpen(true); setActionError(''); }}>Edit</button>
                            <button type="button" className="danger-action" onClick={() => setDeleteCandidateRecord(candidate)}>Delete</button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>

      {formOpen && (
        <Modal
          title={formCandidate ? 'Edit Candidate' : 'Add Candidate'}
          subtitle={formCandidate ? 'Update candidate and assignment details' : 'Create a new hiring pipeline record'}
          onClose={closeForm}
          size="wide"
        >
          <CandidateForm
            candidate={formCandidate}
            jobs={jobs}
            onSubmit={submitCandidate}
            onCancel={closeForm}
            submitting={submitting}
          />
        </Modal>
      )}

      {detailsCandidate && (
        <Modal title="Candidate Details" subtitle="Candidate profile and hiring status" onClose={() => setDetailsCandidate(null)}>
          <div className="candidate-details">
            <div><span>Name</span><strong>{detailsCandidate.name}</strong></div>
            <div><span>Email</span><strong>{detailsCandidate.email}</strong></div>
            <div><span>Phone</span><strong>{detailsCandidate.phone || '—'}</strong></div>
            <div><span>Experience</span><strong>{detailsCandidate.experience == null ? '—' : `${detailsCandidate.experience} years`}</strong></div>
            <div><span>Assigned Job</span><strong>{jobName(detailsCandidate.job_id)}</strong></div>
            <div><span>Hiring Stage</span><strong>{detailsCandidate.current_stage}</strong></div>
            <div className="detail-wide"><span>Skills</span><strong>{detailsCandidate.skills || '—'}</strong></div>
          </div>
          <footer className="modal-footer">
            <button type="button" className="secondary-button" onClick={() => setDetailsCandidate(null)}>Close</button>
          </footer>
        </Modal>
      )}

      {deleteCandidateRecord && (
        <Modal title="Delete Candidate" onClose={() => setDeleteCandidateRecord(null)} size="small">
          <div className="confirm-content">
            <p>Delete <strong>{deleteCandidateRecord.name}</strong>? This action cannot be undone.</p>
          </div>
          <footer className="modal-footer">
            <button type="button" className="secondary-button" onClick={() => setDeleteCandidateRecord(null)}>Cancel</button>
            <button type="button" className="delete-button" disabled={submitting} onClick={confirmDelete}>
              {submitting ? 'Deleting...' : 'Delete Candidate'}
            </button>
          </footer>
        </Modal>
      )}
    </Layout>
  );
}
