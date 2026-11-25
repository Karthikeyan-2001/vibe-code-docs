import { getServerSupabase } from "@/lib/supabase/server";
import Flashcard from "@/components/Flashcard";

export default async function DeckPage({ params }: { params: { id: string } }) {
  const supabase = getServerSupabase();
  const { data: deck } = await supabase.from("decks").select("title").eq("id", params.id).single();
  const { data: cards } = await supabase.from("cards").select("id, front, back").eq("deck_id", params.id);

  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="text-2xl font-bold">{deck?.title}</h1>
      <div className="mt-6 space-y-4">
        {cards?.map((c) => <Flashcard key={c.id} front={c.front} back={c.back} />)}
      </div>
    </main>
  );
}
