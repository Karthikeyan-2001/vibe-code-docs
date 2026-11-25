import { getServerSupabase } from "@/lib/supabase/server";
import DeckCard from "@/components/DeckCard";
import GenerateForm from "@/components/GenerateForm";
import AdminStats from "@/components/AdminStats";

export default async function Dashboard() {
  const supabase = getServerSupabase();
  const { data: { user } } = await supabase.auth.getUser();
  const { data: profile } = await supabase.from("profiles").select("plan, is_admin").eq("id", user!.id).single();
  const { data: decks } = await supabase.from("decks").select("id, title, created_at").order("created_at", { ascending: false });

  return (
    <main className="mx-auto max-w-5xl p-8">
      <h1 className="text-3xl font-bold">Your decks</h1>
      <p className="text-sm text-slate-500">Plan: {profile?.plan ?? "free"}</p>
      <GenerateForm plan={profile?.plan ?? "free"} />
      <div className="mt-8 grid grid-cols-3 gap-4">
        {decks?.map((d) => <DeckCard key={d.id} deck={d} />)}
      </div>
      {profile?.is_admin && <AdminStats />}
    </main>
  );
}
