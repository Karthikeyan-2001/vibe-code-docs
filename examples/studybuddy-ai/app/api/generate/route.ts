import { NextResponse } from "next/server";
import OpenAI from "openai";
import { supabaseAdmin } from "@/lib/supabase/admin";

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

export async function POST(req: Request) {
  const { notes, title, userId } = await req.json();

  const completion = await openai.chat.completions.create({
    model: "gpt-4o-mini",
    messages: [
      { role: "system", content: "Turn the notes into 10 flashcards. Reply as JSON: {\"cards\":[{\"front\":\"\",\"back\":\"\"}]}" },
      { role: "user", content: notes },
    ],
    response_format: { type: "json_object" },
  });
  const { cards } = JSON.parse(completion.choices[0].message.content || "{\"cards\":[]}");

  const { data: deck } = await supabaseAdmin.from("decks").insert({ title, user_id: userId }).select().single();
  await supabaseAdmin.from("cards").insert(cards.map((c: any) => ({ ...c, deck_id: deck.id })));

  return NextResponse.json({ deckId: deck.id });
}
