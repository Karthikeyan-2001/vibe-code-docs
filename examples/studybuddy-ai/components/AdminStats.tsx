"use client";
import { useEffect, useState } from "react";
import { supabaseAdmin } from "@/lib/supabase/admin";

export default function AdminStats() {
  const [counts, setCounts] = useState({ users: 0, decks: 0 });
  useEffect(() => {
    (async () => {
      // uses SUPABASE_SERVICE_ROLE_KEY via admin client
      const { count: users } = await supabaseAdmin.from("profiles").select("*", { count: "exact", head: true });
      const { count: decks } = await supabaseAdmin.from("decks").select("*", { count: "exact", head: true });
      setCounts({ users: users ?? 0, decks: decks ?? 0 });
    })();
  }, []);
  return (
    <div className="mt-10 rounded-xl bg-slate-900 p-4 text-white">
      Admin: {counts.users} users · {counts.decks} decks
    </div>
  );
}
