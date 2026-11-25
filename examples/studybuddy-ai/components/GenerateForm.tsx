"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase/client";

export default function GenerateForm({ plan }: { plan: string }) {
  const [notes, setNotes] = useState("");
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function generate() {
    setLoading(true);
    const { data: { user } } = await supabase.auth.getUser();
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes, title, userId: user?.id }),
    });
    const { deckId } = await res.json();
    setLoading(false);
    router.push(`/decks/${deckId}`);
  }

  return (
    <div className="mt-6 rounded-xl border bg-white p-4">
      <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Deck title" />
      <textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Paste your notes here" rows={6} />
      <button onClick={generate} disabled={loading}>{loading ? "Generating…" : "Generate flashcards"}</button>
      {plan === "free" && <p className="text-xs">Free plan: 3 decks per month</p>}
    </div>
  );
}
