const $=id=>document.getElementById(id),esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])),fmt=value=>value==null?'—':Number(value).toLocaleString(undefined,{maximumFractionDigits:1});
document.documentElement.classList.toggle('android-display',/Android/i.test(navigator.userAgent));
function weatherScene(condition,wind){const value=String(condition||'').toLowerCase().replace(/_/g,'-');if(/lightning|thunder/.test(value))return'storm';if(/pouring|heavy-rain/.test(value))return'pouring';if(/snowy-rainy|sleet|freezing-rain/.test(value))return'sleet';if(/hail/.test(value))return'hail';if(/snow/.test(value))return'snow';if(/drizzle|light-rain/.test(value))return'drizzle';if(/rain|shower/.test(value))return'rain';if(/fog|mist|haze/.test(value))return'fog';if(/partly-cloud/.test(value))return'partly-cloudy';if(/cloud|overcast/.test(value))return'cloudy';if(/clear-night|night/.test(value))return'clear-night';if(/sun|clear/.test(value))return'clear';return Number(wind)>=25?'windy':''}
function weatherIcon(scene){return{storm:'⚡',pouring:'☂',rain:'☂',drizzle:'☂',sleet:'◈',hail:'◆',snow:'❄',fog:'≋',cloudy:'☁','partly-cloudy':'◒','clear-night':'☾',clear:'☀',windy:'≈'}[scene]||'◌'}
function applyWeatherScene(node,scene,wind,baseClass){if(!node)return;node.className=`weather-motion ${baseClass} ${scene}`.trim();window.BaiamonteWeatherEffects?.apply(node,scene,{windKph:Number(wind)||0,large:true});const screenNode=node.closest('.screen');if(screenNode){[...screenNode.classList].filter(name=>name.startsWith('weather-scene-')).forEach(name=>screenNode.classList.remove(name));if(scene)screenNode.classList.add(`weather-scene-${scene}`)}}
function tvWeatherMotion(condition,wind){const scene=weatherScene(condition,wind);applyWeatherScene($('tvWeatherPageMotion'),scene,wind,'tv-weather-motion tv-weather-page-motion');return scene}
function vesselType(type,stage){const physical=String(type||'').toLowerCase(),value=`${physical} ${stage||''}`.toLowerCase();if(/demijohn|demijon|damigiana|carboy/.test(physical))return'demijohn';if(/barrel|barrique|tonneau|oak/.test(physical))return'barrel';if(/amphora|anfora|clay/.test(physical))return'amphora';if(/press|receiv/.test(physical))return'press';if(/bin|crate|harvest/.test(physical))return'bin';if(/ferment/.test(physical))return'fermenter';if(/age|aging|maturation/.test(physical))return'aging';if(/other|custom|unknown/.test(physical))return'other';if(physical)return'tank';if(/press/.test(value))return'press';if(/ferment/.test(value))return'fermenter';if(/age|aging|maturation|settling/.test(value))return'aging';return'tank'}
function cellarStageClass(stage){const value=String(stage||'').toLowerCase();if(/ferment|macerat/.test(value))return'fermenting';if(/age|aging|matur|elevage/.test(value))return'aging';if(/sett|clarif|rack|stabil/.test(value))return'settling';if(/transfer|press|pump|fill|drain/.test(value))return'transfer';return'resting'}
const tvPreferenceKey='baiamonte-tv-controls';function loadTvPreferences(){try{return JSON.parse(localStorage.getItem(tvPreferenceKey)||'{}')}catch(_error){return{}}}function saveTvPreferences(){try{localStorage.setItem(tvPreferenceKey,JSON.stringify(tvPreferences))}catch(_error){}}
let tvPreferences=loadTvPreferences(),screen=0,paused=false,timer,refreshTimer,cycleSeconds=25,refreshSeconds=120,cameraRefreshSeconds=300,configuredCycleSeconds=25,configuredMapBrightness=125,displayTimeZone='Europe/Rome',year=Number(new Intl.DateTimeFormat('en',{year:'numeric',timeZone:displayTimeZone}).format(new Date())),refreshInFlight=false,pendingDisplayData=null,cameraRefreshInFlight=false,remoteFeedbackTimer,lastRemoteAction='',lastRemoteAt=0,todayMarkerPulse=0;const remoteKeysDown=new Set(),cameraScreens=[3,4,12,13,14],cameraPageNext={3:0,4:0,12:0,13:0,14:0},cameraFailureState=new Map(),configuredMapZoom={adsb:0,ais:0,weather:2},mapZoomOverride={adsb:null,ais:null,weather:null};
const tvPageSet=document.documentElement.dataset.pageSet==='estate-default'?'estate-default':'original';
const tvSessionKey=`baiamonte-tv:${document.documentElement.dataset.displayDevice||'unassigned'}:${tvPageSet}`;
function readTvSession(key){
  try{return JSON.parse(sessionStorage.getItem(`${tvSessionKey}:${key}`))}
  catch(_error){return null}
}
function writeTvSession(key,value){
  try{sessionStorage.setItem(`${tvSessionKey}:${key}`,JSON.stringify(value));return true}
  catch(_error){return false}
}
let initialTvView=readTvSession('view');
function saveTvView(){writeTvSession('view',{screen,paused})}
function reloadForTvVersion(currentVersion){
  const loadedVersion=document.querySelector('meta[name="baiamonte-version"]')?.content;
  if(!loadedVersion||!currentVersion)return false;
  const previousAttempt=readTvSession('version-reload');
  if(loadedVersion===currentVersion){
    if(previousAttempt)writeTvSession('version-reload',null);
    return false;
  }
  const attempt=`${loadedVersion}:${currentVersion}`;
  if(previousAttempt===attempt||!writeTvSession('version-reload',attempt))return false;
  location.reload();
  return true;
}
function applyTvPageSet(){
  const badge=$('tvPageSetBadge');if(badge)badge.textContent=tvPageSet==='estate-default'?'ESTATE DEFAULT':'ORIGINAL';
  if(tvPageSet!=='estate-default')return;
  const order=[0,7,1,2,8,3,4,12,13,14,9,10,5,6,11],main=document.querySelector('main'),nav=document.querySelector('nav');
  order.forEach(id=>{const page=document.querySelector(`.screen[data-screen="${id}"]`),button=document.querySelector(`nav [data-go="${id}"]`);if(page)main.appendChild(page);if(button)nav.appendChild(button)});
  const names={0:'Estate now',7:'Work',1:'Vintage',2:'Field pressure',8:'Cellar',3:'Cameras 1',4:'Cameras 2',12:'Inside',13:'Buildings',14:'Spaces',9:'Weather',10:'Etna',5:'ADS-B',6:'AIS',11:'Updates'};
  Object.entries(names).forEach(([id,name])=>{const button=document.querySelector(`nav [data-go="${id}"]`);if(button)button.textContent=name});
}
applyTvPageSet();
function connectTvKioskIdentity(){
  const identity=$('tvKioskIdentity');
  if(!identity)return;
  let source,previous;
  function sync(){
    const badge=$('rahamin-kiosk-id');
    if(badge!==source){
      observer.disconnect();
      observer.observe(document.body,{childList:true});
      if(badge)observer.observe(badge,{childList:true,subtree:true,characterData:true});
      source=badge;
    }
    const label=badge?.textContent.trim()||'';
    if(label===previous)return;
    previous=label;
    const parts=label.split(' · ');
    const address=/^\d{1,3}(?:\.\d{1,3}){3}$/.test(parts[parts.length-1])?parts.pop():'';
    const deviceId=parts.length>1&&/^[A-F0-9]{8}$/i.test(parts[parts.length-1])?parts.pop():'';
    $('tvKioskName').textContent=parts.join(' · ');
    $('tvKioskDeviceId').textContent=deviceId;
    $('tvKioskAddress').textContent=address;
    identity.title=label;
    identity.hidden=!label;
    document.body.classList.toggle('tv-kiosk-identity-integrated',Boolean(label));
  }
  const observer=new MutationObserver(sync);
  sync();
}
connectTvKioskIdentity();
const trafficRefreshInFlight={adsb:false,ais:false};
const samsungTv=/Tizen|SMART-TV|SamsungBrowser/i.test(navigator.userAgent);if(samsungTv)document.documentElement.classList.add('samsung-tv');
const get=async path=>{const url=new URL(path,location.href);url.searchParams.set('_live',String(Date.now()));const response=await fetch(`${url.pathname}${url.search}`,{cache:'no-store'});if(!response.ok)throw new Error(response.status);return response.json()};
function setDisplayTimeZone(value){try{new Intl.DateTimeFormat('en',{timeZone:value}).format();displayTimeZone=value||'Europe/Rome'}catch(_error){displayTimeZone='Europe/Rome'}year=Number(new Intl.DateTimeFormat('en',{year:'numeric',timeZone:displayTimeZone}).format(new Date()))}
function clock(){const now=new Date(),hour=Number(new Intl.DateTimeFormat('en',{hour:'2-digit',hourCycle:'h23',timeZone:displayTimeZone}).format(now));$('clock').textContent=now.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone});$('date').textContent=now.toLocaleDateString([],{weekday:'long',day:'numeric',month:'long',year:'numeric',timeZone:displayTimeZone});$('welcome').textContent=`Good ${hour<12?'morning':hour<18?'afternoon':'evening'} at Baiamonte`}
function metric(label,value,note=''){return `<article class="metric"><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(note)}</small></article>`}
function tvStatusName(item,group){const service={database:'DB',weather:'Weather',ai:'AI',gmail:'Mail',publisher:'Website',processing:'Processing',errors:'Errors'};if(service[item.code])return service[item.code];let name=String(item.name||item.code||'Status').replace(/\b(Tenuta\s+)?Baiamonte\b/ig,'').replace(/\s*[·|–-]\s*/g,' ').replace(/\s+/g,' ').trim();if(group==='network'){const port=name.match(/port\s*(\d+)/i)?.[1];if(/external ip/i.test(name))return'WAN IP';if(/online detection/i.test(name))return port?`WAN ${port} check`:'WAN check';if(/internet link/i.test(name))return port?`WAN ${port}`:'WAN';if(/lan status/i.test(name))return port?`LAN ${port}`:'LAN';if(/device status|main router|router main|gateway/i.test(name))return'Router';name=name.replace(/access point/ig,'AP').replace(/\b(router|network|sensor|status)\b/ig,'').trim()}if(!name)return group==='network'?'Network':'Status';return name.length>13?`${name.slice(0,12).trim()}…`:name}
function tvStatusValue(item,group){if(item.short_value)return item.short_value;const detail=String(item.detail||'');if(group==='power'){const reading=detail.match(/-?[\d,.]+\s*(?:k?W|%)/i)?.[0];return reading?reading.replace(/\s+/g,''):item.state==='off'?'—':item.state==='red'?'Check':'On'}if(group==='network'){if(/unavailable|unknown|not detected/i.test(detail))return'Down';if(/\boff\b|not_home|disconnected/i.test(detail))return'Off';return'On'}const values={database:'On',weather:item.state==='green'?'Live':'Check',ai:item.state==='green'?'Ready':'Check',gmail:item.state==='green'?((detail.match(/Every\s+(\d+)\s+min/i)?.[1]||'On')+'m'):'Off',publisher:item.state==='green'?'Synced':item.state==='off'?'Off':'Check',processing:item.state==='off'?'Paused':Number(item.active_count||0)?'Running':'Idle',errors:Number(item.error_count||0)?`${Number(item.error_count)} open`:'Clear'};return values[item.code]||item.state}
function tvLight(item,group){return `<div class="tv-system-light ${esc(item.state)} ${esc(group)}" title="${esc(`${item.name||item.code}: ${item.detail||''}`)}"><i></i><span><b>${esc(tvStatusName(item,group))}</b><small>${esc(tvStatusValue(item,group))}</small></span></div>`}
function tvStatusSummary(items,group,label){const rows=items||[],problem=rows.filter(item=>!['green','off'].includes(String(item.state||'').toLowerCase())),online=rows.filter(item=>String(item.state||'').toLowerCase()==='green').length,worst=problem.some(item=>item.state==='red')?'red':problem.length?'amber':rows.length?'green':'off',summary={code:label.toLowerCase(),name:label,state:worst,detail:rows.length?`${online}/${rows.length} healthy`:'Not configured',short_value:rows.length?`${online}/${rows.length}`:'—'};return [summary,...problem.slice(0,2)]}
let tvUrgentFindings=[],tvUrgentRotationIndex=0;
function urgentKind(item){const value=`${item.alert_type||''} ${item.source_id||''} ${item.title||''}`.toLowerCase();if(/earthquake|seismic/.test(value))return'earthquake';if(/etna|volcan|ash/.test(value))return'etna';if(/cistern/.test(value))return'cistern';return'general'}
function urgentVisual(finding){const kind=finding.kind||'general';if(kind==='cistern'&&finding.picture)return finding.picture;if(kind==='earthquake')return'<span class="tv-seismic-mark" aria-hidden="true"><i></i><b></b><em></em></span>';if(kind==='etna')return'<span class="tv-etna-mark" aria-hidden="true"><i></i><b></b><em></em></span>';return'<img src="assets/baiamonte-logo.png" alt="Tenuta Baiamonte">'}
function drawTvUrgentFindings(){const node=$('tvUrgentFinding'),today=document.querySelector('.screen[data-screen="0"]');if(!node||!today)return;if(!tvUrgentFindings.length){node.hidden=true;node.replaceChildren();node.className='tv-urgent-finding';today.classList.remove('has-urgent');return}const grouped=new Map;tvUrgentFindings.forEach(item=>{const key=item.kind||'general';if(!grouped.has(key))grouped.set(key,[]);grouped.get(key).push(item)});const visible=[...grouped.values()].map(rows=>rows[tvUrgentRotationIndex%rows.length]).slice(0,3),ticker=[...new Map(tvUrgentFindings.map(item=>[`${item.kind}:${item.title}`,`${item.title} · ${item.message}`])).values()].join('   ◆   '),tickerSeconds=Math.min(240,Math.max(45,Math.round(ticker.length*.68),90));node.className=`tv-urgent-finding tv-urgent-count-${visible.length}`;node.innerHTML=`<div class="tv-urgent-rail">${visible.map(finding=>{const kind=finding.kind||'general',label=finding.active?'ACTIVE':'TODAY';return `<article class="tv-urgent-item urgent-${kind}${finding.active?'':' recent-event'}"><div class="tv-urgent-image urgent-image-${kind}">${urgentVisual(finding)}<i class="tv-urgent-badge">${kind==='earthquake'?'M':kind==='etna'?'▲':'!'}</i></div><div><small>${esc(finding.detail)}</small><h2>${esc(finding.title)}</h2><p>${esc(String(finding.message).slice(0,105))}</p></div><b>${label}</b></article>`}).join('')}</div><div class="tv-urgent-ticker" style="--tv-alert-ticker-seconds:${tickerSeconds}s"><span>${esc(`${ticker}   ◆   ${ticker}`)}</span></div>`;node.hidden=false;today.classList.add('has-urgent')}
function renderTvUrgentFinding(d,dash){const level=d.cistern_level||{},percent=Number(level.level_percent),alerts=(dash.alerts||[]).filter(item=>['critical','warning'].includes(String(item.severity||'').toLowerCase())),findings=alerts.map(item=>{const active=String(item.status||'open').toLowerCase()==='open';return {kind:urgentKind(item),active,title:item.title||'Critical vineyard alert',message:item.message||'Open Vineyard Operations for the full finding.',detail:`${active?String(item.severity||'warning').toUpperCase():'RECENT EVENT'}${item.triggered_at?' · '+new Date(item.triggered_at).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):''}`}});if(!level.stale&&level.level_percent!=null&&Number.isFinite(percent)&&percent<10){const confidence=Number(level.confidence),captured=level.snapshot_captured_at||level.observed_at;let picture=level.snapshot_available?`<img src="api/cistern/snapshot?v=${encodeURIComponent(captured||'latest')}" alt="Latest cistern camera finding" onerror="this.closest('.tv-urgent-image').classList.add('no-image');this.remove()">`:'<img src="assets/baiamonte-logo.png" alt="Tenuta Baiamonte">';findings.push({kind:'cistern',active:true,title:`Cistern low · ${fmt(percent)}%`,message:level.notes||'Protect pumps from running dry and verify the water supply.',detail:`CAMERA FINDING · ${Number.isFinite(confidence)?Math.round(confidence*100)+'% CONFIDENCE':'VERIFY LEVEL'}${captured?' · '+new Date(captured).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):''}`,picture})}const rank={earthquake:0,etna:1,cistern:2,general:3};tvUrgentFindings=findings.sort((a,b)=>(rank[a.kind]??9)-(rank[b.kind]??9));drawTvUrgentFindings()}
function enabledScreens(){return [...document.querySelectorAll('.screen')].filter(node=>!node.hidden).map(node=>Number(node.dataset.screen))}
function wakeTrafficFrame(kind){const frame=$(kind+'TrafficFrame');if(!frame)return;try{frame.contentWindow.dispatchEvent(new Event('resize'));frame.contentDocument.dispatchEvent(new Event('visibilitychange'))}catch(_error){}}
function wakeWeatherFrame(){const frame=$('weatherRadarFrame');if(!frame)return;try{frame.contentWindow.dispatchEvent(new Event('resize'));frame.contentDocument.dispatchEvent(new Event('visibilitychange'))}catch(_error){}}
let mapFrameIdleTimer;
function setManagedFrameSource(frame,url,targetScreen){
  if(!frame)return;
  frame.dataset.src=url;
  const currentSource=frame.getAttribute('src');
  if(currentSource===url||screen!==Number(targetScreen)&&(
    document.documentElement.dataset.lowPower==='true'||currentSource==='about:blank'
  ))return;
  frame.setAttribute('src',url);
}
function manageLowPowerFrames(activeScreen){
  const frames=[...document.querySelectorAll('.app-map-host iframe[data-src]')];
  const active=frames.find(frame=>Number(frame.closest('.screen')?.dataset.screen)===Number(activeScreen));
  const lowPower=document.documentElement.dataset.lowPower==='true';
  const loadedInactive=frames.filter(frame=>frame!==active&&frame.getAttribute('src')!=='about:blank');
  const releaseInactive=()=>{
    mapFrameIdleTimer=undefined;
    for(const frame of loadedInactive)frame.setAttribute('src','about:blank');
  };
  // Keep at most one live map on Pi kiosks, with a short grace period off the map.
  if(lowPower&&active){
    clearTimeout(mapFrameIdleTimer);
    releaseInactive();
  }else if(lowPower&&loadedInactive.length&&mapFrameIdleTimer===undefined){
    mapFrameIdleTimer=setTimeout(releaseInactive,45000);
  }
  if(active&&active.getAttribute('src')!==active.dataset.src)active.setAttribute('src',active.dataset.src);
}
function show(index){const enabled=enabledScreens();screen=enabled.includes(Number(index))?Number(index):(enabled[0]??0);saveTvView();document.body.classList.toggle('tv-communications-active',screen===11);document.body.classList.toggle('tv-work-active',screen===7);document.querySelectorAll('.screen').forEach(node=>node.classList.toggle('active',Number(node.dataset.screen)===screen));document.querySelectorAll('[data-go]').forEach(node=>node.classList.toggle('active',Number(node.dataset.go)===screen));manageLowPowerFrames(screen);if($('tvPageSelect'))$('tvPageSelect').value=String(screen);if(screen!==0&&pendingDisplayData){const payload=pendingDisplayData;pendingDisplayData=null;render(payload)}if(cameraScreens.includes(screen))refreshCameras();if(screen===5){refreshTraffic('adsb');setTimeout(()=>wakeTrafficFrame('adsb'),150)}if(screen===6){refreshTraffic('ais');setTimeout(()=>wakeTrafficFrame('ais'),150)}if(screen===9)setTimeout(wakeWeatherFrame,150);if(screen===2){fitLabSamples();fitResolvedAlerts()}if(screen===7){drawWorkCalendar();refreshWorkCalendarPresence()}redraw();restoreTvFocus()}
function moveScreen(direction){const enabled=enabledScreens(),position=Math.max(0,enabled.indexOf(screen));show(enabled[(position+direction+enabled.length)%enabled.length])}
function schedule(){clearInterval(timer);timer=setInterval(()=>{if(!paused)moveScreen(1)},Math.max(10,cycleSeconds)*1000)}
const tvOverflowListIds={0:['tvTasks','tvNextDecision'],2:['tvAlerts'],8:['tvCellarReadingReview'],9:['tvWeatherStats','tvWeatherForecast'],10:['tvEtnaNotices'],11:['tvRecentCommunications','tvCommunicationReview','tvCommunicationAlerts']},tvOverflowScrollState=new Map();
function replaceTvOverflowList(id,content){
  const node=$(id);if(!node)return;
  const item=tvOverflowScrollState.get(id)||{signature:'',nextAdvance:Date.now()+4500};
  if(item.signature!==content){item.signature=content;node.innerHTML=content;node.scrollTop=0;item.nextAdvance=Date.now()+4500}
  tvOverflowScrollState.set(id,item);
}
function scrollTvOverflowLists(){
  if(document.hidden)return;
  const now=Date.now();
  (tvOverflowListIds[screen]||[]).forEach(id=>{
    const node=$(id),item=tvOverflowScrollState.get(id);if(!node||!item)return;
    const bottom=Math.max(0,node.scrollHeight-node.clientHeight);node.classList.toggle('tv-overflow-scroll',bottom>2);
    if(bottom<=2){node.scrollTop=0;return}
    if(now<item.nextAdvance)return;
    const top=node.getBoundingClientRect().top;
    const next=[...node.children].find(row=>!row.hidden&&row.getBoundingClientRect().top>top+2);
    node.scrollTop=next?Math.min(bottom,node.scrollTop+next.getBoundingClientRect().top-top):0;
    item.nextAdvance=now+(next?5500:3200);
  });
}
function fitResolvedAlerts(){
  const list=$('tvAlerts');
  if(screen!==2||!list.clientHeight)return;
  const history=[...list.querySelectorAll('.tv-alert-resolved')];
  history.forEach(item=>{item.hidden=true});
  for(const item of history){
    item.hidden=false;
    if(list.scrollHeight>list.clientHeight+1){
      item.hidden=true;
      break;
    }
  }
}
function renderIntelligenceAlerts(dashboard){
  const active=(dashboard.alerts||[]).filter(item=>String(item.status||'open').toLowerCase()==='open');
  const dateLabel=value=>value?new Date(value).toLocaleDateString([],{month:'short',day:'numeric',timeZone:displayTimeZone}):'';
  const history=(dashboard.resolved_alerts||[]).map(item=>
    `<div class="row tv-alert-resolved" hidden><div><b>${esc(item.title)}</b></div><time>Resolved ${esc(dateLabel(item.resolved_at))}</time></div>`
  ).join('');
  const open=active.map(item=>row(item.title,item.message,dateLabel(item.triggered_at),item.severity!=='info')).join('');
  $('tvAlertCycleStatus').textContent=active.length?`${active.length} OPEN`:'CLEAR';
  replaceTvOverflowList('tvAlerts',(open||'<div class="empty">No active alerts.</div>')+history);
  fitResolvedAlerts();
}
function tvBatteryMetric(battery={}){
  const {soc_pct:soc,power_w:power,runtime_hours:runtime}=battery;
  const hasCharge=Number.isFinite(soc),hasPower=Number.isFinite(power);
  const gauge=hasCharge?`<div class="tv-battery-gauge" role="meter" aria-label="Battery charge" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${soc}"><i style="width:${soc}%"></i></div>`:'';
  const flow=hasPower?(power>0?`${fmt(power)} W out`:power<0?`${fmt(-power)} W in`:'Idle · 0 W'):'Power unavailable';
  let detail=power<0?'Charging':power===0?'No discharge':power>0?'Runtime unavailable':'Awaiting telemetry';
  if(Number.isFinite(runtime)){
    const minutes=Math.round(runtime*60);
    const duration=minutes<1?'< 1 min':minutes<60?`${minutes} min`:minutes<1440?`${Math.floor(minutes/60)}h ${minutes%60}m`:`${Math.floor(minutes/1440)}d ${Math.floor(minutes%1440/60)}h`;
    detail=`~${duration} left${battery.runtime_basis==='recent_discharge'?' · recent draw':' at this draw'}`;
  }
  if(hasCharge && battery.charge_at && Date.now()-Date.parse(battery.charge_at)>600000)detail+=` · charge ${Math.floor((Date.now()-Date.parse(battery.charge_at))/60000)}m old`;
  return `<article class="metric tv-battery-metric"><span>Battery bank${hasCharge?` · ${fmt(soc)}%`:''}</span><strong>${esc(flow)}</strong>${gauge}<small>${esc(detail)}</small></article>`;
}
function labDecisionBrief(labs={}){
  const samples=labs.samples||[];
  if(!samples.length)return '<div class="empty">No laboratory samples recorded.</div>';
  return samples.map(sample=>{
    const results=sample.results||[],status=sample.review_status||'',flagged=results.some(item=>['high','low','review'].includes(item.flag));
    const pending=Boolean(Number(sample.enologist_approval_required))&&!sample.approved_by&&Boolean(sample.decision_action);
    const review=status!=='closed'&&(Boolean(Number(sample.needs_review))||flagged||['reviewing','decision_needed','unreviewed'].includes(status)||pending);
    const summary=status==='closed'?'Review closed':review?'Review needed':status==='monitoring'?'Monitoring':'No review recorded';
    const sampleDate=new Date(`${sample.lab_date}T12:00:00Z`).toLocaleDateString([],{
      day:'numeric',month:'short',timeZone:displayTimeZone,
      ...(sample.lab_date?.slice(0,4)===String(new Date().getFullYear())?{}:{year:'numeric'}),
    });
    return `<section class="tv-lab-sample ${review?'review':''}" hidden><div><b>${esc(sample.sample_name||sample.sample_type||'Laboratory sample')}</b><span class="tv-lab-meta"><time>${esc(sampleDate)}</time> · <span class="tv-lab-review">${esc(summary)}</span></span></div><p>${results.slice(0,3).map(item=>`<span>${esc(item.analyte_name)} <strong>${esc(item.numeric_value==null?item.text_value||'—':fmt(item.numeric_value))} ${esc(item.unit||'')}</strong></span>`).join('')||'<span>No measured results recorded</span>'}${results.length>3?`<span>+${results.length-3} results</span>`:''}</p>${sample.decision_action&&!pending?`<small>${esc(sample.decision_action)}</small>`:''}${sample.next_check_at?`<small>Next check ${esc(communicationTime(sample.next_check_at))}</small>`:''}</section>`;
  }).join('');
}
function fitLabSamples(){
  if(screen!==2)return;
  const list=$('tvLabs'),count=$('tvLabDate');
  if(!list.clientHeight)return;
  const cards=[...list.querySelectorAll('.tv-lab-sample')];
  count.textContent=cards.length?`0 OF ${cards.length} SHOWN`:'';
  const bottom=list.getBoundingClientRect().bottom;
  list.scrollTop=0;
  cards.forEach(card=>{card.hidden=true});
  let visible=0;
  for(const card of cards){
    card.hidden=false;
    if(card.getBoundingClientRect().bottom>bottom){
      card.hidden=true;
      break;
    }
    visible++;
  }
  count.textContent=visible<cards.length?`${visible} OF ${cards.length} SHOWN`:visible?`${visible} ${visible===1?'SAMPLE':'SAMPLES'}`:'';
}
function setPaused(value){paused=Boolean(value);saveTvView();$('pause').textContent=paused?'▶':'Ⅱ';$('pause').setAttribute('aria-label',paused?'Resume rotation':'Pause rotation');$('pause').title=paused?'Resume rotation':'Pause rotation'}
function setMapBrightness(value,persist=false){const normalized=Math.min(180,Math.max(80,Number(value)||125));document.documentElement.style.setProperty('--traffic-map-brightness',String(normalized/100));$('tvBrightness').value=String(normalized);$('tvBrightnessValue').textContent=`${normalized}%`;if(persist){tvPreferences.mapBrightness=normalized;saveTvPreferences()}}
function setCycleSeconds(value,persist=false){cycleSeconds=Math.min(120,Math.max(10,Number(value)||25));$('tvCycle').value=String(cycleSeconds);$('tvCycleValue').textContent=`${cycleSeconds} sec`;schedule();if(persist){tvPreferences.cycleSeconds=cycleSeconds;saveTvPreferences()}}
function syncPageOptions(){const select=$('tvPageSelect'),buttons=[...document.querySelectorAll('nav [data-go]')].filter(button=>!button.hidden);select.innerHTML=buttons.map(button=>`<option value="${esc(button.dataset.go)}">${esc(button.textContent.trim())}</option>`).join('');select.value=String(screen)}
function toggleControlPanel(force){const panel=$('tvControlPanel'),open=force==null?panel.hidden:Boolean(force);panel.hidden=!open;$('controlToggle').setAttribute('aria-expanded',String(open));if(open){syncPageOptions();$('tvPageSelect').focus()}}
function resetLocalControls(){tvPreferences={};try{localStorage.removeItem(tvPreferenceKey)}catch(_error){}setMapBrightness(configuredMapBrightness);setCycleSeconds(configuredCycleSeconds);setPaused(false)}
function remoteFeedback(label){const node=$('tvRemoteFeedback');if(!node)return;node.textContent=label;node.hidden=false;clearTimeout(remoteFeedbackTimer);remoteFeedbackTimer=setTimeout(()=>node.hidden=true,1400)}
function currentPageName(){return document.querySelector(`nav [data-go="${screen}"]`)?.textContent?.trim()||`Page ${screen+1}`}
function restoreTvFocus(){if(!$('tvControlPanel')?.hidden)return;try{document.body.focus({preventScroll:true})}catch(_error){document.body.focus()}}
function activeMapKind(){return({5:'adsb',6:'ais',9:'weather'})[screen]||''}
function adjustActiveMapZoom(delta){const kind=activeMapKind();if(!kind)return false;const frame=$(kind==='weather'?'weatherRadarFrame':kind+'TrafficFrame');if(!frame)return false;const minimum=kind==='weather'?0:-6,maximum=kind==='weather'?6:20,current=mapZoomOverride[kind]??configuredMapZoom[kind],next=Math.min(maximum,Math.max(minimum,current+delta)),param=kind==='weather'?'zoom':'map_zoom',source=frame.dataset.src||frame.getAttribute('src')||'';mapZoomOverride[kind]=next;try{const url=new URL(source,location.href);url.searchParams.set(param,String(next));const relative=`${url.pathname}${url.search}${url.hash}`;frame.dataset.src=relative;if(kind==='weather'){frame.dataset.zoom=String(next);$('tvWeatherZoom').textContent=`ZOOM ${next}`}else{const targetSize=(frame.dataset.mapConfig||'').split(':')[1]||'';frame.dataset.mapConfig=`${next}:${targetSize}`}frame.setAttribute('src',relative)}catch(_error){return false}remoteFeedback(`${kind==='adsb'?'ADS-B':kind.toUpperCase()} map · zoom ${next}`);return true}
function registerSamsungRemoteKeys(){try{const input=window.tizen?.tvinputdevice;if(!input)return;const keys=['ChannelUp','ChannelDown','MediaRewind','MediaFastForward','MediaTrackPrevious','MediaTrackNext','MediaPlay','MediaPause','MediaPlayPause','ColorF0Red','Menu','Info'];if(typeof input.registerKeyBatch==='function'){try{input.registerKeyBatch(keys);return}catch(_error){}}keys.forEach(name=>{try{input.registerKey(name)}catch(_error){}})}catch(_error){}}
function handleSamsungRemote(event){
  if(event.__baiamonteRemoteHandled)return;
  const code=Number(event.keyCode||event.which||0),key=String(event.key||event.code||'').toLowerCase();
  const editable=['INPUT','TEXTAREA','SELECT'].includes(event.target?.tagName);
  const previous=['arrowleft','left','mediarewind','mediatrackprevious','channeldown'].includes(key)||[37,412,428].includes(code);
  const next=['arrowright','right','mediafastforward','mediatracknext','channelup'].includes(key)||[39,417,427].includes(code);
  const zoomIn=['arrowup','up'].includes(key)||code===38,zoomOut=['arrowdown','down'].includes(key)||code===40;
  const playPause=[' ','space','spacebar','mediaplaypause','mediaplay','mediapause','playpause'].includes(key)||[19,415,10252].includes(code);
  const back=['escape','browserback','return','goback'].includes(key)||code===10009;
  const menu=['contextmenu','menu','tools','info'].includes(key)||[457,10135].includes(code);
  const home=code===403||key==='home',activate=code===13||key==='enter';
  if(editable&&!back&&!menu)return;
  const action=previous?'previous':next?'next':zoomIn?'zoomIn':zoomOut?'zoomOut':playPause?'playPause':back?'back':menu?'menu':home?'home':activate?'activate':key==='r'?'refresh':key==='f'?'fullscreen':'';
  if(!action)return;
  const signature=`${action}:${code||key}`;
  if(event.type==='keyup'&&remoteKeysDown.has(signature)){remoteKeysDown.delete(signature);return}
  if(event.type==='keydown')remoteKeysDown.add(signature);
  const now=Date.now();
  if(action===lastRemoteAction&&now-lastRemoteAt<180)return;
  lastRemoteAction=action;lastRemoteAt=now;
  event.__baiamonteRemoteHandled=true;
  if(event.cancelable)event.preventDefault();
  event.stopPropagation();
  if(previous){moveScreen(-1);remoteFeedback(`‹ ${currentPageName()}`)}
  else if(next){moveScreen(1);remoteFeedback(`${currentPageName()} ›`)}
  else if(zoomIn){if(!adjustActiveMapZoom(1))remoteFeedback('Map zoom · ADS-B, AIS or Weather')}
  else if(zoomOut){if(!adjustActiveMapZoom(-1))remoteFeedback('Map zoom · ADS-B, AIS or Weather')}
  else if(playPause){setPaused(!paused);remoteFeedback(paused?'Rotation paused':'Rotation resumed')}
  else if(back){
    if(!$('tvControlPanel').hidden){toggleControlPanel(false);restoreTvFocus();remoteFeedback('Controls closed')}
    else{show(0);remoteFeedback('Today')}
  }
  else if(menu){toggleControlPanel();remoteFeedback($('tvControlPanel').hidden?'Controls closed':'Display controls')}
  else if(home){show(0);remoteFeedback('Today')}
  else if(activate){
    const sourceDocument=event.target?.ownerDocument||document,focused=sourceDocument.activeElement;
    if(focused&&focused!==sourceDocument.body&&focused!==sourceDocument.documentElement&&typeof focused.click==='function')focused.click();
    else if(!$('controlToggle').hidden&&$('tvControlPanel').hidden)toggleControlPanel(true);
  }
  else if(action==='refresh'){refresh();remoteFeedback('Refreshing data')}
  else if(action==='fullscreen'){$('fullscreen').click();remoteFeedback('Full screen')}
}
function bindFrameRemoteControls(frame){const bind=()=>{try{frame.contentWindow.removeEventListener('keydown',handleSamsungRemote,true);frame.contentWindow.removeEventListener('keyup',handleSamsungRemote,true);frame.contentWindow.addEventListener('keydown',handleSamsungRemote,true);frame.contentWindow.addEventListener('keyup',handleSamsungRemote,true)}catch(_error){}if(frame.id==='aisTrafficFrame'&&screen===6)setTimeout(()=>refreshTraffic('ais'),350)};frame.addEventListener('load',bind);bind()}
function row(title,detail,date='',urgent=false){return `<div class="row ${urgent?'urgent':''}"><div><b>${esc(title)}</b><small>${esc(detail)}</small></div><time>${esc(date)}</time></div>`}
function communicationTime(value){if(!value)return'';const date=new Date(value);return Number.isNaN(date.getTime())?'':date.toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone})}
function communicationBadge(source){
  const mail='<path stroke="#4285f4" d="M4 7v11m16-11v11"/><path stroke="#ea4335" d="m4 7 8 6 8-6"/><path stroke="#34a853" d="M20 10v8"/><path stroke="#fbbc04" d="m18 8 2-1"/>';
  const phone='<path d="M5 17 4 21l4-1a8 8 0 1 0-3-3Z"/><path d="M9 8c-2 1 1 6 4 7 2 1 3 0 3-1l-2-1-1 1c-2-1-3-2-3-3l1-1-1-2Z" fill="currentColor" stroke="none"/>';
  const icons={gmail:['mail',mail,'Gmail'],whatsapp:['whatsapp',phone,'WhatsApp'],personal_whatsapp:['whatsapp',phone,'Personal WhatsApp'],imessage:['imessage','<path d="M4 11a8 6 0 1 1 8 6l-5 3v-4a6 6 0 0 1-3-5Z" fill="currentColor" stroke="none"/>','Apple Messages'],codex:['review','<path d="M5 5h14v14H5zM8 9h8m-8 5h6"/>','Review intake'],alert:['alert','<path d="M12 3 2 21h20L12 3Zm0 7v4m0 3v.1"/>','Alert'],coverage:['coverage','<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 3"/>','Coverage']};
  const [code,shape,label]=Object.prototype.hasOwnProperty.call(icons,source)?icons[source]:icons.codex;
  return `<span class="comm-icon ${code}" role="img" aria-label="${label}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${shape}</svg></span>`;
}
function communicationStatus(item){const when=communicationTime(item.last_activity),state=['green','amber','red','off'].includes(item.state)?item.state:'amber';return `<div class="tv-comm-status ${state}">${communicationBadge(item.code)}<div><b>${esc(item.name||'Source')}</b><small>${when?'Last job: '+esc(when):esc(item.detail||'No status evidence')}</small></div><strong class="comm-chip ${state}">${esc(item.short_value||'Unverified')}</strong></div>`}
function communicationRow(item,mode='recent'){const source=String(item.source||'message'),category=String(item.classification||'').replace(/_/g,' '),title=category&&category!=='other'?category:'General communication',failed=item.review_status==='failed',status=String(item.review_status||'').replace(/_/g,' '),when=communicationTime(item.received_at||item.occurred_at),label={gmail:'Gmail',whatsapp:'WhatsApp',imessage:'Apple Messages',codex:'Review intake'}[source]||'Stored intake';return `<div class="tv-communication-row">${communicationBadge(source)}<div class="comm-copy"><b>${esc(title)}</b><span>${esc(label)}${status?' · '+esc(status):''}</span></div><div class="comm-end">${mode==='review'?`<span class="comm-chip ${failed?'red':'amber'}">${failed?'Check':'Review'}</span>`:''}<time>${esc(when)}</time></div></div>`}
function renderCommunicationsDisplay(c){
  const metrics=c.metrics||{},channels=c.channels||[],recent=c.recent||[],review=c.review||[],alerts=c.alerts||[];
  $('tvCommunicationStatus').innerHTML=channels.map(communicationStatus).join('')||communicationStatus({name:'Communications',detail:'No status evidence'});
  $('tvCommunicationMetrics').innerHTML=[['Received · 24h',metrics.received_24h],['Mail · 24h',metrics.mail_24h],['New · 24h',metrics.new_items],['Review · 24h',metrics.needs_review],['Reported problems',metrics.problems]].map(([label,value])=>`<div><b>${esc(value??'—')}</b> ${esc(label)}</div>`).join('');
  replaceTvOverflowList('tvRecentCommunications',recent.map(item=>communicationRow(item)).join('')||'<div class="empty">No stored communications returned.</div>');
  replaceTvOverflowList('tvCommunicationReview',review.map(item=>communicationRow(item,'review')).join('')||'<div class="empty">No review items returned.</div>');
  const attention=[...alerts.map(item=>({title:item.title||'Processing error',detail:'Check the processing log in Vineyard Operations.',when:item.occurred_at,error:true})),...channels.filter(item=>item.state==='amber').map(item=>({title:item.name+' coverage',detail:item.last_activity?'Latest job ran; source freshness is not verified.':'No verified connector freshness is available.',when:item.last_activity}))];
  replaceTvOverflowList('tvCommunicationAlerts',attention.map(item=>`<div class="tv-communication-row">${communicationBadge(item.error?'alert':'coverage')}<div class="comm-copy"><b>${esc(item.title)}</b><span>${esc(item.detail)}</span></div><div class="comm-end"><span class="comm-chip ${item.error?'red':'amber'}">${item.error?'Error':'Check'}</span><time>${esc(communicationTime(item.when))}</time></div></div>`).join('')||'<div class="empty">No recent alerts returned.</div>');
  $('tvCommunicationsPrivacy').textContent=c.privacy_note||'At-a-glance summaries only';
}
function lineChart(id,series,colors,{labels=[],unit='',decimals=0,todayPosition=null,includeZero=true}={}){
  const canvas=$(id);if(!canvas||!canvas.closest('.screen.active'))return;
  const ctx=canvas.getContext('2d'),ratio=document.documentElement.dataset.lowPower==='true'?1:Math.min(2,devicePixelRatio||1),w=canvas.clientWidth,h=canvas.clientHeight,drawScale=Math.max(1,Math.min(2.4,w/520,h/260));
  const width=Math.round(w*ratio),height=Math.round(h*ratio);
  if(canvas.width!==width)canvas.width=width;
  if(canvas.height!==height)canvas.height=height;
  ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
  const all=series.flatMap(s=>s.values).filter(Number.isFinite);if(all.length<2){ctx.fillStyle='#a9a197';ctx.font=`${16*drawScale}px sans-serif`;ctx.textAlign='left';ctx.textBaseline='alphabetic';ctx.fillText('Waiting for comparable history',54*drawScale,45*drawScale);return}
  const rawMin=Math.min(...all),rawMax=Math.max(...all),padding=(rawMax-rawMin||Math.max(Math.abs(rawMax),1))*.1,min=includeZero?Math.min(0,rawMin-padding):rawMin-padding,max=rawMax+padding,span=max-min||1,left=54*drawScale,right=14*drawScale,top=15*drawScale,bottom=34*drawScale,plotW=Math.max(1,w-left-right),plotH=Math.max(1,h-top-bottom);
  ctx.font=`${11*drawScale}px sans-serif`;ctx.textBaseline='middle';
  for(let i=0;i<5;i++){const y=top+i*plotH/4,value=max-i*span/4;ctx.strokeStyle='rgba(255,255,255,.11)';ctx.lineWidth=drawScale;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();ctx.fillStyle='#a9a197';ctx.textAlign='right';ctx.fillText(`${value.toFixed(decimals)}${unit}`,left-7*drawScale,y)}
  const pointCount=Math.max(...series.map(s=>s.values.length));ctx.textBaseline='top';(labels.length?labels:Array.from({length:pointCount},(_,i)=>String(i+1))).forEach((label,i)=>{if(pointCount>8&&i%2&&!([0,pointCount-1].includes(i)))return;const x=left+i*plotW/Math.max(1,pointCount-1);ctx.fillStyle='#a9a197';ctx.textAlign=i===0?'left':i===pointCount-1?'right':'center';ctx.fillText(String(label),x,h-bottom+8*drawScale)});
  series.forEach((s,j)=>{ctx.strokeStyle=colors[j%colors.length];ctx.lineWidth=(s.average?3:j===series.length-1?4:2)*drawScale;ctx.setLineDash(s.average?[8*drawScale,6*drawScale]:[]);ctx.globalAlpha=s.average?1:j===series.length-1?1:.62;ctx.beginPath();let drawing=false;s.values.forEach((v,i)=>{if(!Number.isFinite(v)){drawing=false;return}const x=left+i*plotW/Math.max(1,s.values.length-1),y=top+(max-v)/span*plotH;if(drawing)ctx.lineTo(x,y);else{ctx.moveTo(x,y);drawing=true}});ctx.stroke()});ctx.setLineDash([]);ctx.globalAlpha=1;
  if(Number.isFinite(todayPosition)){const x=left+Math.max(0,Math.min(1,todayPosition))*plotW,pulse=(Math.sin(todayMarkerPulse)+1)/2;ctx.save();ctx.shadowColor='rgba(244,198,43,.9)';ctx.shadowBlur=(5+pulse*10)*drawScale;ctx.strokeStyle='#f4c62b';ctx.lineWidth=2*drawScale;ctx.setLineDash([5*drawScale,5*drawScale]);ctx.beginPath();ctx.moveTo(x,top+11*drawScale);ctx.lineTo(x,top+plotH);ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#f4c62b';ctx.beginPath();ctx.arc(x,top+plotH,(4+pulse*2)*drawScale,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;ctx.font=`bold ${10*drawScale}px sans-serif`;ctx.textAlign='center';ctx.textBaseline='top';const halfLabel=23*drawScale,labelX=Math.max(left+halfLabel,Math.min(w-right-halfLabel,x));ctx.fillStyle='rgba(12,12,10,.92)';ctx.fillRect(labelX-halfLabel,top-3*drawScale,46*drawScale,15*drawScale);ctx.fillStyle='#f4c62b';ctx.fillText('TODAY',labelX,top);ctx.restore()}
}
function chartLegend(id,labels,colors){const node=$(id);if(node)node.innerHTML=labels.map((label,index)=>`<span><i style="background:${colors[index%colors.length]}"></i>${esc(label)}</span>`).join('')}
function monthlyGroups(measure){const groups={};for(const r of data.weather||[]){groups[r.weather_year]??=Array(12).fill(null);groups[r.weather_year][r.weather_month-1]=r[measure]==null?null:Number(r[measure])}return groups}
function averageSeries(groups){const values=Array.from({length:12},(_,month)=>{const available=Object.values(groups).map(row=>row[month]).filter(Number.isFinite);return available.length?available.reduce((sum,value)=>sum+value,0)/available.length:null});return{values,average:true}}
function vineyardTodayPosition(){const parts=Object.fromEntries(new Intl.DateTimeFormat('en-CA',{timeZone:displayTimeZone,year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).filter(part=>part.type!=='literal').map(part=>[part.type,Number(part.value)])),today=Date.UTC(parts.year,parts.month-1,parts.day),start=Date.UTC(parts.year,0,1),end=Date.UTC(parts.year+1,0,1);return Math.max(0,Math.min(1,(today-start)/(end-start-86400000)))}
function redraw(){if(screen===1&&window.data){const v=(data.grapes.vintages||[]).filter(item=>Number(item.vintage_year)>=2023),value=row=>row==null?null:Number(row),grapes=v.map(x=>value(x.grapes_kg)),wine=v.map(x=>value(x.wine_l)),available=grapes.filter(Number.isFinite),average=available.length?available.reduce((a,b)=>a+b,0)/available.length:null,colors=['#d4af37','#75ad7f','#f0e1a2'];chartLegend('vintageDisplayLegend',['Grapes harvested (kg)','Wine produced (L)','Average grapes'],colors);lineChart('vintageDisplayChart',[{values:grapes},{values:wine},{values:v.map(()=>average),average:true}],colors,{labels:v.map(x=>x.vintage_year),unit:'',decimals:0})}if(screen===2&&window.data){const colors=['#d4af37','#75ad7f','#ed776b','#74a2d0','#dfc878'],months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],temp=monthlyGroups('temp_avg_c'),rain=monthlyGroups('rain_mm'),tempYears=Object.keys(temp),rainYears=Object.keys(rain),todayPosition=vineyardTodayPosition();chartLegend('weatherDisplayLegend',[...tempYears.map(value=>`${value} temperature`),'Multi-year average'],colors);lineChart('weatherDisplayChart',[...Object.values(temp).map(values=>({values})),averageSeries(temp)],colors,{labels:months,unit:'°C',decimals:1,todayPosition,includeZero:false});chartLegend('rainDisplayLegend',[...rainYears.map(value=>`${value} rain`),'Multi-year average'],colors);lineChart('rainDisplayChart',[...Object.values(rain).map(values=>({values})),averageSeries(rain)],colors,{labels:months,unit:' mm',decimals:0,todayPosition})}}
function solarValue(item){return item?`${fmt(item.value)} ${item.unit||''}`:'—'}
function forecastEvidence(forecast){const raw=forecast?.calibration_evidence;if(raw&&typeof raw==='object')return raw;try{return raw?JSON.parse(raw):{}}catch(_error){return{}}}
function tvHarvestSchedule(grapes){const preferred=['Grecanico','Grenache','Nerello Mascalese'],rows=(grapes.varieties||[]).filter(variety=>!['blend','other'].includes(String(variety.name||'').toLowerCase())).map(variety=>{const recommendation=variety.harvest_recommendation||{},forecast=variety.forecast||{},evidence=forecastEvidence(forecast),learned=evidence.learned_model||{},actual=variety.first_pick_date||null,predicted=recommendation.recommended_pick_date||forecast.final_forecast_date||forecast.predicted_date||variety.planned_pick_date||null;return{name:variety.name||'Grape',date:String(actual||predicted||'').slice(0,10),actual:Boolean(actual),planned_kg:variety.planned_kg,harvested_kg:variety.harvested_kg,confidence:recommendation.confidence||forecast.confidence||variety.confidence||'',observedGdd:forecast.observed_gdd==null?null:Number(forecast.observed_gdd),targetGdd:forecast.target_gdd==null?null:Number(forecast.target_gdd),gddReady:Boolean(evidence.gdd_forecast_ready),targetSource:evidence.target_gdd_source||'',learnedReady:Boolean(learned.ready),trainingSamples:Number(learned.training_samples||0),minimumSamples:Number(learned.minimum_samples||3),backtestMae:learned.backtest_mae_days,weatherCoverage:evidence.weather_coverage==null?null:Number(evidence.weather_coverage)}});return rows.sort((a,b)=>{const ai=preferred.indexOf(a.name),bi=preferred.indexOf(b.name);return(ai<0?99:ai)-(bi<0?99:bi)||(a.date||'9999-12-31').localeCompare(b.date||'9999-12-31')}).slice(0,3)}
const tvHarvestForecastLabel='GDD & HARVEST FORECAST';
function tvHarvestDate(item,long=false){if(!item?.date)return'Review';const date=new Date(`${item.date}T12:00:00`);return Number.isNaN(date.getTime())?'Review':date.toLocaleDateString([],{month:'short',day:'numeric',...(long?{year:'numeric'}:{})})}
function tvHarvestCalendar(items){const rows=(items||[]).filter(item=>item?.date),dates=rows.map(item=>new Date(`${item.date}T12:00:00`));if(!rows.length)return'Not set';if(rows.length!==(items||[]).length||dates.some(date=>Number.isNaN(date.getTime())))return(items||[]).map(tvHarvestDate).join(' · ');const monthKeys=dates.map(date=>`${date.getFullYear()}-${date.getMonth()}`);if(new Set(monthKeys).size===1)return`${dates[0].toLocaleDateString([],{month:'short'})} ${dates.map(date=>date.getDate()).join(' · ')}`;return(items||[]).map(tvHarvestDate).join(' · ')}
function tvHarvestGdd(item){if(item.actual)return'Harvest recorded';const progress=item.observedGdd==null?'GDD waiting':`GDD ${fmt(item.observedGdd)}${item.gddReady&&item.targetGdd!=null?' / '+fmt(item.targetGdd):''}`,coverage=item.weatherCoverage==null?'':` · GW2000 ${Math.round(item.weatherCoverage*100)}%`,model=item.learnedReady?` · learned${item.backtestMae==null?'':` · MAE ${fmt(item.backtestMae)}d`}`:` · learning ${item.trainingSamples}/${item.minimumSamples} exact`;return`${progress}${coverage}${model}${item.confidence?' · '+item.confidence:''}`}
function pressureSparkline(history,currentScore,direction){const values=(history||[]).map(item=>Number(item.risk_score)).filter(Number.isFinite).slice(-14),current=Number(currentScore);if(Number.isFinite(current)&&(!values.length||values[values.length-1]!==current))values.push(current);if(!values.length)values.push(Number.isFinite(current)?current:0);const rawMin=Math.min(...values),rawMax=Math.max(...values),minimumSpan=20,center=(rawMin+rawMax)/2,domainMin=Math.max(0,Math.min(rawMin-4,center-minimumSpan/2)),domainMax=Math.min(100,Math.max(rawMax+4,domainMin+minimumSpan)),span=Math.max(1,domainMax-domainMin),points=values.map((value,index)=>`${values.length===1?50:2+index*96/(values.length-1)},${30-(Math.max(domainMin,Math.min(domainMax,value))-domainMin)*26/span}`),last=points[points.length-1].split(',');return`<div class="tv-pressure-roll ${esc(direction||'stable')}"><svg viewBox="0 0 100 34" preserveAspectRatio="none" aria-hidden="true"><line x1="2" y1="17" x2="98" y2="17"></line><polygon class="pressure-area" points="2,30 ${points.join(' ')} 98,30"></polygon><polyline class="pressure-line" points="${points.join(' ')}"></polyline><circle class="pressure-dot" cx="${last[0]}" cy="${last[1]}" r="2"></circle></svg><div class="pressure-scale" aria-hidden="true"><b>${Math.round(domainMax)}</b><b>${Math.round(domainMin)}</b></div></div>`}
function tvRoleText(value){return String(value??'').replace(/\bwith Sebastian\b/gi,'with the Agronomist').replace(/\bask Sebastian\b/gi,'ask the Agronomist').replace(/\bSebastian(?:['’]s)?(?:\s*\/\s*agronomist)?\b/gi,'Agronomist')}
function cameraSnapshotSource(value){const source=String(value||'').replace(/^disk_cache:/,'');if(!source)return'';if(/homebase|aic|account_index|hybrid|cloud/.test(source))return'HOMEBASE EVENT';if(/push|event/.test(source))return'CAMERA EVENT';if(/p2p|capture/.test(source))return'ON-DEMAND STILL';return'RETAINED IMAGE'}
function renderCameraWall(wallId,cameras,emptyLabel){
  const wall=$(wallId);if(!wall)return;
  const rows=cameras||[],previous=[...wall.querySelectorAll('[data-camera]')],byEntity=new Map(previous.map(tile=>[tile.dataset.camera,tile]));
  wall.dataset.cameraCount=String(rows.length);
  if(!rows.length){for(const tile of previous){const image=tile.querySelector('img');if(image?.dataset.objectUrl)URL.revokeObjectURL(image.dataset.objectUrl)}wall.innerHTML=`<div class="camera-empty"><img src="assets/baiamonte-logo.png" alt="Tenuta Baiamonte"><b>No ${esc(emptyLabel)} cameras selected</b><span>Choose camera entities in the Vineyard Operations app options.</span></div>`;return}
  const tiles=rows.map(camera=>{
    let tile=byEntity.get(camera.entity_id);
    if(!tile){tile=document.createElement('figure');tile.className='camera-tile unavailable placeholder';tile.dataset.camera=camera.entity_id;tile.innerHTML='<img src="assets/baiamonte-logo.png" loading="lazy"><figcaption><b></b><span></span></figcaption>'}
    const state=String(camera.availability||'').toUpperCase(),detail=[state&&state!=='ONLINE'?state:'',camera.model||'',camera.ptz?'PTZ':'',camera.battery!=null?`BATTERY ${camera.battery}%`:'',camera.wifi!=null?`WI-FI ${camera.wifi} DBM`:'',cameraSnapshotSource(camera.snapshot_source),...(camera.activity||[])].filter(Boolean).join(' · ');
    tile.dataset.cameraModel=String(camera.model||'');tile.dataset.cameraView=/^T821[34]$/.test(camera.model||'')?'main':'';tile.dataset.cameraAvailable=String(camera.available!==false&&!['OFFLINE','UNAVAILABLE'].includes(state));tile.dataset.cameraDetail=detail;tile.dataset.cameraCapturedAt=camera.snapshot_updated_at||'';tile.dataset.cameraSourceVersion=`${camera.snapshot_source||''}:${camera.snapshot_updated_at||''}${tile.dataset.cameraView?':'+tile.dataset.cameraView:''}`;
    const image=tile.querySelector('img');image.alt=camera.name||'';tile.querySelector('figcaption b').textContent=camera.name||'';
    if(image.dataset.objectUrl)updateCameraPresentation(image);else tile.querySelector('figcaption span').textContent=camera.available?(detail||'WAITING'):'UNAVAILABLE';
    return tile;
  });
  for(const tile of previous)if(!tiles.includes(tile)){const image=tile.querySelector('img');if(image?.dataset.objectUrl)URL.revokeObjectURL(image.dataset.objectUrl)}
  if(previous.length!==tiles.length||tiles.some((tile,index)=>tile!==previous[index]))wall.replaceChildren(...tiles);
}
function setLowPowerCameraPages(){if(document.documentElement.dataset.lowPower!=='true')return;document.documentElement.dataset.cameraMode='scheduled-cache'}
function setCameraPages(pages=[]){
  const names=['Entrance cameras','Vineyard cameras','Inside','Buildings','Spaces'],
    wallIds=['entranceCameraWall','vineyardCameraWall','additionalCameraWall','buildingsCameraWall','spacesCameraWall'];
  cameraScreens.forEach((screenId,index)=>{
    const config=pages[index]||{},cameras=config.cameras||[],enabled=config.enabled!==false&&cameras.length>0,
      featured=cameras.length===3?cameras.find(camera=>camera.entity_id===config.featured_camera):null,
      ordered=featured?[featured,...cameras.filter(camera=>camera!==featured)]:cameras,
      page=document.querySelector(`.screen[data-screen="${screenId}"]`),
      button=document.querySelector(`[data-go="${screenId}"]`),
      title=$(`cameraPage${index+1}Title`),name=String(config.name||names[index]);
    if(page)page.hidden=!enabled;
    if(button){button.hidden=!enabled;button.textContent=name.replace(/\s+cameras?$/i,'')||`Cameras ${index+1}`}
    if(title)title.textContent=name;
    renderCameraWall(wallIds[index],ordered,name.toLowerCase());
    if(!enabled&&screen===screenId)show(0);
  });
}
function displayCameraPages(d){
  return d.camera_pages||[
    {name:'Entrance cameras',enabled:true,cameras:d.entrance_cameras||d.cameras||[]},
    {name:'Vineyard cameras',enabled:d.display?.vineyard_camera_page_enabled!==false,cameras:d.vineyard_cameras||[]}
  ];
}
function setEtnaPage(enabled){const page=document.querySelector('.screen[data-screen="10"]'),button=document.querySelector('[data-go="10"]');if(page)page.hidden=!enabled;if(button)button.hidden=!enabled;if(!enabled&&screen===10)show(0)}
function cameraImageTime(value){const captured=Date.parse(value||'');if(!Number.isFinite(captured)||captured>Date.now()+300000)return null;const age=Math.max(0,Math.round((Date.now()-captured)/1000)),when=new Date(captured).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone});return{age,when}}
function updateCameraPresentation(image){
  const tile=image.closest('[data-camera]'),status=tile.querySelector('figcaption span'),detail=tile.dataset.cameraDetail||'',time=cameraImageTime(image.dataset.responseCapturedAt),old=String(image.dataset.cacheMode||'').includes('stale')||!time||time.age>600,offline=tile.dataset.cameraAvailable==='false';
  if(old||offline)tile.classList.add('unavailable');else tile.classList.remove('unavailable');
  const ageLabel=time?(time.age<3600?`${Math.max(1,Math.round(time.age/60))}M OLD`:`${Math.round(time.age/3600)}H OLD`):'CAPTURE TIME UNKNOWN';
  status.textContent=`${old||offline?'LAST IMAGE':'IMAGE'}${time?' · '+time.when:''}${old?' · '+ageLabel:''}${offline?' · CAMERA UNAVAILABLE':''}${detail?' · '+detail:''}`;
}
async function loadCameraTile(image,page,force=false){if(screen!==page)return;const tile=image.closest('[data-camera]'),entity=tile.dataset.camera,status=tile.querySelector('figcaption span'),detail=tile.dataset.cameraDetail||'',failure=cameraFailureState.get(entity);if(!force&&failure?.retryAt>Date.now()&&failure.sourceVersion===(tile.dataset.cameraSourceVersion||'')){status.textContent=`${image.dataset.objectUrl?'LAST IMAGE · ':''}RETRY LATER${detail?' · '+detail:''}`;return}const requestVersion=tile.dataset.cameraSourceVersion||'',controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),15000);status.textContent='UPDATING';try{const response=await fetch(`api/camera/${encodeURIComponent(entity)}?v=${Math.floor(Date.now()/(cameraRefreshSeconds*1000))}${tile.dataset.cameraView==='main'?'&view=main':''}`,{cache:'no-store',signal:controller.signal});if(!response.ok){const error=new Error(`Camera ${response.status}`);error.previewPending=response.status===503&&response.headers.get('X-Baiamonte-Camera-View')==='pending';throw error;}const blob=await response.blob();if(image.isConnected===false)return;const mode=response.headers.get('X-Baiamonte-Camera')||'fresh',capturedAt=response.headers.get('X-Baiamonte-Camera-Captured-At')||'';cameraFailureState.delete(entity);if(image.dataset.objectUrl)URL.revokeObjectURL(image.dataset.objectUrl);image.dataset.objectUrl=URL.createObjectURL(blob);image.src=image.dataset.objectUrl;image.dataset.refreshedAt=String(Date.now());image.dataset.loadedSourceVersion=requestVersion;image.dataset.responseCapturedAt=capturedAt;image.dataset.cacheMode=mode;tile.classList.remove('placeholder');updateCameraPresentation(image)}catch(error){const failures=Number(failure?.failures||0)+1,retrySeconds=error.previewPending&&failures<=3?1:Math.min(1800,Math.max(60,cameraRefreshSeconds)*Math.pow(2,failures-1));if(error.previewPending&&failures<=3)setTimeout(()=>refreshCameras(),1100);cameraFailureState.set(entity,{failures,retryAt:Date.now()+retrySeconds*1000,sourceVersion:requestVersion});tile.classList.add('unavailable');if(image.dataset.objectUrl){tile.classList.remove('placeholder');status.textContent=`LAST IMAGE · RETRY IN ${Math.round(retrySeconds/60)}M${detail?' · '+detail:''}`}else{tile.classList.add('placeholder');status.textContent=`${error.name==='AbortError'?'CAMERA TIMEOUT':'CAMERA UNAVAILABLE'} · RETRY IN ${Math.round(retrySeconds/60)}M`;if(!image.dataset.objectUrl)image.src='assets/baiamonte-logo.png'}}finally{clearTimeout(timeout)}}
async function refreshCameras(force=false){
  const page=screen;if(!cameraScreens.includes(page)||cameraRefreshInFlight)return;
  const images=[...document.querySelectorAll('.screen.active [data-camera] img')];if(!images.length)return;
  const start=(cameraPageNext[page]||0)%images.length;
  cameraRefreshInFlight=true;let sourceChanged=false;
  try{for(let offset=0;offset<images.length;offset++){
    if(screen!==page)break;
    const index=(start+offset)%images.length,image=images[index],tile=image.closest('[data-camera]');
    cameraPageNext[page]=(index+1)%images.length;
    const due=!image.dataset.objectUrl||image.dataset.loadedSourceVersion!==(tile.dataset.cameraSourceVersion||'')||Date.now()-Number(image.dataset.refreshedAt||0)>=cameraRefreshSeconds*1000;
    if(force||due){const requestedVersion=tile.dataset.cameraSourceVersion||'';await loadCameraTile(image,page,force);if(requestedVersion!==(tile.dataset.cameraSourceVersion||''))sourceChanged=true;}
  }}finally{cameraRefreshInFlight=false;if(cameraScreens.includes(screen)&&(screen!==page||sourceChanged))setTimeout(()=>refreshCameras(),0)}
}
function trafficTime(value,kind){if(value==null)return 'Waiting';if(kind==='ais'&&typeof value==='string'&&!/(?:Z|[+-]\d\d:\d\d)$/.test(value)){const match=value.match(/T(\d\d):(\d\d)/);if(match){const localTime=new Date(Date.UTC(2000,0,1,Number(match[1]),Number(match[2])));return `Updated ${localTime.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:'UTC'})}`}}const date=kind==='adsb'?new Date(Number(value)*1000):new Date(value);return Number.isNaN(date.getTime())?'Waiting':`Updated ${date.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone})}`}
function trafficBounds(points,fallback){const valid=points.filter(point=>Number.isFinite(point.lat)&&Number.isFinite(point.lon));if(!valid.length)return fallback;const lats=valid.map(point=>point.lat),lons=valid.map(point=>point.lon),latMin=Math.min(...lats),latMax=Math.max(...lats),lonMin=Math.min(...lons),lonMax=Math.max(...lons),latPad=Math.max((latMax-latMin)*.1,.08),lonPad=Math.max((lonMax-lonMin)*.1,.08);return{south:latMin-latPad,north:latMax+latPad,west:lonMin-lonPad,east:lonMax+lonPad}}
function aisEmbeddedMapHasVessels(){const frame=$('aisTrafficFrame');try{return Boolean(frame?.contentDocument?.querySelector('.boat,.vessel-marker,.ship-marker,[data-mmsi]'))}catch(_error){return false}}
function trafficMap(kind,payload){const map=$(`${kind}TrafficMap`);if(!map)return;const notice=$(`${kind}MapNotice`);if(kind==='ais'&&aisEmbeddedMapHasVessels()){map.innerHTML='';map.classList.add('embedded-map-active');if(notice){notice.hidden=true;notice.textContent=''}return}map.classList.remove('embedded-map-active');const isAircraft=kind==='adsb',allTargets=isAircraft?(payload.aircraft||[]):(payload.vessels||[]),generated=Date.parse(payload.generated_at||'')||Date.now(),freshMinutes=Math.max(5,Number(payload.config?.timeout_minutes)||30),withAge=allTargets.map(item=>{const seen=Date.parse(item.last_seen||item.source_last_seen||'');return{item,age:Number.isFinite(seen)?Math.max(0,(generated-seen)/60000):Infinity}}),live=withAge.filter(entry=>entry.age<=freshMinutes),showingLastKnown=!isAircraft&&!live.length&&withAge.length>0,selected=(isAircraft?withAge:(showingLastKnown?withAge:live)).sort((a,b)=>(Number(a.item.distance_km)||9999)-(Number(b.item.distance_km)||9999)).slice(0,isAircraft?160:80),points=selected.map(entry=>{const item=entry.item,rawLat=isAircraft?item.lat:item.latitude,rawLon=isAircraft?item.lon:item.longitude;return{item,age:entry.age,lat:rawLat==null?NaN:Number(rawLat),lon:rawLon==null?NaN:Number(rawLon)}}).filter(point=>Number.isFinite(point.lat)&&Number.isFinite(point.lon)),estate=isAircraft&&payload.location?.lat!=null&&payload.location?.lon!=null&&Number.isFinite(Number(payload.location.lat))&&Number.isFinite(Number(payload.location.lon))?{lat:Number(payload.location.lat),lon:Number(payload.location.lon)}:null,configured=payload.config?.bounds||{},fallback=isAircraft?{south:36.5,north:39.5,west:12.5,east:17.5}:{south:Number(configured.south)||36,north:Number(configured.north)||39,west:Number(configured.west)||12,east:Number(configured.east)||17},bounds=isAircraft?trafficBounds([...points,...(estate?[estate]:[])],fallback):fallback,latSpan=Math.max(.0001,bounds.north-bounds.south),lonSpan=Math.max(.0001,bounds.east-bounds.west),position=point=>({x:Math.min(97,Math.max(3,(point.lon-bounds.west)/lonSpan*100)),y:Math.min(95,Math.max(5,100-(point.lat-bounds.south)/latSpan*100))});map.classList.toggle('last-known',showingLastKnown);map.innerHTML='';if(estate){const p=position(estate);map.insertAdjacentHTML('beforeend',`<div class="estate-target" style="left:${p.x}%;top:${p.y}%"><i>◆</i><b>Baiamonte</b></div>`)}points.forEach((point,index)=>{const p=position(point),item=point.item,label=isAircraft?(item.flight||item.hex||'Aircraft'):(item.name||item.mmsi||'Vessel'),track=Number(isAircraft?item.track:item.cog)||0,showLabel=index<12;map.insertAdjacentHTML('beforeend',`<div class="traffic-marker ${isAircraft?'aircraft':'vessel'}${showingLastKnown?' stale':''}" style="left:${p.x}%;top:${p.y}%;--track:${track}deg" title="${esc(label)}${showingLastKnown?' · last known position':''}"><i>▲</i>${showLabel?`<b>${esc(label)}</b>`:''}</div>`) });if(notice){notice.hidden=!showingLastKnown;notice.textContent=showingLastKnown?`AIS positions are stale · showing ${points.length} last known`:''}}
function trafficTargets(kind,payload){const isAircraft=kind==='adsb',targets=isAircraft?(payload.aircraft||[]):(payload.vessels||[]),node=$(`${kind}Targets`);node.innerHTML=targets.length?targets.slice(0,12).map(item=>{const vesselInfo=!isAircraft&&window.BaiamonteVesselFlag?window.BaiamonteVesselFlag(item.mmsi):null,countryCode=isAircraft?(item.carrier_country_code||item.country_code||''):(vesselInfo?.country_code||item.country_code||''),flag=isAircraft?(countryCode&&countryCode.length===2?countryCode.toUpperCase().split('').map(letter=>String.fromCodePoint(127397+letter.charCodeAt())).join(''):'🌐'):'',countryBadge=String(countryCode||'AIS').toUpperCase().slice(0,3),title=isAircraft?(item.flight||'Unidentified'):(item.name||'Unknown vessel'),identity=isAircraft?[countryCode&&`Flag ${String(countryCode).toUpperCase()}`,item.operator&&`Operator ${item.operator}`,item.registration&&`Reg ${item.registration}`,item.aircraft_type&&`Type ${item.aircraft_type}`,item.flight&&`Call ${item.flight}`,`ICAO ${String(item.hex||'—').toUpperCase()}`].filter(Boolean).join(' · '):[vesselInfo?.country||item.country,item.mmsi&&`MMSI ${item.mmsi}`,item.imo&&`IMO ${item.imo}`,(item.call_sign||item.callsign)&&`Call ${item.call_sign||item.callsign}`,(item.ship_type||item.type_name)&&`Type ${item.ship_type||item.type_name}`].filter(Boolean).join(' · ')||'Vessel identifiers unavailable',primary=isAircraft?(item.altitude==null?'Altitude —':`${fmt(item.altitude)} ft`):(item.sog==null?'Speed —':`${fmt(item.sog)} kn`),secondary=isAircraft?(item.distance_km==null?`${fmt(item.speed)} kt`:`${fmt(item.distance_km)} km`):(item.destination||item.nav_status_string||'No destination'),state=isAircraft?(item.lat==null?'SIGNAL':'POSITION'):(item.nav_status_string||'VESSEL'),icon=isAircraft?`<i class="plane"><span>${flag}</span><b>✈</b></i>`:`<i class="ship" aria-hidden="true"><svg class="target-vessel-svg" viewBox="0 0 32 40"><path class="target-vessel-hull" d="M16 2 25 12 23 31 16 38 9 31 7 12Z"></path><path class="target-vessel-deck" d="M11 14h10v13H11z"></path><path class="target-vessel-keel" d="M16 5v29"></path></svg><span class="target-country-code">${esc(countryBadge)}</span></i>`;return `<div class="traffic-target">${icon}<div><b>${esc(title)}</b><small>${esc(identity)} · ${esc(state)}</small></div><span><strong>${esc(primary)}</strong><small>${esc(secondary)}</small></span></div>`}).join(''):`<div class="traffic-empty"><b>No ${isAircraft?'aircraft':'vessels'} in view</b><span>${isAircraft?'The receiver is online and scanning the sky.':'The AIS basemap remains available while the receiver reconnects.'}</span></div>`}
function aisVisiblePayload(payload){const vessels=payload.vessels||[],frame=$('aisTrafficFrame');try{const documentRoot=frame?.contentDocument,list=documentRoot?.querySelector('#vessel-list');if(!list)return payload;const identified=[...list.querySelectorAll('[data-mmsi]')],visibleMmsi=new Set(identified.map(node=>String(node.dataset.mmsi||'')).filter(Boolean));if(!identified.length||!visibleMmsi.size)return payload;return{...payload,vessels:vessels.filter(item=>visibleMmsi.has(String(item.mmsi||'')))}}catch(_error){return payload}}
function renderTraffic(kind,payload){const isAircraft=kind==='adsb';if(!isAircraft)payload=aisVisiblePayload(payload);const status=$(kind+'Status'),connected=isAircraft?Boolean(payload.receiver?.ready):payload.connection==='Connected',count=isAircraft?Number(payload.counts?.aircraft||0):(payload.vessels||[]).length,generated=Date.parse(payload.generated_at||'')||Date.now(),freshMinutes=Math.max(5,Number(payload.config?.timeout_minutes)||30),freshCount=isAircraft?count:(payload.vessels||[]).filter(item=>{const seen=Date.parse(item.last_seen||item.source_last_seen||'');return Number.isFinite(seen)&&(generated-seen)<=freshMinutes*60000}).length,stale=!isAircraft&&connected&&count>0&&freshCount===0;status.className=`traffic-status ${connected&&!stale?'online':count?'warning':'offline'}`;status.textContent=isAircraft?(connected?'Receiver online':payload.receiver?.enabled?'Receiver starting':'Receiver offline'):(stale?'AIS data stale':connected?'AIS connected':payload.connection==='Connection error'?'AIS connection error':payload.connection||'AIS unavailable');status.title=payload.last_error||(stale?`No vessel position received in ${freshMinutes} minutes`:status.textContent);$(kind+'Count').textContent=isAircraft?`${count} received`:(stale?`${count} cached`:`${freshCount} live`);$(kind+'Updated').textContent=trafficTime(payload.generated_at,kind);trafficTargets(kind,payload);trafficMap(kind,payload)}
async function refreshTraffic(kind){if(trafficRefreshInFlight[kind])return;trafficRefreshInFlight[kind]=true;try{renderTraffic(kind,await get(`api/traffic/${kind}`))}catch(_error){const status=$(kind+'Status');status.className='traffic-status offline';status.textContent=`${kind.toUpperCase()} service unavailable`}finally{trafficRefreshInFlight[kind]=false}}
function renderAirportDisplay(airport){
  const panel=$('adsbAirportPanel'),marker=$('adsbAirportMarker'),banner=$('adsbAirspaceBanner'),bannerDetail=$('adsbAirspaceBannerDetail'),enabled=Boolean(airport?.enabled),assessment=airport?.assessment||{},metar=airport?.metar||{},taf=airport?.taf||{},notices=airport?.official_notices||[];
  panel.hidden=marker.hidden=!enabled;if(banner)banner.hidden=true;if(!enabled)return;
  if(banner&&assessment.airspace_status==='closed'){const notice=assessment.airspace_notice||{};banner.hidden=false;bannerDetail.textContent=[airport.icao||'Catania',notice.title||'Official airport closure notice',notice.published_at?new Date(notice.published_at).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):''].filter(Boolean).join(' · ')}
  const code=[airport.icao,airport.iata].filter(Boolean).join(' / ');marker.className=`home-airport-marker ${esc(assessment.level||'normal')}`;marker.title=`${airport.name||code} · ${airport.latitude||'—'}, ${airport.longitude||'—'}`;marker.innerHTML=`<i>✈</i><span><b>${esc(code)}</b><small>HOME AIRPORT</small></span>`;
  const wind=metar.wind_speed_kt==null?'Wind —':`${metar.wind_direction_deg==null?'VRB':fmt(metar.wind_direction_deg)+'°'} / ${fmt(metar.wind_speed_kt)} kt${metar.wind_gust_kt==null?'':' G'+fmt(metar.wind_gust_kt)}`;
  panel.className=`airport-panel ${esc(assessment.level||'normal')}`;panel.innerHTML=`<div class="airport-panel-head"><div><small>HOME AIRPORT · ETNA WATCH</small><h2>${esc(code||'Airport')} <span>${esc(airport.name||'')}</span></h2></div><b>${esc(assessment.label||'Monitoring')}</b></div><div class="airport-weather"><span><small>METAR</small><strong>${esc(metar.flight_category||'—')}${metar.recent_volcanic_ash?' · VA':''}</strong></span><span><small>VISIBILITY</small><strong>${metar.visibility_sm==null?'—':esc(fmt(metar.visibility_sm)+' sm')}</strong></span><span><small>WIND</small><strong>${esc(wind)}</strong></span></div><p>${esc(assessment.summary||'Waiting for aviation information.')}</p><div class="airport-advice"><b>CATANIA AREA ADVICE</b><span>${esc(assessment.recommended_check||'Check official airport and aviation sources.')}</span></div>${notices.length?`<div class="airport-notices"><b>Official airport notice</b><span>${esc([notices[0].published_at?new Date(notices[0].published_at).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'',notices[0].title,notices[0].summary].filter(Boolean).join(' · '))}</span></div>`:''}<small class="airport-guardrail">${esc(assessment.guardrail||'Decision support only.')} ${taf.raw?'· TAF received':''}</small>`;
}
function cellarReadingReview(tanks){
  const dated=tanks.map(tank=>({
    tank,
    stamp:Date.parse(tank.reading_at||''),
    warning:tank.guard_state==='warning',
  }));
  dated.sort((a,b)=>Number(b.warning)-Number(a.warning)
    ||(Number.isFinite(a.stamp)?a.stamp:-Infinity)-(Number.isFinite(b.stamp)?b.stamp:-Infinity));
  const count=dated.filter(item=>Number.isFinite(item.stamp)).length;
  const dateFormat=new Intl.DateTimeFormat([], {month:'short',day:'numeric',year:'numeric',timeZone:displayTimeZone});
  const rows=dated.map(({tank,stamp,warning})=>{
    const batch=tank.lot_name||tank.variety_summary||'';
    const detail=[warning&&tank.guard_messages?.[0],batch].filter(Boolean).join(' · ');
    const lastReading=Number.isFinite(stamp)?dateFormat.format(stamp):'No dated reading';
    return row(tank.name||tank.code||'Vessel',detail,lastReading,warning);
  }).join('');
  return {count,rows:rows||'<div class="empty">No occupied vessels to review.</div>'};
}
let treatmentScreenTimer;
function renderTodayTreatmentDecision(decision, weather){
  clearTimeout(treatmentScreenTimer);
  const expires=Date.parse(decision.screening_evidence?.expires_at||'');
  if(decision.screening_evidence?.current&&Number.isFinite(expires)){
    const delay=expires-Date.now();
    if(delay>0)treatmentScreenTimer=setTimeout(()=>renderTodayTreatmentDecision(decision,weather),delay);
    else decision={...decision,type:'insufficient_data',headline:'Screening update needed',timing_label:'Check assessment and weather',screening_evidence:{...decision.screening_evidence,current:false}};
  }
  const stamp=value=>value?new Date(value).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'unavailable';
  const evidence=decision.screening_evidence;
  const planned=['recorded_plan','overdue_verification'].includes(decision.type);
  const headline=decision.type==='monitor'?'Continue monitoring':decision.headline||'Waiting for screening evidence';
  const times=evidence?[evidence.current?'Assessed '+stamp(evidence.assessed_at):'Last assessed '+stamp(evidence.assessed_at),'Screening weather '+stamp(evidence.weather_at)].join(' · '):'';
  const detail=planned?decision.why:evidence?.current?[
    evidence.target_name,`${decision.risk_level} risk`,
    evidence.risk_score==null?'':`${fmt(evidence.risk_score)}/100`,
    evidence.scouting_count?`${evidence.scouting_count} recent scouting observations`:'No recent scouting observations'
  ].filter(Boolean).join(' · '):'Check the weather feed and latest field observations.';
  replaceTvOverflowList('tvNextDecision',`<b>${esc(decision.timing_label||'Checking evidence')}</b><h3>${esc(tvRoleText(headline))}</h3>
    <p>${esc(tvRoleText(detail))}</p>${times?`<p>${esc(times)}</p>`:''}<p>Agronomist review required</p>`);
  const latest=$('tvDecisionWeatherTime');
  latest.textContent=weather.observed_at?`Station reading · ${stamp(String(weather.observed_at).replace(' ','T').replace(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?)$/,'$1Z'))}`:'Station reading unavailable';
  $('tvDecisionContext').innerHTML=[
    ['Humidity',weather.humidity_pct,'%'],['Rain',weather.rain_mm,' mm'],
    ['Wind',weather.wind_kph,' km/h'],['Soil',weather.soil_moisture_pct,'%']
  ].map(([label,value,unit])=>`<span><small>${label}</small><b>${value==null?'—':fmt(value)+unit}</b></span>`).join('');
}
function etnaAfterDark(now){
  // NOAA solar position approximation at Mount Etna, independent of the kiosk time zone.
  const radians=Math.PI/180,year=now.getUTCFullYear(),yearStart=Date.UTC(year,0,1);
  const yearLength=Date.UTC(year+1,0,1)-yearStart;
  const phase=2*Math.PI*(now-yearStart-43200000)/yearLength;
  const equationOfTime=229.18*(0.000075+0.001868*Math.cos(phase)-0.032077*Math.sin(phase)
    -0.014615*Math.cos(2*phase)-0.040849*Math.sin(2*phase));
  const declination=0.006918-0.399912*Math.cos(phase)+0.070257*Math.sin(phase)
    -0.006758*Math.cos(2*phase)+0.000907*Math.sin(2*phase)-0.002697*Math.cos(3*phase)+0.00148*Math.sin(3*phase);
  const latitude=37.75*radians,longitude=15;
  const utcMinutes=now.getUTCHours()*60+now.getUTCMinutes();
  const hourAngle=((utcMinutes+equationOfTime+4*longitude)/4-180)*radians;
  const sinElevation=Math.sin(latitude)*Math.sin(declination)+Math.cos(latitude)*Math.cos(declination)*Math.cos(hourAngle);
  return sinElevation<=Math.sin(-0.833*radians);
}
function renderEtnaCamera(e,now=new Date()){
  const thermalPriority=['ENT','EMOT','EMCT','EBT'];
  const available=(e.webcams||[]).filter(camera=>camera.available&&camera.image_url);
  const thermal=thermalPriority.map(code=>available.find(camera=>String(camera.code).toUpperCase()===code)).filter(Boolean);
  const afterDark=etnaAfterDark(now);
  const cameras=afterDark?thermal:[...available.filter(camera=>!thermal.includes(camera)),...thermal];
  const image=$('tvEtnaCamera'),card=image.closest('.tv-etna-camera');
  const version=JSON.stringify([cameras.map(camera=>camera.image_url),e.webcam_updated_utc,e.webcam_checked_at,afterDark]);
  if(image.dataset.cameraVersion===version)return;
  image.dataset.cameraVersion=version;
  image.hidden=false;
  const showCamera=index=>{
    const camera=cameras[index];
    if(!camera){
      image.onload=null;
      image.onerror=null;
      image.src='assets/baiamonte-logo.png';
      card?.classList.add('placeholder');
      $('tvEtnaCameraName').textContent='INGV surveillance';
      $('tvEtnaCameraTime').textContent=afterDark?'Thermal camera temporarily unavailable':'Camera temporarily unavailable';
      return;
    }
    const isThermal=thermal.includes(camera);
    const cameraVersion=[camera.image_url,e.webcam_updated_utc,e.webcam_checked_at].filter(Boolean).join('|');
    image.onerror=()=>showCamera(index+1);
    image.onload=()=>card?.classList.remove('placeholder');
    image.src=`${camera.image_url}${camera.image_url.includes('?')?'&':'?'}v=${encodeURIComponent(cameraVersion)}`;
    $('tvEtnaCameraName').textContent=isThermal?`${camera.name||camera.code} · Thermal infrared`:camera.name||'INGV camera';
    $('tvEtnaCameraTime').textContent=e.webcam_updated_utc?`Updated ${e.webcam_updated_utc} UTC`:e.webcam_checked_at?`Checked ${new Date(e.webcam_checked_at).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone})}`:'Official INGV image';
  };
  showCamera(0);
}
function renderEtnaDisplay(e){
  const activity=e.activity||{},active=Boolean(activity.active),status=$('tvEtnaStatus'),hero=$('tvEtnaHero'),events=e.seismic_events||[],notices=e.communications||[],ash=e.ash_advisory||{},magnitudes=events.filter(item=>item.magnitude!=null).map(item=>Number(item.magnitude)).filter(Number.isFinite),maxMagnitude=magnitudes.length?Math.max(...magnitudes):null;
  hero.className=`tv-etna-hero ${active?'erupting':'monitoring'}`;
  status.className=`traffic-status ${active?'warning':e.generated_at?'online':'offline'}`;
  status.textContent=active?'Official activity notice':e.fresh===false?'Cached official sources':e.generated_at?'Official monitoring':'Waiting for INGV';
  $('tvEtnaState').textContent=activity.label||'Checking official sources';
  const noticeIssuedAt=activity.vona_controls?(e.current_vona?.issued_at||activity.source?.issued_at):(activity.source?.sent_at||activity.since);
  $('tvEtnaDetail').textContent=active?`Notice issued ${noticeIssuedAt?new Date(noticeIssuedAt).toLocaleString([],{timeZone:displayTimeZone}):'recently'} · follow official instructions`:`Baiamonte · northern slopes · checked ${e.generated_at?new Date(e.generated_at).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'—'}`;
  renderEtnaCamera(e);
  const dateLabel=value=>{
    const stamp=Date.parse(value||'');
    return Number.isFinite(stamp)?new Date(stamp).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'—';
  };
  replaceTvOverflowList('tvEtnaNotices',notices.length?notices.map(item=>row(item.description,'',dateLabel(item.sent_at),/PRIMO COMUNICATO|NOTIFICA EVENTO/i.test(item.description))).join(''):'<div class="empty">No INGV notices available.</div>');
  $('tvEtnaAdvisoryNumber').textContent=ash.current?(ash.advisory_number?`VAAC ${ash.advisory_number}`:'CURRENT VAAC'):ash.status==='concluded'?'LAST VAAC · CONCLUDED':'VAAC ARCHIVE';
  $('tvEtnaMetrics').innerHTML=[
    ['Ash advisory',ash.current?'Active':ash.status==='concluded'?'Concluded':'No current advisory'],
    ['INGV aviation code',e.current_vona?.aviation_colour_code||activity.aviation_colour_code||'—'],
    ['Ash direction',ash.current?(ash.ash_direction||'Not reported'):'—'],
    ['Plume top',ash.current?(ash.plume_top||'Not reported'):'—'],
    ['12-hour outlook',ash.current?(ash.no_ash_expected_12h?'No ash expected':ash.forecast?.['12h']?'Ash forecast':'Not reported'):'—'],
    ['Last VAAC issue',dateLabel(ash.issued_at_iso)]
  ].map(([label,value])=>`<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`).join('');
  $('tvEtnaAdvisory').innerHTML=ash.eruption_details?`<p><b>${ash.current?'Current event':'Archived advisory'}</b> ${esc(ash.eruption_details)}</p>${ash.current&&ash.remarks?`<p><b>VAAC remarks</b> ${esc(ash.remarks)}</p>`:''}${ash.current&&ash.next_advisory?`<small>Next advisory · ${esc(ash.next_advisory)}</small>`:''}`:'';
  $('tvEtnaSeismicSummary').textContent=`INGV · ${events.length} IN 30 DAYS${maxMagnitude==null?'':` · MAX M${maxMagnitude.toFixed(1)}`}`;
  $('tvEtnaSeismicEvents').innerHTML=[...events].sort((a,b)=>Date.parse(b.time)-Date.parse(a.time)).slice(0,3).map(event=>`<div class="tv-etna-quake"><strong>${event.magnitude!=null&&Number.isFinite(Number(event.magnitude))?`M${Number(event.magnitude).toFixed(1)}`:'—'}</strong><b>${esc(event.place||'Etna region')}</b><small>${esc(dateLabel(event.time))}${event.depth_km==null?'':` · ${esc(event.depth_km)} km deep`}</small></div>`).join('')||'<div class="empty">No earthquakes in the current INGV feed.</div>';
}
function render(d){
  window.data=d;
  configuredCycleSeconds=Number(d.display?.cycle_seconds)||25;configuredMapBrightness=Math.min(180,Math.max(80,Number(d.display?.map_brightness_percent)||125));refreshSeconds=Number(d.display?.refresh_seconds)||120;cameraRefreshSeconds=Math.max(300,refreshSeconds);setMapBrightness(tvPreferences.mapBrightness??configuredMapBrightness);setCycleSeconds(tvPreferences.cycleSeconds??configuredCycleSeconds);setEtnaPage(d.display?.etna_enabled!==false);setLowPowerCameraPages();syncPageOptions();clearInterval(refreshTimer);refreshTimer=setInterval(refresh,Math.max(30,refreshSeconds)*1000);
  setDisplayTimeZone(d.display?.time_zone||'Europe/Rome');clock();
  configuredMapZoom.weather=Math.min(6,Math.max(0,Number(d.display?.weather_zoom_level)||0));const weatherZoom=mapZoomOverride.weather??configuredMapZoom.weather,weatherFrame=$('weatherRadarFrame');if(weatherFrame&&weatherFrame.dataset.zoom!==String(weatherZoom)){weatherFrame.dataset.zoom=String(weatherZoom);setManagedFrameSource(weatherFrame,`traffic-app/adsb/?tv=map&weather=1&zoom=${weatherZoom}`,9)}$('tvWeatherZoom').textContent=`ZOOM ${weatherZoom}`;
  configuredMapZoom.adsb=Math.min(20,Math.max(-6,Number(d.display?.adsb_zoom_level)||0));configuredMapZoom.ais=Math.min(20,Math.max(-6,Number(d.display?.ais_zoom_level)||0));const adsbZoom=mapZoomOverride.adsb??configuredMapZoom.adsb,aisZoom=mapZoomOverride.ais??configuredMapZoom.ais,adsbTargetSize=Math.min(180,Math.max(20,Number(d.display?.adsb_target_size_percent)||115)),aisTargetSize=Math.min(180,Math.max(20,Number(d.display?.ais_target_size_percent)||100)),adsbFrame=$('adsbTrafficFrame'),aisFrame=$('aisTrafficFrame'),aisOverlay=$('aisTrafficMap'),adsbKey=`${adsbZoom}:${adsbTargetSize}`,aisKey=`${aisZoom}:${aisTargetSize}`;if(aisOverlay)aisOverlay.style.setProperty('--ais-overlay-scale',String(aisTargetSize/100));if(adsbFrame&&adsbFrame.dataset.mapConfig!==adsbKey){adsbFrame.dataset.mapConfig=adsbKey;setManagedFrameSource(adsbFrame,`traffic-app/adsb/display?map_zoom=${adsbZoom}&target_size=${adsbTargetSize}`,5)}if(aisFrame&&aisFrame.dataset.mapConfig!==aisKey){aisFrame.dataset.mapConfig=aisKey;setManagedFrameSource(aisFrame,`traffic-app/ais/tv?area=baiamonte&map_zoom=${aisZoom}&target_size=${aisTargetSize}`,6)}
  document.documentElement.dataset.tvTheme=['dark','light'].includes(d.display?.theme)?d.display.theme:'auto';const controlToggle=$('controlToggle');if(controlToggle)controlToggle.hidden=d.display?.controls_enabled===false;
  renderAirportDisplay(d.airport||{});
  const dash=d.dashboard,g=d.grapes,m=g.metrics||{},stage=d.vineyard_stage||{},weatherRows=dash.weather||[],latest=d.today_weather||weatherRows[weatherRows.length-1]||{},solar=d.solar||{},estate=d.estate||{},projection=d.projections||{},working=projection.working||{},productionPlan=projection.production_plan||{},varietalWines=productionPlan.wines||projection.varietal_program?.planning?.wines||[],harvestRows=tvHarvestSchedule(g),nextPick=harvestRows.find(x=>!x.actual&&x.date&&new Date(`${x.date}T12:00:00`)>=new Date())||harvestRows.find(x=>!x.actual)||harvestRows[0],nextPickKg=nextPick?.planned_kg==null?null:Number(nextPick.planned_kg),nextPickCrates=nextPickKg==null?null:nextPickKg/15,harvestDateSummary=harvestRows.map(item=>`${item.name} ${tvHarvestDate(item)}${item.actual?' ✓':''}`).join(' · ');
  const currentCondition=latest.condition||(d.weather_forecast||[])[0]?.condition||'Current conditions',currentWeatherScene=tvWeatherMotion(currentCondition,latest.wind_kph);
  const cistern=d.cistern_level||{},cisternDetail=cistern.observed_at?`${cistern.stale?'Last accepted':'Camera reading'} · ${tvHarvestDate({date:String(cistern.observed_at).slice(0,10)})}`:'Awaiting accepted reading',wineYield=projection.wine_yield_conversion||{},wineYieldLabel=wineYield.label||`${fmt(projection.planning_conversion_l_per_kg)} L estimated wine per kg grapes`;
  const visual=d.vineyard_visual||{},visualNode=$('tvVisualWatch'),visualCaptured=visual.captured_at?new Date(visual.captured_at).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'waiting';if(visualNode){const etnaVisual=visual.etna_visibility==='clear'?(visual.etna_activity==='none'?'Visible · quiet':visual.etna_summary):(visual.etna_visibility||'Not assessed'),visualStale=visual.stale===true;visualNode.className=`tv-visual-watch ${esc(visualStale?'review':visual.status||'learning')}`;const markup=`<div class="tv-visual-thumb">${visual.snapshot_available?`<img src="api/vineyard-visual/snapshot?v=${encodeURIComponent(visual.captured_at||'latest')}" alt="Vineyard North fixed view with Mount Etna summit region">`:''}</div><span><small>VINEYARD NORTH · FIXED-VIEW EVIDENCE</small><b>${esc(visualStale?'Observation stale':visual.status_label||'Building daylight baseline')}</b></span><span><small>CANOPY SIGNAL</small><b>${esc(visual.canopy_trend||'Learning')}</b></span><span><small>ETNA SUMMIT</small><b>${esc(etnaVisual)}</b></span><span><small>VISIBILITY</small><b>${esc(visual.visibility||'Not assessed')}</b></span><span class="tv-visual-summary"><small>${visualStale?'LAST GOOD IMAGE':'OBSERVATION'} · ${esc(visualCaptured)}</small><b>${esc(visualStale?(visual.last_error||'The hourly fixed-view observation is overdue.'):visual.summary||'Waiting for a suitable daylight observation.')}</b></span>`;if(visualNode.dataset.markup!==markup){visualNode.innerHTML=markup;visualNode.dataset.markup=markup}}
  const solarSources=solar.sources||{},solarRange=solar.range_today||{},solarDetail=[solar.current_power?.source||solarSources.actual||solarSources.forecast,solar.forecast_energy_today?`${solar.forecast_energy_today.source==='Baiamonte local forecast'?'Local':'Solcast'} ${solarValue(solar.forecast_energy_today)} today`:null].filter(Boolean).join(' · ')||'sensor unavailable';
  $('todayMetrics').innerHTML=metric(solar.current_power_is_forecast?'Forecast now':'Solar input',solarValue(solar.current_power),solarDetail)+metric(stage.harvest_complete?'Vintage harvested':'Fruit received',m.total_fruit_received_kg==null?'—':`${fmt(m.total_fruit_received_kg)} kg`,`${fmt(m.estate_harvested_kg||0)} estate + ${fmt(m.purchased_fruit_kg||0)} purchased`)+metric('Working wine outlook',working.wine_l==null?'—':`${fmt(working.wine_l)} L`,working.bottle_equivalents==null?wineYieldLabel:`${fmt(working.bottle_equivalents)} bottle equivalents · ${wineYieldLabel}`)+metric(stage.harvest_complete?'Current stage':'Harvest calendar',stage.harvest_complete?(stage.name||'Post-harvest'):tvHarvestCalendar(harvestRows),stage.harvest_complete?`Next · ${stage.next_stage||'dormancy'}`:harvestRows.length?harvestRows.map(item=>item.name).join(' · '):'add picking dates')+metric('Open work',dash.counts.open_tasks,'planned or in progress')+tvBatteryMetric(d.battery)+metric('Cistern',cistern.level_percent==null?'—':`${fmt(cistern.level_percent)}%`,cisternDetail);
  const tvSolarRange=$('tvSolarRange'),hasSolarRange=solarRange.low!=null&&solarRange.likely!=null&&solarRange.high!=null;tvSolarRange.hidden=!hasSolarRange;if(hasSolarRange){const low=Number(solarRange.low),likely=Number(solarRange.likely),high=Number(solarRange.high),position=high>low?Math.max(0,Math.min(100,(likely-low)/(high-low)*100)):50,unit=solarRange.unit||'kWh';tvSolarRange.innerHTML=`<span>SOLCAST TODAY</span><b>${fmt(low)} ${esc(unit)}<small>cloudier P10</small></b><div class="tv-solar-track"><i style="left:${position}%"></i></div><b class="likely">${fmt(likely)} ${esc(unit)}<small>most likely P50</small></b><b>${fmt(high)} ${esc(unit)}<small>sunnier P90</small></b>`}
  const todayWeatherTime=value=>value?new Date(value).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'';
  const weatherFieldTime=key=>(latest.older_fields||[]).includes(key)?todayWeatherTime(latest.field_times?.[key]):'';
  for(const [id,key,label,unit] of [
    ['tvTemp','temp_c','Temperature','°C'],['tvHumidity','humidity_pct','Humidity','%'],
    ['tvRain','rain_mm','Rain today',' mm'],['tvWind','wind_kph','Wind',' km/h']
  ]){
    const value=latest[key],fieldTime=weatherFieldTime(key),node=$(id);
    node.textContent=value==null?'—':fmt(value)+unit;
    node.previousElementSibling.textContent=value==null?`${label} · unavailable`:fieldTime?`${label} · ${fieldTime}`:label;
  }
  const weatherDerived=window.BaiamonteWeatherEffects?.derived(latest.temp_c,latest.humidity_pct)||{},dayAgo=Date.now()-86400000,recentWeather=weatherRows.filter(item=>{const at=new Date(item.observed_at).getTime();return Number.isFinite(at)&&at>=dayAgo}),recentTemperatures=recentWeather.filter(item=>item.temp_c!=null).map(item=>Number(item.temp_c)).filter(Number.isFinite),recentGusts=recentWeather.map(item=>Number(item.wind_gust_kph??item.wind_kph)).filter(Number.isFinite),recentPressure=recentWeather.map(item=>Number(item.pressure_hpa)).filter(Number.isFinite),recentSolar=recentWeather.map(item=>Number(item.solar_wm2)).filter(Number.isFinite),temperatureRange=recentTemperatures.length?`${fmt(Math.min(...recentTemperatures))}–${fmt(Math.max(...recentTemperatures))}°`:'—',peakGust=recentGusts.length?`${fmt(Math.max(...recentGusts))} km/h`:'—',pressureDelta=recentPressure.length>1?recentPressure[recentPressure.length-1]-recentPressure[0]:null,pressureTrend=pressureDelta==null?'—':`${pressureDelta>0?'↑':pressureDelta<0?'↓':'→'} ${fmt(Math.abs(pressureDelta))} hPa`,solarPeak=recentSolar.length?`${fmt(Math.max(...recentSolar))} W/m²`:'—',forecastRain=(d.weather_forecast||[]).slice(0,3).reduce((total,item)=>total+(Number(item.precipitation)||0),0),airportWeather=d.airport?.metar||{},airportLabel=d.airport?.iata||d.airport?.icao||'LICC';
  $('tvTodayCondition').innerHTML=`<i aria-hidden="true">${esc(weatherIcon(currentWeatherScene))}</i>${esc(String(currentCondition).replace(/[_-]/g,' '))}`;$('tvTodayWeatherAge').textContent=latest.observed_at?`GW2000 · latest ${todayWeatherTime(latest.observed_at)}`:'GW2000 · unavailable';
  $('tvTodayWeatherDetail').innerHTML=[['Feels like',latest.feels_like_c,'°C'],['Gust',latest.wind_gust_kph,' km/h'],['Pressure',latest.pressure_hpa,' hPa'],['Solar',latest.solar_wm2,' W/m²'],['UV',latest.uv_index,''],['Leaf wetness',latest.leaf_wetness_pct,'%'],['Soil',latest.soil_moisture_pct,'%'],['Dew point',latest.dew_point_c??weatherDerived.dewPoint,'°C'],['VPD',latest.vpd_kpa??weatherDerived.vpd,' kPa'],['24h range',temperatureRange,'']].map(item=>`<span><small>${esc(item[0])}</small><b>${typeof item[1]==='string'?esc(item[1]):item[1]==null?'—':fmt(item[1])+item[2]}</b></span>`).join('');
  const todayForecast=(d.weather_forecast||[]).slice(0,3);$('tvTodayForecast').innerHTML=todayForecast.length?todayForecast.map(item=>{const scene=weatherScene(item.condition,item.wind_speed),dateValue=item.datetime||item.date;return`<span><time>${dateValue?new Date(dateValue).toLocaleDateString([],{weekday:'short',day:'numeric',timeZone:displayTimeZone}):'Forecast'}</time><i aria-hidden="true">${esc(weatherIcon(scene))}</i><b>${item.temperature==null?'—':fmt(item.temperature)+'°'}${item.templow==null?'':' / '+fmt(item.templow)+'°'}</b><small>${item.precipitation_probability!=null?fmt(item.precipitation_probability)+'% rain':item.precipitation!=null?fmt(item.precipitation)+' mm rain':esc(String(item.condition||'Outlook').replace(/[_-]/g,' '))}</small></span>`}).join(''):`<span><time>LAST 24H</time><b>${temperatureRange}</b><small>temperature range</small></span><span><time>PEAK WIND</time><b>${peakGust}</b><small>station observations</small></span><span><time>SOIL</time><b>${latest.soil_moisture_pct==null?'—':fmt(latest.soil_moisture_pct)+'%'}</b><small>latest moisture</small></span>`;
  const observedLabel=latest.observed_at?new Date(latest.observed_at).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone}):'Waiting';$('tvWeatherUpdated').className=`traffic-status ${latest.temp_c==null?'offline':'online'}`;$('tvWeatherUpdated').textContent=latest.temp_c==null?'GW2000 unavailable':`GW2000 updated ${observedLabel}`;
  $('tvWeatherCurrent').className=`card tv-weather-current scene-${esc(currentWeatherScene||'unknown')}`;$('tvWeatherCurrent').innerHTML=`<i class="tv-weather-current-icon" aria-hidden="true">${esc(weatherIcon(currentWeatherScene))}</i><div><small>RIGHT NOW AT BAIAMONTE</small><h2>${esc(String(currentCondition).replace(/[_-]/g,' '))}</h2><span>${latest.wind_kph==null?'Wind —':fmt(latest.wind_kph)+' km/h wind'} · ${latest.rain_mm==null?'Rain —':fmt(latest.rain_mm)+' mm rain'}</span></div><strong>${latest.temp_c==null?'—':fmt(latest.temp_c)+'°C'}</strong>`;
  replaceTvOverflowList('tvWeatherStats',[['Temperature',latest.temp_c,'°C'],['Feels like',latest.feels_like_c,'°C'],['Humidity',latest.humidity_pct,'%'],['Dew point',latest.dew_point_c??weatherDerived.dewPoint,'°C'],['VPD',latest.vpd_kpa??weatherDerived.vpd,' kPa'],['Rain today',latest.rain_mm,' mm'],['Rain rate',latest.rain_rate_mm_h,' mm/h'],['Wind',latest.wind_kph,' km/h'],['Gust',latest.wind_gust_kph,' km/h'],['Max gust',latest.gust_max_today_kph,' km/h'],['Pressure',latest.pressure_hpa,' hPa'],['Solar',latest.solar_wm2,' W/m²'],['UV index',latest.uv_index,''],['Leaf wetness',latest.leaf_wetness_pct,'%'],['Soil moisture',latest.soil_moisture_pct,'%'],['Soil temp',latest.soil_temp_c,'°C']].map(item=>`<div><span>${esc(item[0])}</span><strong>${item[1]==null?'—':fmt(item[1])+item[2]}</strong></div>`).join(''));
  replaceTvOverflowList('tvWeatherForecast',(d.weather_forecast||[]).slice(0,6).map(item=>{const scene=weatherScene(item.condition,item.wind_speed);return`<div class="scene-${esc(scene||'unknown')}"><i class="weather-forecast-icon" aria-hidden="true">${esc(weatherIcon(scene))}</i><time>${item.datetime?new Date(item.datetime).toLocaleDateString([],{weekday:'short',day:'numeric',timeZone:displayTimeZone}):'—'}</time><span><b>${esc(String(item.condition||'Forecast').replace(/_/g,' '))}</b><small>${item.precipitation==null?'Rain —':fmt(item.precipitation)+' mm rain'} · ${item.wind_speed==null?'Wind —':fmt(item.wind_speed)+' km/h'}</small></span><strong>${item.temperature==null?'—':fmt(item.temperature)+'°'}<small>${item.templow==null?'':' / '+fmt(item.templow)+'°'}</small></strong></div>`}).join('')||'<div class="empty">Home Assistant forecast is unavailable.</div>');
  $('tvWeatherContext').innerHTML=[['24H TEMPERATURE',temperatureRange,`${recentWeather.length} estate observations`,'station'],['PEAK GUST',peakGust,`solar peak ${solarPeak}`,'wind'],['PRESSURE TREND',pressureTrend,latest.pressure_hpa==null?'GW2000 pressure unavailable':`${fmt(latest.pressure_hpa)} hPa now`,'pressure'],['3-DAY RAIN',`${fmt(forecastRain)} mm`,'Home Assistant forecast total','forecast'],[`${airportLabel} AVIATION`,airportWeather.flight_category||'Waiting',airportWeather.temperature_c==null?'METAR unavailable':`${fmt(airportWeather.temperature_c)}°C · ${airportWeather.wind_speed_kt==null?'wind —':fmt(airportWeather.wind_speed_kt)+' kt'} · ${airportWeather.visibility_sm==null?'visibility —':fmt(airportWeather.visibility_sm)+' sm'}`,'aviation'],['RADAR SOURCE','LIVE','RainViewer through local no-key proxy','radar']].map(item=>`<div class="${item[3]}"><span>${esc(item[0])}</span><strong>${esc(item[1])}</strong><small>${esc(item[2])}</small></div>`).join('');
  const weatherAdvisories=d.weather_alerts||[],weatherAdviceNode=$('tvWeatherAdvisories');weatherAdviceNode.hidden=!weatherAdvisories.length;weatherAdviceNode.innerHTML=weatherAdvisories.slice(0,3).map(item=>`<div class="tv-weather-advisory ${esc(item.severity)}"><i></i><span><b>${esc(item.title)}</b><small>${esc(item.timing)} - ${esc(item.action)}</small></span></div>`).join('');
  $('tvSeasonTitle').textContent=stage.name||'Vineyard year';$('tvSeasonNext').textContent=stage.next_stage?`NEXT · ${stage.next_stage}`:'CURRENT STAGE';$('tvSeasonAtGlance').innerHTML=`<div class="tv-season-summary"><span>${stage.harvest_complete?'HARVEST COMPLETE':'CURRENT SEASON'}</span><strong>${esc(stage.summary||'Matching work to the vineyard year.')}</strong><small>${stage.last_harvest_date?`Last harvest ${esc(tvHarvestDate({date:stage.last_harvest_date},true))} · `:''}${stage.harvested_kg?fmt(stage.harvested_kg)+' kg recorded · ':''}${esc(stage.basis||'vineyard calendar')}</small></div>${(stage.focus||[]).map(item=>`<div class="tv-season-focus"><span>${esc(item.label||'FOCUS')}</span><strong>${esc(item.title||'—')}</strong><small>${esc(item.detail||'')}</small></div>`).join('')}`;
  $('tvEstate').textContent=`${fmt(estate.vineyard_area_ha)} ha · ${fmt(estate.block_count)} blocks · ${fmt(estate.variety_count)} varieties · ${estate.location||'Etna'}`;
  const doneStatus=value=>['complete','completed','cancelled','canceled','closed','done','finished','resolved','archived'].includes(String(value||'').toLowerCase()),completionTitle=value=>/^(completed|completato)(\b|\s*[—-])/i.test(String(value||'').trim()),workItemDone=item=>doneStatus(item?.status||item?.task_status||item?.state)||completionTitle(item?.title),tvHospitality=(dash.hospitality_events||[]).filter(item=>item.status!=='completed'&&workCalendarLocal(item.end_at||item.start_at)>=workCalendarLocal(new Date().toISOString()).slice(0,10)),todayWorkKey=new Intl.DateTimeFormat('en-CA',{timeZone:displayTimeZone,year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()),todayCanonicalTasks=d.system_status?.planning?.work_items?.length?d.system_status.planning.work_items:(dash.tasks||[]),nextWork=[...todayCanonicalTasks.filter(x=>!workItemDone(x)&&(!x.due_date||String(x.due_date).slice(0,10)>=todayWorkKey)).map(x=>({...x,_when:x.due_date?`${String(x.due_date).slice(0,10)}T12:00:00`:'9999-12-31'})),...tvHospitality.map(x=>({...x,category:'Hospitality',_when:x.start_at}))].sort((a,b)=>String(a._when).localeCompare(String(b._when)));replaceTvOverflowList('tvTasks',nextWork.map(x=>x.category==='Hospitality'?row(x.title,`${x.guest_count} guests`,new Date(x.start_at).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone})):row(x.title,x.block_code||x.category||'Estate work',x.due_date?new Date(`${String(x.due_date).slice(0,10)}T12:00:00`).toLocaleDateString([],{month:'short',day:'numeric'}):'')).join('')||'<div class="empty">No current work or hospitality is scheduled.</div>');
  const planningStatus=d.system_status?.planning||{};$('tvWorkContext').innerHTML=`<span><small>Open</small><b>${esc(String(dash.counts?.open_tasks??nextWork.length))}</b></span><span><small>Hospitality</small><b>${esc(String(tvHospitality.length))}</b></span><span><small>Planning</small><b>${planningStatus.calendar_connected&&planningStatus.tasks_connected?'Connected':'Review'}</b></span>`;
  const allServiceLights=d.system_status?.services||[],serviceLights=[...allServiceLights.slice(0,6),...allServiceLights.filter(item=>item.code==='lte')].filter((item,index,rows)=>rows.findIndex(other=>other.code===item.code)===index),networkLights=tvStatusSummary(d.system_status?.network,'network','Network'),powerLights=tvStatusSummary(d.power_indicators,'power','Power');
  $('tvSystemLights').innerHTML=serviceLights.map(item=>tvLight(item,'service')).join('')+networkLights.map(item=>tvLight(item,'network')).join('');
  $('tvPowerLights').innerHTML=powerLights.map(item=>tvLight(item,'power')).join('');
  renderTvUrgentFinding(d,dash);
  renderTodayTreatmentDecision(d.next_treatment_decision||{},latest);
  renderIntelligenceAlerts(dash);
  $('vintageYear').textContent=year;
  $('vintageMetrics').innerHTML=metric('Estate plan',m.planned_kg==null?'—':`${fmt(m.planned_kg)} kg`,'recorded vineyard plan')+metric('Fruit received',m.total_fruit_received_kg==null?'—':`${fmt(m.total_fruit_received_kg)} kg`,`${fmt(m.estate_harvested_kg||0)} estate + ${fmt(m.purchased_fruit_kg||0)} purchased`)+metric('Estate complete',m.completion_pct==null?'—':`${fmt(m.completion_pct)}%`,'estate harvest against plan')+metric('Cellar',m.cellar_volume_l==null?'—':`${fmt(m.cellar_volume_l)} L`,'current vintage lots')+metric('Working crates',working.crates_15kg==null?'—':fmt(working.crates_15kg),'recorded + remaining-equivalent')+metric('750 ml bottles',working.bottle_equivalents==null?'—':fmt(working.bottle_equivalents),'equivalent output');
  $('tvVintageSchedule').innerHTML=harvestRows.slice(0,3).map(item=>`<article class="${item.actual?'actual':'predicted'}"><div><span>${item.actual?'PICKED · ACTUAL':'HARVEST OUTLOOK'}</span><h3>${esc(item.name)}</h3></div><strong>${esc(tvHarvestDate(item))}</strong><small>${esc(tvHarvestGdd(item))}</small><i>${item.actual?'✓':item.confidence?esc(item.confidence):'MODEL'}</i></article>`).join('')||'<div class="empty">No harvest schedule is available yet.</div>';
  $('tvVarieties').innerHTML=(g.varieties||[]).map(x=>`<div class="variety"><div><b>${esc(x.name)}</b><small>${fmt(x.estate_harvested_kg||0)} kg estate + ${fmt(x.purchased_fruit_kg||0)} kg purchased = ${fmt(x.harvested_kg||0)} kg received</small></div><div class="track"><i style="width:${Math.min(100,Number(x.completion_pct||0))}%"></i></div><strong>${x.completion_pct==null?'—':fmt(x.completion_pct)+'% estate'}</strong></div>`).join('')||'<div class="empty">No variety plan for this vintage.</div>';
  const dbAllocations=projection.grape_allocations||[],dbOutputs=projection.wine_outputs||[],allocationText=dbAllocations.map(item=>`${item.grape_name}: ${fmt(item.total_kg)} kg / ${fmt(item.total_crates_15kg)} crates`).join(' · '),outputText=dbOutputs.map(item=>`${item.finished_wine}: ${fmt(item.wine_l)} L / ${fmt(item.bottles_750ml)} bottles`).join(' · '),fruitPlan=allocationText||(nextPickKg==null?'Waiting for plan':`${fmt(nextPickKg)} kg · ${fmt(nextPickCrates)} crates`),winePlan=outputText||(working.wine_l==null?'Waiting for plan':`${fmt(working.wine_l)} L · ${fmt(working.bottle_equivalents)} bottles`),blendOutput=dbOutputs.find(item=>/blend/i.test(item.finished_wine));
  $('tvVintagePlan').innerHTML=[['Next pick',nextPick?`${nextPick.name} · ${tvHarvestDate(nextPick)}`:'Not scheduled'],['Fruit allocation',fruitPlan],['Estimated wine output',`${winePlan} · ${wineYieldLabel}`],['Vinification',blendOutput?.composition||'Separate varietal wines']].map(item=>`<div title="${esc(item[1])}"><span>${esc(item[0])}</span><b>${esc(item[1])}</b></div>`).join('');
  const planBasis=projection.basis==='recorded estate and purchased fruit plus remaining damage-adjusted estate forecast'?'recorded estate harvest and purchased fruit, plus only the remaining estate forecast':projection.basis==='damage-adjusted production forecast'?'current database forecast with approved, vintage-specific damage adjustments':projection.basis==='separate varietal program'?'current separate-varietal production targets and grape allocations':projection.basis==='harvest plan'?'current database harvest plans':'recorded fruit received and vineyard planning data';$('tvVintagePlanBasis').innerHTML=`<b>PLAN BASIS</b><span>${esc(planBasis)} · purchased fruit increases production but never estate yield or estate-plan completion · ${esc(wineYieldLabel)}. ${esc(wineYield.typical_range_label||'Typical red-wine yield is 0.67–0.70 L/kg.')} Actual harvest and cellar volume replace estimates when recorded.</span>`;
  const outlook=projection.production_forecast_totals||[],forecastRows=projection.production_forecasts||[];$('tvProductionOutlook').innerHTML=outlook.length?`<div class="production-outlook-head"><span>Year</span><span>Grecanico</span><span>Nerello</span><span>Grenache</span><span>Total</span><span>15 kg crates</span></div>${outlook.map(total=>{const rows=forecastRows.filter(item=>Number(item.vintage_year)===Number(total.vintage_year)),kg=name=>{const row=rows.find(item=>String(item.variety_name).includes(name));return row?.adjusted_grape_kg??row?.grape_kg};return `<div><b>${esc(total.vintage_year)}</b><span>${fmt(kg('Grecanico'))}</span><span>${fmt(kg('Nerello'))}</span><span>${fmt(kg('Grenache'))}</span><strong>${fmt(total.grape_kg)} kg</strong><em>${fmt(total.crates_15kg)}</em></div>`}).join('')}`:'<div class="empty">No multi-year production outlook has been recorded.</div>';
  const prior=g.prior_vintage||{},priorKg=Number(prior.grapes_kg),delta=Number.isFinite(priorKg)&&priorKg>0&&working.grapes_kg!=null?(Number(working.grapes_kg)-priorKg)/priorKg*100:null;$('tvVintageCompare').innerHTML=`<span>WORKING PLAN VS ${esc(prior.vintage_year||'PRIOR VINTAGE')}</span><b>${delta==null?'No comparable prior total':`${delta>=0?'+':''}${fmt(delta)}% grapes`}</b><small>${prior.grapes_kg==null?'Prior totals will appear when recorded':`${fmt(prior.grapes_kg)} kg grapes · ${fmt(prior.wine_l)} L wine · observed historical production yield ${fmt(projection.historical_conversion_l_per_kg)} L wine/kg grapes`}</small>`;
  const pressureHistory=d.pressure_history||[],currentPressure=(d.pressure||[]).filter((x,i,a)=>a.findIndex(y=>y.disease_code===x.disease_code)===i);
  const leadPressure=currentPressure[0],freshness=d.pressure_freshness||{};
  const assessmentTime=freshness.assessed_at?communicationTime(freshness.assessed_at):'unknown';
  const weatherTime=freshness.weather_at?communicationTime(freshness.weather_at):'unknown';
  const pressureAction=freshness.current&&leadPressure?.suggested_action?tvRoleText(leadPressure.suggested_action):'';
  const pressureCards=currentPressure.slice(0,4).map(item=>{
    const history=pressureHistory.filter(row=>row.disease_code===item.disease_code).slice(-14);
    const score=Number(item.risk_score),delta=history.length>1?score-Number(history[0].risk_score):null;
    const direction=delta>=5?'rising':delta<=-5?'falling':'stable';
    const trend=delta==null?'Trend unavailable':`${delta>=0?'+':''}${fmt(delta)} pts · ${history.length} days`;
    return `<div class="pressure ${esc(item.risk_level)}"><header><b>${esc(item.disease_name)}</b><span>${fmt(score)}<small>/100</small></span></header><div class="tv-risk-gauge" aria-hidden="true"><i style="width:${Math.max(0,Math.min(score,100))}%"></i></div>${pressureSparkline(history,score,direction)}<footer><strong>${esc(item.risk_level)}</strong><small>${esc(trend)}</small></footer></div>`;
  }).join('');
  $('tvPressure').innerHTML=leadPressure?`<section class="tv-pressure-lead ${esc(leadPressure.risk_level)}"><div><small>${freshness.current?'LEAD SCREENING RISK':'LAST SCREENING · STALE DATA'}</small><h3>${esc(leadPressure.disease_name)} <b>${fmt(leadPressure.risk_score)}</b></h3></div><span>${esc(leadPressure.risk_level)}</span><p>${esc(stage.name||'Vineyard')} · ${freshness.scouting_count?`${freshness.scouting_count} recent scouting records`:'No recent scouting evidence'}${freshness.leaf_wetness_available===false?' · leaf wetness unavailable':''}</p><em>Assessed ${esc(assessmentTime)} · Weather ${esc(weatherTime)}</em>${pressureAction?`<p class="tv-pressure-action">${esc(pressureAction)}</p>`:''}</section><div class="tv-pressure-grid">${pressureCards}</div>`:'<div class="empty">No disease assessment yet.</div>';
  const contextItem=(label,value,detail,state='')=>`<div class="${esc(state)}"><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(detail)}</small></div>`;
  $('tvVintageContext').innerHTML=contextItem('Current weather',latest.temp_c==null?currentCondition:`${fmt(latest.temp_c)}°C · ${fmt(latest.humidity_pct)}% RH`,latest.rain_mm==null?currentCondition:`${fmt(latest.rain_mm)} mm rain · ${fmt(latest.wind_kph)} km/h wind`,'weather')+contextItem('Next harvest',nextPick?.name||'Not scheduled',nextPick?`${tvHarvestDate(nextPick)} · ${nextPickKg==null?'quantity pending':fmt(nextPickKg)+' kg'}`:'Add a picking date','harvest')+contextItem(freshness.current?'Lead field pressure':'Last field pressure',leadPressure?`${leadPressure.disease_name} · ${fmt(leadPressure.risk_score)}/100`:'No current assessment',leadPressure?`${leadPressure.risk_level||'screening'} · ${freshness.current?'screening':'stale data'}`:'Weather sync will calculate pressure','pressure')+contextItem('Estate resources',cistern.level_percent==null?'Cistern —':`Cistern ${fmt(cistern.level_percent)}%`,solar.current_power?.value==null?'Solar reading unavailable':`${solarValue(solar.current_power)} solar now`,'resources');
  $('tvProjection').innerHTML=working.grapes_kg==null?'<div class="empty">Add a harvest plan to calculate projections.</div>':`<strong>${fmt(working.grapes_kg)} kg</strong><span>${fmt(working.recorded_crates??working.crates_15kg)} actual crates${working.projected_crates?` + ${fmt(working.projected_crates)} projected ${fmt(working.crate_weight_kg||productionPlan.crate_weight_kg||15)} kg crates`:''}</span><span>${fmt(working.wine_l)} L estimated wine · ${fmt(working.bottle_equivalents)} bottles</span><small>${esc(wineYieldLabel)} · ${esc(projection.basis)} · actual volume replaces estimate</small>`;
  $('tvLabs').innerHTML=labDecisionBrief(d.labs);
  const planning=d.system_status?.planning||{},today=workCalendarLocal(new Date().toISOString()).slice(0,10);
  const canonicalTasks=planning.work_items?.length?planning.work_items:(dash.tasks||[]);
  const titleKey=value=>String(value||'').toLowerCase().replace(/[^a-z0-9à-ÿ]+/g,' ').trim();
  const completedTitles=new Set(canonicalTasks.filter(workItemDone).map(item=>titleKey(item.title)));
  const tasks=canonicalTasks.filter(item=>!workItemDone(item));
  const issues=(dash.issues||[]).filter(item=>!['resolved','closed','deferred'].includes(item.status));
  const forecastDecision=d.next_treatment_decision||{};
  const calendarEvents=(planning.events||[]).filter(item=>item.kind!=='recorded_labor'&&!completedTitles.has(titleKey(item.summary)));
  const fieldKinds=new Set(['treatment_plan','harvest_projection','treatment_forecast']);
  const workKinds=new Set(['work','planned_work','issue_due']);
  const priorities=[...tasks.map(item=>({title:item.title,day:item.due_date,priority:item.priority})),
    ...issues.map(item=>({title:item.issue_text,day:item.due_date,priority:item.priority}))];
  const attention=priorities.map(item=>({...item,day:workCalendarLocal(item.day).slice(0,10)}))
    .filter(item=>item.day&&item.day<=today||['high','urgent','critical'].includes(item.priority))
    .sort((a,b)=>(a.day||'9999').localeCompare(b.day||'9999'));
  const items=workCalendarEntries([
    ...calendarEvents.map(item=>workCalendarItem(item.kind==='issue_due'?item.summary.replace(/^Issue due · /,''):item.summary,fieldKinds.has(item.kind)?'field':workKinds.has(item.kind)?'work':'shared',
      item.start,item.end,item.all_day,item.all_day&&item.kind==='google_calendar')),
    ...priorities.map(item=>workCalendarItem(item.title,'work',item.day,'',true)),
    ...(dash.hospitality_events||[]).map(item=>workCalendarItem(item.title,'hospitality',item.start_at,item.end_at)),
    ...(planning.items||[]).filter(item=>!doneStatus(item.status)&&!completedTitles.has(titleKey(item.summary||item.item)))
      .map(item=>workCalendarItem(item.summary||item.item,'shared',workCalendarLocal(item.due).slice(0,10),'',true)),
    workCalendarItem(`Treatment forecast · ${tvRoleText(forecastDecision.headline||'Field review')}`,'field',forecastDecision.window_start,'',true),
  ]);
  currentWorkCalendar={today,items,attention,connected:planning.calendar_connected};
  $('tvPlanningContext').innerHTML=contextItem('Conditions now',latest.temp_c==null?currentCondition:`${fmt(latest.temp_c)}°C · ${fmt(latest.humidity_pct)}% RH`,'Estate weather','weather')+
    contextItem('Next harvest',nextPick?.name||'Not scheduled',nextPick?tvHarvestDate(nextPick):'Awaiting picking date','harvest')+
    contextItem('Treatment outlook',forecastDecision.timing_label||'Checking evidence',tvRoleText(forecastDecision.headline||'Agronomist review required'),'pressure')+
    contextItem('Estate readiness',`${tasks.length+issues.length} open · ${tvHospitality.length} hospitality`,planning.calendar_connected&&planning.tasks_connected?'Calendar and reminders connected':'Check source connections','resources');
  if(screen===7)drawWorkCalendar();
  const cellar=d.cellar||{},allTanks=cellar.tanks||[],tanks=allTanks.filter(tank=>Number(tank.volume_l||0)>0||Number(tank.level_pct||0)>0||(tank.wine_lot_id&&String(tank.status||'').toLowerCase()==='in_use')).sort((a,b)=>Number(b.level_pct||0)-Number(a.level_pct||0)||Number(b.volume_l||0)-Number(a.volume_l||0)),readingReview=cellarReadingReview(tanks),guardAlerts=cellar.guard_alerts||[],totalCapacity=tanks.reduce((sum,tank)=>sum+Number(tank.capacity_l||0),0),cellarMode=$('tvCellarMode');cellarMode.hidden=Boolean(cellar.demo);cellarMode.textContent=cellar.demo?'':'LIVE DATABASE RECORDS';$('tvCellarMetrics').innerHTML=metric('Occupied tanks',tanks.length,cellar.demo?'configured vessels with wine':'empty containers hidden')+metric('Volume',`${fmt(tanks.reduce((sum,tank)=>sum+Number(tank.volume_l||0),0))} L`,`${fmt(totalCapacity)} L occupied-vessel capacity`)+metric('Guard alerts',guardAlerts.length,guardAlerts.length?'verify readings':'within limits')+metric('Readings on file',`${readingReview.count} / ${tanks.length}`,'occupied vessels with a dated reading');$('tvTanks').innerHTML=tanks.slice(0,8).map(tank=>`<div class="tv-tank stage-${cellarStageClass(tank.stage||tank.status)} ${cellar.demo?'demo-tank':''} ${tank.guard_state==='warning'?'guard-warning':''}"><div class="tv-tank-vessel vessel-${vesselType(tank.container_type,tank.stage)}" data-vessel-type="${vesselType(tank.container_type,tank.stage)}"><i style="height:${Math.max(0,Math.min(100,Number(tank.level_pct||0)))}%"><span class="stage-motion" aria-hidden="true"></span></i><span class="vessel-hatch" aria-hidden="true"></span><b>${fmt(tank.level_pct)}%</b></div><div><h3>${esc(tank.name||tank.code)}${tank.guard_state==='warning'?'<em>CHECK</em>':''}</h3><span>${esc(tank.variety_summary||tank.lot_name||'Wine recorded')} · ${esc(tank.stage||tank.status||'')}</span><strong>${fmt(tank.volume_l)} / ${fmt(tank.capacity_l)} L</strong><small>${tank.temp_c==null?'Temp —':fmt(tank.temp_c)+'°C'} · ${tank.density_sg==null?'Density —':'SG '+fmt(tank.density_sg)} · ${tank.ph==null?'pH —':'pH '+fmt(tank.ph)}</small>${(tank.guard_messages||[]).length?`<p>${tank.guard_messages.map(esc).join(' · ')}</p>`:''}</div></div>`).join('')||'<div class="empty">No occupied cellar containers are recorded. Empty vessels remain available in Tank Records.</div>';replaceTvOverflowList('tvCellarReadingReview',readingReview.rows);
  renderEtnaDisplay(d.etna||{});
  renderCommunicationsDisplay(d.communications||{});
  const generatedAt=new Date(d.generated_at||Date.now());
  const displayReadingTime=Number.isFinite(generatedAt.getTime())?generatedAt:new Date();
  const displayReadingStatus=Date.now()-displayReadingTime.getTime()>90000?' · Refresh pending':'';
  $('updated').textContent=`Updated ${displayReadingTime.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',timeZone:displayTimeZone})}${displayReadingStatus} · Home Assistant + vineyard database`;
  setCameraPages(displayCameraPages(d));
  refreshCameras();
  $('offline').hidden=true;
  fitLabSamples();
  redraw();
}
let currentWorkCalendar,workCalendarPresence={},workCalendarPresenceLoading=false,workCalendarPresenceLastCheck=0;
function drawWorkCalendar(){
  if(!currentWorkCalendar)return;
  const height=$('tvWorkMonthGrid').clientHeight||window.innerHeight*.65;
  const capacity=height>=900?4:height>=560?3:2;
  renderWorkCalendar(currentWorkCalendar,workCalendarPresence,capacity);
}
async function refreshWorkCalendarPresence(){
  if(screen!==7||workCalendarPresenceLoading||Date.now()-workCalendarPresenceLastCheck<60000)return;
  workCalendarPresenceLoading=true;
  workCalendarPresenceLastCheck=Date.now();
  try{
    const reply=await fetch('api/work-calendar-presence',{cache:'no-store'});
    workCalendarPresence=reply.ok?(await reply.json()).days||{}:{};
    $('tvWorkPresenceLegend').hidden=!reply.ok;
  }catch(_error){workCalendarPresence={};$('tvWorkPresenceLegend').hidden=true}
  finally{
    workCalendarPresenceLoading=false;
    if(screen===7)drawWorkCalendar();
  }
}

let presenceChecked=0,presenceLoading=false,presenceRendered='';
function renderTvPresence(payload){
  const panel=$('tvPresence'),content=$('tvPresencePeople');
  const checked=Date.parse(payload?.checked_at);
  if(!Number.isFinite(checked)||Date.now()-checked>180000){panel.hidden=true;return}
  presenceChecked=checked;
  const markup=estatePresenceMarkup(payload,'tv');
  if(markup!==presenceRendered){content.innerHTML=markup;presenceRendered=markup}
  panel.hidden=false;
}
async function refreshTvPresence(){
  if(document.hidden||presenceLoading)return;
  if(Date.now()-presenceChecked>180000)$('tvPresence').hidden=true;
  presenceLoading=true;
  try{
    const response=await fetch('api/estate-presence',{cache:'no-store'});
    if(response.ok)renderTvPresence(await response.json());
    else if(response.status===404){$('tvPresence').hidden=true;presenceChecked=0}
  }catch(_presenceUnavailable){}finally{presenceLoading=false}
}
function reportDisplayError(error){try{const message=String(error?.stack||error?.message||error||'Unknown kiosk render error').slice(0,1800);fetch('api/client-error',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,user_agent:navigator.userAgent,version:document.querySelector('meta[name="baiamonte-version"]')?.content||''}),keepalive:true}).catch(()=>{})}catch(_reportError){}}
window.addEventListener('error',event=>reportDisplayError(event.error||event.message));window.addEventListener('unhandledrejection',event=>reportDisplayError(event.reason));
let retriedDisplayGeneration=null,displayRefreshFailures=0,displayRetryTimer,displayReady=false;
async function refresh(force=false){
  if(refreshInFlight)return;
  refreshInFlight=true;
  clearTimeout(displayRetryTimer);
  try{
    const payload=await get('api/display-data');
    if(reloadForTvVersion(String(payload.version||'')))return;
    if(!force&&screen===0&&window.data&&!paused)pendingDisplayData=payload;
    else{pendingDisplayData=null;render(payload)}
    if(!displayReady&&initialTvView){
      const view=initialTvView;
      initialTvView=null;
      show(view.screen);
      setPaused(view.paused);
    }
    displayReady=true;
    displayRefreshFailures=0;
    $('offline').hidden=true;
    const generation=payload.generated_at;
    if(generation&&generation!==retriedDisplayGeneration&&Date.now()-new Date(generation).getTime()>90000){
      retriedDisplayGeneration=generation;
      setTimeout(()=>{if(!document.hidden)void refresh()},8500);
    }
  }catch(error){
    reportDisplayError(error);
    displayRefreshFailures+=1;
    if(!displayReady||displayRefreshFailures>=3)$('offline').hidden=false;
    const retryMs=Math.min(30000,5000*2**Math.min(displayRefreshFailures-1,3));
    displayRetryTimer=setTimeout(()=>{if(!document.hidden)void refresh()},retryMs);
  }finally{refreshInFlight=false}
}
document.querySelectorAll('[data-go]').forEach(button=>button.onclick=()=>show(button.dataset.go));$('previous').onclick=()=>moveScreen(-1);$('next').onclick=()=>moveScreen(1);$('pause').onclick=()=>setPaused(!paused);$('controlToggle').onclick=()=>toggleControlPanel();$('controlClose').onclick=()=>toggleControlPanel(false);$('tvPageSelect').onchange=event=>show(event.target.value);$('tvBrightness').oninput=event=>setMapBrightness(event.target.value,true);$('tvCycle').oninput=event=>setCycleSeconds(event.target.value,true);$('refreshNow').onclick=()=>refresh(true);$('controlReset').onclick=resetLocalControls;$('fullscreen').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();document.addEventListener('keydown',handleSamsungRemote,true);document.addEventListener('keyup',handleSamsungRemote,true);document.addEventListener('click',event=>{if(!$('tvControlPanel')?.contains(event.target))setTimeout(restoreTvFocus,0)});document.addEventListener('visibilitychange',()=>{if(!document.hidden){registerSamsungRemoteKeys();restoreTvFocus();refresh();refreshTvPresence();if(cameraScreens.includes(screen))refreshCameras();if(screen===5)refreshTraffic('adsb');if(screen===6)refreshTraffic('ais')}});document.querySelectorAll('.app-map-host iframe').forEach(bindFrameRemoteControls);window.addEventListener('resize',()=>{redraw();fitLabSamples();fitResolvedAlerts();if(screen===7)drawWorkCalendar()});window.addEventListener('focus',restoreTvFocus);window.addEventListener('pageshow',()=>{registerSamsungRemoteKeys();restoreTvFocus()});registerSamsungRemoteKeys();restoreTvFocus();syncPageOptions();setMapBrightness(tvPreferences.mapBrightness??125);setCycleSeconds(tvPreferences.cycleSeconds??25);clock();setInterval(clock,document.documentElement.dataset.lowPower==='true'?15000:1000);refresh();refreshTvPresence();setInterval(refreshTvPresence,60000);setInterval(refreshWorkCalendarPresence,60000);setInterval(()=>refreshCameras(),60000);setInterval(()=>{if(screen===5)refreshTraffic('adsb');if(screen===6)refreshTraffic('ais')},60000);setInterval(()=>{if(!tvUrgentFindings.length)return;tvUrgentRotationIndex+=1;drawTvUrgentFindings()},12000);setInterval(()=>{if(document.hidden||screen!==2)return;todayMarkerPulse+=.55;redraw()},500);setInterval(()=>{if(document.hidden)return;scrollTvOverflowLists()},1000);

const renderEtnaDisplayBase=renderEtnaDisplay
renderEtnaDisplay=function(e){
  renderEtnaDisplayBase(e)
  const events=e.seismic_events||[],romeDay=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Rome',year:'numeric',month:'2-digit',day:'2-digit'}),todayRome=romeDay.format(new Date()),quake=events.find(row=>Number(row.magnitude)>=3&&row.time&&romeDay.format(new Date(row.time))===todayRome),activity=e.activity||{},hero=$('tvEtnaHero'),ticker=$('tvEtnaTicker'),status=$('tvEtnaStatus')
  if(!hero||!ticker)return
  hero.classList.toggle('seismic-alert',Boolean(quake))
  ticker.hidden=!quake&&!activity.active
  if(!quake){if(activity.active)ticker.querySelector('span').textContent=`ETNA ACTIVITY ALERT · ${activity.label||'Official INGV notice'} · Follow Civil Protection and INGV guidance · `.repeat(2);return}
  const magnitude=Number(quake.magnitude).toFixed(1),text=`SEISMIC ALERT · M${magnitude} · ${quake.place||'Etna area'} · Check estate, cellar and utilities · `
  if(!e.activity?.active){$('tvEtnaState').textContent=`Nearby earthquake · M${magnitude}`;$('tvEtnaDetail').textContent=`${quake.place||'Etna area'} · inspect the estate, cellar and utilities`;status.className='traffic-status warning';status.textContent=`Seismic alert · M${magnitude}`}
  ticker.querySelector('span').textContent=text.repeat(2)
}
