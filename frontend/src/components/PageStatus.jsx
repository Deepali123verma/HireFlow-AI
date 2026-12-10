export default function PageStatus({
  loading = false,
  error = null,
  onRetry,
  children,
  message,
  inline = false,
}) {
  const loadingLabel = message || 'Loading data...';

  if (loading) {
    return (
      <div className={inline ? 'inline-state-loading' : 'state-content page-state-content'} role="status">
        <div className="loading-state"><span className="spinner" />{loadingLabel}</div>
      </div>
    );
  }

  if (error) {
    const errorMessage = typeof error === 'string' ? error : error.message;
    return (
      <div className={inline ? 'inline-state-error' : 'state-content page-state-content'} role="alert">
        <div className={inline ? '' : 'error-state'}>
          {!inline && <h2>Unable to load this page</h2>}
          <p>{message ? `${message}: ${errorMessage}` : errorMessage}</p>
          {onRetry && <button type="button" onClick={onRetry}>Retry</button>}
        </div>
      </div>
    );
  }

  return children;
}
