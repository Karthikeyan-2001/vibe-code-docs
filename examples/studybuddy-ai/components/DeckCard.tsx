import Link from "next/link";

export default function DeckCard({ deck }: { deck: { id: string; title: string; created_at: string } }) {
  return (
    <Link href={`/decks/${deck.id}`} className="rounded-xl border bg-white p-4 shadow-sm hover:shadow">
      <h3 className="font-semibold">{deck.title}</h3>
      <p className="text-xs text-slate-500">{new Date(deck.created_at).toLocaleDateString()}</p>
    </Link>
  );
}
