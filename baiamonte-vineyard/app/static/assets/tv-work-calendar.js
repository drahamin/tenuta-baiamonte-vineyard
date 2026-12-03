const workCalendarClock=new Intl.DateTimeFormat('en-GB',{
  timeZone:'Europe/Rome',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'
});
const workCalendarMonthName=new Intl.DateTimeFormat('en-GB',{month:'long',year:'numeric',timeZone:'UTC'});
const workCalendarShortDate=new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});

function workCalendarLocal(value){
  const raw=String(value||'');
  if(!/^\d{4}-\d{2}-\d{2}/.test(raw))return '';
  if(!/(Z|[+-]\d{2}:\d{2})$/i.test(raw))return raw.replace(' ','T');
  const instant=new Date(raw);
  if(!Number.isFinite(+instant))return '';
  const parts=Object.fromEntries(workCalendarClock.formatToParts(instant).map(({type,value})=>[type,value]));
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}`;
}

function workCalendarDay(value,offset=0){
  const date=new Date(`${value.slice(0,10)}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate()+offset);
  return date.toISOString().slice(0,10);
}

function workCalendarItem(title,kind,startValue,endValue,allDay=false,exclusiveEnd=false){
  const start=workCalendarLocal(startValue),end=workCalendarLocal(endValue);
  if(!start||!title)return null;
  const day=start.slice(0,10);
  const endDay=end&&end.slice(0,10)>day
    ?workCalendarDay(end,exclusiveEnd||(end.slice(11,19)==='00:00:00'&&!allDay)?-1:0):day;
  return {title,kind,day,endDay,start:allDay?day:start,end,timed:!allDay&&start.length>10};
}

function workCalendarEntries(items){
  const seen=new Set();
  return items.filter(Boolean).filter(item=>{
    const key=JSON.stringify([item.title.toLowerCase().replace(/\s+/g,' ').trim(),item.start,item.endDay]);
    if(seen.has(key))return false;
    seen.add(key);
    return true;
  }).sort((a,b)=>a.day.localeCompare(b.day)||Number(a.timed)-Number(b.timed)||a.start.localeCompare(b.start));
}

function workCalendarMonth(date,items){
  const first=new Date(`${date.slice(0,7)}-01T00:00:00Z`);
  const next=new Date(first);
  next.setUTCMonth(next.getUTCMonth()+1);
  const start=first.toISOString().slice(0,10),nextStart=next.toISOString().slice(0,10);
  const lead=(first.getUTCDay()+6)%7;
  const length=Math.ceil((Math.round((next-first)/86400000)+lead)/7)*7;
  const days=Array.from({length},(_,index)=>{
    const day=workCalendarDay(start,index-lead);
    const events=items.filter(item=>item.day<=day&&item.endDay>=day);
    const timed=events.filter(item=>item.timed&&item.end>item.start).sort((a,b)=>a.start.localeCompare(b.start));
    const conflict=timed.some((item,i)=>timed.slice(0,i).some(other=>other.end>item.start));
    return {day,events,conflict,inMonth:day>=start&&day<nextStart};
  });
  return {first,next,start,nextStart,days};
}

function workCalendarMarkup(month,today,presence,capacity){
  const headers=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(day=>`<span class="tv-month-weekday">${day}</span>`).join('');
  const cells=month.days.map(({day,events,conflict,inMonth},i)=>{
    const evidence=presence[day]||{},overflow=events.length>capacity;
    const chips=events.slice(0,overflow?capacity-1:capacity).map(item=>{
      const continuation=day!==item.day,span=item.endDay>item.day;
      const time=item.timed&&!continuation?item.start.slice(11,16):'';
      return `<div class="tv-month-event kind-${item.kind}${span?' spans-days':''}" title="${esc(item.title)}"><span>${esc(time||(continuation?'↤':''))}</span><b>${esc(item.title)}</b>${day<item.endDay?'<i aria-hidden="true">↦</i>':''}</div>`;
    }).join('');
    const green=evidence.presence?'<i class="tv-calendar-dot presence" title="Estate presence detected" role="img" aria-label="Estate presence detected"></i>':'';
    const giancarloLabel=evidence.giancarlo_source==='vehicle'?'Giancarlo · confirmed Golf sighting':'Giancarlo detected';
    const blue=evidence.giancarlo?`<i class="tv-calendar-dot giancarlo" title="${giancarloLabel}" role="img" aria-label="${giancarloLabel}"></i>`:'';
    return `<div class="tv-month-day${inMonth?'':' outside'}${day===today?' today':''}${i%7>=5?' weekend':''}${conflict?' conflict':''}">
      <div class="tv-month-day-head"><time datetime="${day}">${Number(day.slice(8))}</time>${green}${blue}
      ${conflict?'<span class="tv-month-overlap">Overlap</span>':events.length>1?`<span class="tv-month-count">${events.length}</span>`:''}</div>
      <div class="tv-month-events">${chips}${overflow?`<div class="tv-month-more">+${events.length-capacity+1} more</div>`:''}</div></div>`;
  }).join('');
  return headers+cells;
}

function renderWorkCalendar({today,items,attention,connected},presence,capacity){
  const month=workCalendarMonth(today,items);
  const next=workCalendarMonth(month.nextStart,items);
  const overlapDays=month.days.filter(day=>day.inMonth&&day.conflict).length;
  $('tvWorkMonth').textContent=workCalendarMonthName.format(month.first);
  $('tvWorkMonthGrid').style.setProperty('--work-weeks',month.days.length/7);
  $('tvWorkMonthGrid').innerHTML=workCalendarMarkup(month,today,presence,capacity);
  $('tvWorkCalendarSource').textContent=connected?'':'Shared calendar unavailable';
  $('tvWorkAttention').innerHTML=attention.slice(0,3).map(item=>{
    const label=item.day<today&&item.day?'Overdue':item.day===today?'Today':item.day?workCalendarShortDate.format(new Date(item.day)):'Unscheduled';
    return `<div class="tv-work-callout"><span>${esc(label)}</span><b>${esc(item.title)}</b></div>`;
  }).join('')||'<p class="tv-work-clear">No overdue or high-priority work.</p>';
  $('tvWorkOverlapDays').textContent=overlapDays?`${overlapDays} ${overlapDays===1?'day':'days'} with timed overlaps`:'No timed overlaps this month';
  $('tvWorkNextMonth').textContent=workCalendarMonthName.format(next.first);
  $('tvWorkNextGrid').innerHTML=next.days.map(({day,events,inMonth})=>{
    const kinds=[...new Set(events.map(item=>item.kind))];
    return `<span class="${inMonth?'':'outside'}"><b>${Number(day.slice(8))}</b>${inMonth?`<i>${kinds.map(kind=>`<em class="kind-${kind}"></em>`).join('')}</i>`:''}</span>`;
  }).join('');
  const nextItem=items.find(item=>item.day>=month.nextStart);
  $('tvWorkNextItem').textContent=nextItem?`${workCalendarShortDate.format(new Date(nextItem.day))} · ${nextItem.title}`:'No dated items ahead';
}
