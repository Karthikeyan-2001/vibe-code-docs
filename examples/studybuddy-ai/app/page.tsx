import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl p-10 text-center">
      <h1 className="text-5xl font-bold">Study smarter with AI flashcards</h1>
      <p className="mt-4 text-lg">Paste your notes. Get a deck in seconds.</p>
      <div className="mt-8 flex justify-center gap-4">
        <Link href="/login" className="btn-primary">Get started free</Link>
        <Link href="/pricing" className="btn-secondary">Pricing</Link>
      </div>
    </main>
  );
}
