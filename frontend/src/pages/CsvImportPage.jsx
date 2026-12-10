import { useCallback, useEffect, useRef, useState } from 'react';
import Layout from '../components/Layout';
import PageStatus from '../components/PageStatus';
import { getJobs, importCandidateCsv, previewCandidateCsv } from '../services/api';

export default function CsvImportPage({ onMenu }) {
  const inputRef = useRef(null);
  const [jobId, setJobId] = useState('');
  const [fileName, setFileName] = useState('');
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState('');
  const [summary, setSummary] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [jobsError, setJobsError] = useState(null);

  const uploadFile = async (file) => {
    if (!file) return;
    setError('');
    setSummary(null);

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Only .csv files are supported.');
      return;
    }
    if (!jobId) {
      setError('Select a job before uploading the CSV.');
      return;
    }

    setFileName(file.name);
    setLoading(true);
    try {
      const result = await previewCandidateCsv(file, Number(jobId));
      setPreview(result);
    } catch (requestError) {
      setPreview(null);
      setError(requestError.message || 'Unable to preview the CSV file.');
    } finally {
      setLoading(false);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    uploadFile(event.dataTransfer.files?.[0]);
  };

  const importValidCandidates = async () => {
    if (!preview?.cleaned_candidate_records?.length) return;

    setImporting(true);
    setError('');
    setSummary(null);
    try {
      const result = await importCandidateCsv(Number(jobId), preview.cleaned_candidate_records);
      setSummary(result);
      await fetchJobs();
    } catch (requestError) {
      setError(requestError.message || 'Unable to import candidates.');
    } finally {
      setImporting(false);
    }
  };

  const fetchJobs = useCallback(async () => {
    setJobsLoading(true);
    setJobsError(null);
    try {
      setJobs(await getJobs());
    } catch (requestError) {
      setJobsError(requestError);
    } finally {
      setJobsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchJobs();
  }, [fetchJobs]);

  if (jobsLoading) {
    return (
      <Layout title="CSV Import" onMenu={onMenu}>
        <PageStatus loading message="Loading available jobs..." />
      </Layout>
    );
  }

  if (jobsError) {
    return (
      <Layout title="CSV Import" onMenu={onMenu}>
        <PageStatus
          error={jobsError}
          onRetry={fetchJobs}
          message="Could not load jobs for CSV import"
        />
      </Layout>
    );
  }

  return (
    <Layout title="CSV Import" subtitle="Upload, validate and import candidate records" onMenu={onMenu}>
      {error && <div className="error-banner" role="alert">{error}</div>}

      <section className="import-layout">
        <article className="panel import-controls">
          <div className="panel-heading"><div><h2>Import Candidates</h2><p>Preview is separate from database import</p></div></div>
          <div className="import-form">
            <label>
              Assign candidates to job <span className="required-mark">*</span>
              <select value={jobId} onChange={(event) => { setJobId(event.target.value); setPreview(null); setSummary(null); }}>
                <option value="">Select a job</option>
                {jobs.map((job) => <option key={job.id} value={job.id}>{job.title}</option>)}
              </select>
            </label>

            {jobs.length === 0 && <div className="inline-warning">Create at least one job before importing candidates.</div>}

            <div
              className="drop-zone"
              onDragOver={(event) => event.preventDefault()}
              onDrop={handleDrop}
              role="button"
              tabIndex="0"
              onClick={() => inputRef.current?.click()}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') inputRef.current?.click();
              }}
            >
              <input
                ref={inputRef}
                type="file"
                accept=".csv,text/csv"
                onChange={(event) => uploadFile(event.target.files?.[0])}
                hidden
              />
              <div className="upload-icon">CSV</div>
              <strong>{loading ? 'Reading and cleaning...' : fileName || 'Drop a CSV file here'}</strong>
              <span>{fileName ? 'Choose another file' : 'or click to browse'}</span>
            </div>

            {preview && (
              <button
                type="button"
                className="primary-button import-button"
                onClick={importValidCandidates}
                disabled={importing || preview.valid_rows === 0}
              >
                {importing ? 'Importing...' : `Import ${preview.valid_rows} Valid Candidate${preview.valid_rows === 1 ? '' : 's'}`}
              </button>
            )}
          </div>
        </article>

        {summary && (
          <section className="import-summary" aria-live="polite">
            <div><span>Imported</span><strong>{summary.imported}</strong></div>
            <div><span>Skipped</span><strong>{summary.skipped}</strong></div>
            <div><span>Duplicates</span><strong>{summary.duplicate}</strong></div>
            <div><span>Invalid</span><strong>{summary.invalid}</strong></div>
          </section>
        )}
      </section>

      {preview && (
        <article className="panel preview-panel">
          <div className="panel-heading"><div><h2>CSV Preview</h2><p>Cleaned and validated records</p></div></div>

          <div className="preview-stats">
            <div><span>Total Rows</span><strong>{preview.total_rows}</strong></div>
            <div className="valid-stat"><span>Valid</span><strong>{preview.valid_rows}</strong></div>
            <div className="invalid-stat"><span>Invalid</span><strong>{preview.invalid_rows}</strong></div>
            <div className="duplicate-stat"><span>Duplicates</span><strong>{preview.duplicate_rows}</strong></div>
          </div>

          {preview.rows.length === 0 ? (
            <div className="empty-state">No data rows were found in this CSV.</div>
          ) : (
            <div className="table-wrap">
              <table className="candidate-table csv-preview-table">
                <thead>
                  <tr>
                    <th>Row</th><th>Status</th><th>Name</th><th>Email</th><th>Phone</th>
                    <th>Experience</th><th>Skills</th><th>Validation</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.map((row) => (
                    <tr key={row.row_number} className={`preview-row-${row.status}`}>
                      <td>{row.row_number}</td>
                      <td><span className={`preview-status ${row.status}`}>{row.status}</span></td>
                      <td><strong className="table-primary">{row.record.name || '—'}</strong></td>
                      <td>{row.record.email || '—'}</td>
                      <td>{row.record.phone || '—'}</td>
                      <td>{row.record.experience == null ? '—' : `${row.record.experience} years`}</td>
                      <td><span className="description-cell">{row.record.skills || '—'}</span></td>
                      <td>{row.errors.length ? row.errors.join('; ') : 'Ready to import'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </article>
      )}
    </Layout>
  );
}
