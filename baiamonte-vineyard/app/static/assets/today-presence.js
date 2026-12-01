let todayPresenceChecked = 0;
let todayPresencePending = false;

async function refreshTodayPresence() {
  const card = $('todayPresence');
  const status = $('todayPresenceStatus');
  const people = $('todayPresencePeople');
  if (!state.session?.permissions?.admin || !$('view-today')?.classList.contains('active')) return;
  if (document.hidden || todayPresencePending) return;

  card.hidden = false;
  if (Date.now() - todayPresenceChecked > 180000) {
    people.replaceChildren();
    status.textContent = 'Checking presence…';
  }
  todayPresencePending = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch('api/v1/estate-presence', {cache: 'no-store', signal: controller.signal});
    if (response.status === 401 || response.status === 403) {
      card.hidden = true;
      people.replaceChildren();
      todayPresenceChecked = 0;
      return;
    }
    if (!response.ok) throw new Error('Presence feed unavailable');
    const payload = await response.json();
    const checked = Date.parse(payload.checked_at);
    if (!Number.isFinite(checked) || Date.now() - checked > 180000) throw new Error('Presence feed expired');
    todayPresenceChecked = checked;
    people.innerHTML = estatePresenceMarkup(payload, 'today');
    const time = new Intl.DateTimeFormat([], {
      hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Rome',
    }).format(checked);
    status.textContent = `Updated ${time}`;
  } catch {
    if (Date.now() - todayPresenceChecked > 180000) people.replaceChildren();
    status.textContent = people.childElementCount ? 'Last update shown · Refresh delayed' : 'Presence temporarily unavailable';
  } finally {
    clearTimeout(timeout);
    todayPresencePending = false;
  }
}

document.addEventListener('visibilitychange', () => { if (!document.hidden) void refreshTodayPresence(); });
setInterval(refreshTodayPresence, 60000);
