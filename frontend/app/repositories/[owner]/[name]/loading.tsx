export default function RepositoryLoading() {
  return (
    <main className="repository-loading-page grid-surface">
      <div className="analysis-loader" role="status">
        <span className="analysis-loader-mark" aria-hidden="true" />
        <div>
          <h1>Building repository context…</h1>
          <p>Loading the persisted investigation and verified source model.</p>
        </div>
      </div>
    </main>
  );
}
