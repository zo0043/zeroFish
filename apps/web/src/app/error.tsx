"use client";

type ErrorPageProps = {
  error: Error & { digest?: string };
  reset: () => void;
};

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  return (
    <main className="page-shell">
      <section className="hero-card">
        <p className="eyebrow">Error</p>
        <h1>Something went wrong</h1>
        <p className="muted">{error.message}</p>
        <button className="primary-button" onClick={() => reset()} type="button">
          Try again
        </button>
      </section>
    </main>
  );
}

