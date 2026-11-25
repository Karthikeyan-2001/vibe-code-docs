"use client";

export default function Pricing() {
  async function upgrade() {
    const res = await fetch("/api/checkout", { method: "POST" });
    const { url } = await res.json();
    window.location.href = url;
  }
  return (
    <main className="mx-auto max-w-3xl p-10">
      <h1 className="text-4xl font-bold">Pricing</h1>
      <div className="mt-8 grid grid-cols-2 gap-6">
        <div className="card"><h2>Free</h2><p>3 decks per month</p></div>
        <div className="card"><h2>Pro: $8/month</h2><p>Unlimited decks</p>
          <button onClick={upgrade}>Upgrade to Pro</button></div>
      </div>
    </main>
  );
}
