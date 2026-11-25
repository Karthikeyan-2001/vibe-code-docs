create table public.profiles (
  id uuid primary key references auth.users on delete cascade,
  plan text not null default 'free',
  is_admin boolean not null default false,
  created_at timestamptz default now()
);
alter table public.profiles enable row level security;
create policy "own profile" on public.profiles for select using (auth.uid() = id);

create table public.decks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.profiles(id) on delete cascade,
  title text not null,
  created_at timestamptz default now()
);
alter table public.decks enable row level security;
create policy "own decks" on public.decks for select using (auth.uid() = user_id);

create table public.cards (
  id uuid primary key default gen_random_uuid(),
  deck_id uuid references public.decks(id) on delete cascade,
  front text not null,
  back text not null
);

-- auto-create a profile when a user signs up
create function public.handle_new_user() returns trigger as $$
begin
  insert into public.profiles (id) values (new.id);
  return new;
end;
$$ language plpgsql security definer;
create trigger on_auth_user_created after insert on auth.users
  for each row execute procedure public.handle_new_user();
