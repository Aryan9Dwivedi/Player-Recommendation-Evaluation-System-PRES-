export async function fetchRoster(team: string) {
  const res = await fetch(
    `http://127.0.0.1:8000/roster/${encodeURIComponent(team)}`
  );
  if (!res.ok) {
    throw new Error(`Roster fetch failed: ${res.status}`);
  }
  return res.json(); // { team, players: [...] }
}
