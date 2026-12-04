function estatePresenceMarkup(payload,prefix){
  const labels={on_site:'On site',recent_person:'Seen on estate',vehicle:'Car on site',
    earlier_person:'Seen',earlier_vehicle:'Car seen',earlier_exit:'Car left',earlier_inferred_exit:''};
  const esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const timeFormat=new Intl.DateTimeFormat([], {hour:'2-digit',minute:'2-digit',timeZone:'Europe/Rome'});
  const badges=(rows,total)=>rows.map(person=>{
    const initials=String(person.name||'').split(/\s+/).slice(0,2).map(word=>word.charAt(0)).join('').toUpperCase();
    const avatar=/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(person.avatar||'')
      ? `<img src="${person.avatar}" alt="" width="96" height="96">`:'';
    const time=Date.parse(person.at),wifiConnected=Date.parse(person.wifi_connected_at),gpsConfirmed=Date.parse(person.gps_confirmed_at);
    const phoneEvidence=[
      Number.isFinite(wifiConnected)?`Baiamonte Wi-Fi ${timeFormat.format(wifiConnected)}`:'',
      Number.isFinite(gpsConfirmed)?`GPS confirmed ${timeFormat.format(gpsConfirmed)}`:'',
    ].filter(Boolean).join(' · ');
    const label=phoneEvidence||(person.eufy?'Eufy sighting':(labels[person.status]??'Seen'));
    const sightings=Number(person.eufy_sightings)||0;
    const count=sightings>0?`<span class="${prefix}-presence-count" title="${sightings} Eufy sightings today">${sightings}</span>`:'';
    const arrival=Date.parse(person.arrived_at),departure=Date.parse(person.departed_at);
    const inferredDeparture=Date.parse(person.inferred_departed_at);
    const parkingArrival=Date.parse(person.parking_arrived_at),parkingDeparture=Date.parse(person.parking_departed_at);
    const gateTimes=[Number.isFinite(arrival)?`Arrived ${timeFormat.format(arrival)}`:Number.isFinite(parkingArrival)?`Reached parking ${timeFormat.format(parkingArrival)}`:'',
      Number.isFinite(departure)?`Left ${timeFormat.format(departure)}`:Number.isFinite(parkingDeparture)?`Left parking ${timeFormat.format(parkingDeparture)}`:Number.isFinite(inferredDeparture)?`Likely left with ${person.inferred_departed_with} ${timeFormat.format(inferredDeparture)}`:''].filter(Boolean).join(' · ');
    const gateEvidence=[['arrival','Arrival'],['departure','Departure']].flatMap(([key,label])=>
      (person.gate_evidence?.[key]||[]).map(item=>{
        const captured=Date.parse(item.at);
        return Number.isFinite(captured)?`${label} · ${item.camera} ${timeFormat.format(captured)}`:'';
      }).filter(Boolean));
    const gateDetails=prefix==='today'&&gateEvidence.length
      ?`<details><summary>Gate evidence</summary>${gateEvidence.map(item=>`<small>${esc(item)}</small>`).join('')}</details>`:'';
    const first=Date.parse(person.first_seen_at),last=Date.parse(person.last_seen_at);
    const minutes=Math.floor((last-first)/60000);
    const duration=minutes>=60?`${Math.floor(minutes/60)}h ${minutes%60}m`:`${minutes}m`;
    const sightingTimes=Number.isFinite(first)&&Number.isFinite(last)
      ?`First ${timeFormat.format(first)} · Last ${timeFormat.format(last)}${minutes>0?' · '+duration:''}`:'';
    const detail=[person.primary_vehicle?'Primary car':'',label,person.vehicle,person.status!=='on_site'&&!Number.isFinite(inferredDeparture)&&Number.isFinite(time)?timeFormat.format(time):''].filter(Boolean).join(' · ');
    return `<div class="${prefix}-presence-person" title="${esc([person.name,detail,gateTimes,sightingTimes,...gateEvidence].filter(Boolean).join(' · '))}"><span class="${prefix}-presence-portrait"><span class="${prefix}-presence-avatar" aria-hidden="true">${esc(initials)}${avatar}</span>${count}</span><div><b>${esc(person.name)}</b><small>${esc(detail)}</small>${gateTimes?`<small>${esc(gateTimes)}</small>`:''}${sightingTimes?`<small class="${prefix}-presence-sighting-times">${esc(sightingTimes)}</small>`:''}${gateDetails}</div></div>`;
  }).join('')+(total>rows.length?`<span class="${prefix}-presence-more">+${total-rows.length}</span>`:'');
  const current=payload.current||[],earlier=payload.earlier||[];
  const now=current.length?badges(current,payload.counts?.current):`<span class="${prefix}-presence-empty">No current presence reported</span>`;
  const history=earlier.length?`<div class="${prefix}-presence-group ${prefix}-presence-earlier"><span>Earlier today</span><div>${badges(earlier,payload.counts?.earlier)}</div></div>`:'';
  const cameraActivity=(payload.camera_activity||[]).map(item=>{
    const time=Date.parse(item.at);
    return `<small>${esc(item.name)}${Number.isFinite(time)?' · '+timeFormat.format(time):''}</small>`;
  }).join('');
  const areas=cameraActivity
    ? `<div class="${prefix}-presence-group ${prefix}-presence-camera"><span>Person detected by Eufy</span><div>${cameraActivity}</div></div>`:'';
  const latest=prefix==='today'&&!current.length
    ? `<div class="today-presence-idle">${now}</div>`
    : `<div class="${prefix}-presence-group ${prefix}-presence-current"><span>Latest activity</span><div>${now}</div></div>`;
  return latest+history+areas;
}
