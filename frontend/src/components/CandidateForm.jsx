import { useEffect, useState } from 'react';

const emptyForm = {
  name: '',
  email: '',
  phone: '',
  skills: '',
  experience: '',
  job_id: '',
  current_stage: 'Applied',
};

export default function CandidateForm({ candidate, jobs, onSubmit, onCancel, submitting }) {
  const [form, setForm] = useState(emptyForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (candidate) {
      setForm({
        name: candidate.name || '',
        email: candidate.email || '',
        phone: candidate.phone || '',
        skills: candidate.skills || '',
        experience: candidate.experience == null ? '' : String(candidate.experience),
        job_id: String(candidate.job_id || ''),
        current_stage: candidate.current_stage || 'Applied',
      });
    } else {
      setForm(emptyForm);
    }
  }, [candidate]);

  const update = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const validate = () => {
    const nextErrors = {};
    if (!form.name.trim()) nextErrors.name = 'Name is required.';
    if (!form.email.trim()) nextErrors.email = 'Email is required.';
    else if (!/^\S+@\S+\.\S+$/.test(form.email)) nextErrors.email = 'Enter a valid email address.';
    if (!form.job_id) nextErrors.job_id = 'Select an assigned job.';
    if (form.experience !== '' && Number(form.experience) < 0) nextErrors.experience = 'Experience cannot be negative.';
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const submit = (event) => {
    event.preventDefault();
    if (!validate()) return;

    onSubmit({
      name: form.name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim() || null,
      skills: form.skills.trim() || null,
      experience: form.experience === '' ? null : Number(form.experience),
      job_id: Number(form.job_id),
      current_stage: form.current_stage,
    });
  };

  return (
    <form className="candidate-form" onSubmit={submit}>
      <div className="form-grid">
        <label>Full name <span>*</span>
          <input name="name" value={form.name} onChange={update} placeholder="e.g. Alex Morgan" />
          {errors.name && <small className="field-error">{errors.name}</small>}
        </label>
        <label>Email address <span>*</span>
          <input name="email" type="email" value={form.email} onChange={update} placeholder="alex@example.com" />
          {errors.email && <small className="field-error">{errors.email}</small>}
        </label>
        <label>Phone
          <input name="phone" value={form.phone} onChange={update} placeholder="+1-555-0102" />
        </label>
        <label>Experience (years)
          <input name="experience" type="number" min="0" step="0.5" value={form.experience} onChange={update} placeholder="4.5" />
          {errors.experience && <small className="field-error">{errors.experience}</small>}
        </label>
        <label className="form-wide">Skills
          <textarea name="skills" value={form.skills} onChange={update} rows="3" placeholder="Python, FastAPI, PostgreSQL" />
        </label>
        <label>Assigned job <span>*</span>
          <select name="job_id" value={form.job_id} onChange={update}>
            <option value="">Select a job</option>
            {jobs.map((job) => <option key={job.id} value={job.id}>{job.title}</option>)}
          </select>
          {errors.job_id && <small className="field-error">{errors.job_id}</small>}
        </label>
        <label>Hiring stage
          <select name="current_stage" value={form.current_stage} onChange={update}>
            {['Applied', 'Screening', 'Interview', 'Selected', 'Rejected', 'Hired'].map((stage) => (
              <option key={stage} value={stage}>{stage}</option>
            ))}
          </select>
        </label>
      </div>
      <footer className="modal-footer">
        <button type="button" className="secondary-button" onClick={onCancel}>Cancel</button>
        <button type="submit" className="primary-button" disabled={submitting || jobs.length === 0}>
          {submitting ? 'Saving...' : candidate ? 'Save Changes' : 'Add Candidate'}
        </button>
      </footer>
    </form>
  );
}
