"use client";
import { useState } from "react";
import { marked } from "marked";

export default function Flashcard({ front, back }: { front: string; back: string }) {
  const [flipped, setFlipped] = useState(false);
  return (
    <div onClick={() => setFlipped(!flipped)} className="cursor-pointer rounded-xl border bg-white p-6 shadow">
      <div dangerouslySetInnerHTML={{ __html: marked.parse(flipped ? back : front) as string }} />
      <p className="mt-2 text-xs text-slate-400">Click to flip</p>
    </div>
  );
}
