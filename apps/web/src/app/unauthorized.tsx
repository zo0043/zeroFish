import React from "react";

export default function UnauthorizedView() {
  return (
    <main className="page-shell">
      <section className="hero-card">
        <p className="eyebrow">Unauthorized</p>
        <h1>Access denied</h1>
        <p className="muted">Your current session does not have access to this resource.</p>
      </section>
    </main>
  );
}
