/* Admin network operations: read-only and source-backed. */
(()=>{
let data=null;
const healthState=value=>value==='good'?'green':value==='offline'?'red':value==='attention'?'amber':'off';
const light=row=>`<div class="system-light ${esc(row.state||healthState(row.health))}" title="${esc(row.detail||row.entity_id||'')}"><i></i><span><b>${esc(row.name||row.code||'Network')}</b><small>${esc(row.detail||row.state||'No detail')}</small></span></div>`;
const empty=message=>`<p class="network-empty">${esc(message)}</p>`;
const row=item=>`<div class="network-row ${healthState(item.health||item.state)}"><i></i><span><b>${esc(item.name||item.code||'Entity')}</b><small>${esc([item.state,item.unit,item.entity_id].filter(Boolean).join(' · '))}</small></span><time>${item.last_updated?new Date(item.last_updated).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):''}</time></div>`;
function render(){if(!data)return;
  $('networkStatusLights').innerHTML=(data.status_lights||[]).filter(item=>item&&item.code).map(light).join('')||light({state:'amber',name:'Network discovery',detail:'No explicit network status entities found'});
  const k=data.kpis||{};$('networkKpis').innerHTML=[['Equipment',k.equipment_total||0,`${k.equipment_healthy||0} healthy`],['Critical offline',k.critical_offline||0,k.critical_offline?'Needs attention':'Clear'],['Cameras',`${k.cameras_online||0}/${k.cameras_total||0}`,'available'],['Endpoints',`${k.endpoints_healthy||0}/${k.endpoints_total||0}`,'healthy']].map(([label,value,note])=>`<article><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(note)}</small></article>`).join('');
  $('networkPath').innerHTML=(data.categories||[]).slice(0,6).map((item,index)=>`<article class="${item.offline?'red':item.attention?'amber':item.instrumented?'green':'off'}"><span>${index+1}</span><div><b>${esc(item.name)}</b><small>${item.instrumented?`${item.healthy} healthy · ${item.attention} need data · ${item.offline} offline`:'Not instrumented'}</small></div></article>`).join('');
  const metrics=data.metrics||[];$('networkMetrics').innerHTML=metrics.length?metrics.slice(0,12).map(item=>`<article><span>${esc(item.name)}</span><strong>${esc(item.numeric_value)}${item.unit?' '+esc(item.unit):''}</strong><small>${esc(item.kind.replaceAll('_',' '))}</small></article>`).join(''):empty('No utilization, latency, signal or throughput meters are exposed by Home Assistant yet. Status monitoring remains active.');
  $('networkFreshness').textContent=data.checked_at?`Checked ${new Date(data.checked_at).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})}`:'Not checked';
  const remote=(data.equipment||[]).filter(item=>['tunnels','radio'].includes(item.category));$('networkRemote').innerHTML=remote.length?remote.map(row).join(''):empty('No tunnel or radio entities discovered. Configure a HA connectivity sensor to make each path authoritative.');
  const cameras=data.cameras||[];$('networkCameras').innerHTML=cameras.length?cameras.map(item=>{const telemetry=Object.entries(item.telemetry||{}).map(([key,value])=>`${key}: ${value.value}${value.unit||''}`).join(' · ');return row({...item,state:[item.state,telemetry].filter(Boolean).join(' · ')})}).join(''):empty('No Home Assistant camera entities discovered.');
  $('networkEndpoints').innerHTML=(data.endpoints||[]).map(item=>`<article class="${esc(item.state||'off')}"><i></i><div><b>${esc(item.name)}</b><small>${esc(item.detail||'No status detail')}</small></div><time>${item.last_success_at?`Last good ${new Date(item.last_success_at).toLocaleString()}`:''}</time></article>`).join('')||empty('No endpoints available.');
  renderEquipment();
  const missing=(data.categories||[]).filter(item=>!item.instrumented).map(item=>({name:item.name,detail:'No authoritative Home Assistant entity is exposed for this layer.',source:'coverage'})),incidents=[...(data.incidents||[]),...missing];$('networkIncidents').innerHTML=incidents.length?incidents.map(item=>`<div><b>${esc(item.name)}</b><small>${esc(item.detail||'Needs review')}</small>${item.occurred_at?`<time>${new Date(item.occurred_at).toLocaleString()}</time>`:''}</div>`).join(''):empty('No active failures or coverage gaps.');
}
function renderEquipment(){const query=String($('networkSearch')?.value||'').trim().toLowerCase(),items=(data?.equipment||[]).filter(item=>!query||`${item.name} ${item.entity_id} ${item.category}`.toLowerCase().includes(query));$('networkEquipment').innerHTML=items.length?items.map(row).join(''):empty(query?'No equipment matches this search.':'No network entities discovered.');}
function renderError(error){
  const message=error?.message||'Network status could not load.';
  if($('networkFreshness'))$('networkFreshness').textContent='Unable to check';
  if($('networkStatusLights'))$('networkStatusLights').innerHTML=light({state:'red',name:'Network telemetry',detail:message});
  if($('networkKpis'))$('networkKpis').innerHTML=empty(`${message} Use Refresh network to try again.`);
  ['networkPath','networkMetrics','networkRemote','networkCameras','networkEndpoints','networkEquipment','networkIncidents'].forEach(id=>{if($(id))$(id).innerHTML=empty(message)});
}
async function load(force=false){if(!force&&data){render();return}const button=$('networkRefresh');if(button)button.disabled=true;if($('networkFreshness'))$('networkFreshness').textContent='Checking…';try{data=await api('api/v1/admin/network');render()}catch(error){renderError(error)}finally{if(button)button.disabled=false}}
window.loadAdminNetwork=load;
const bindControls=()=>{$('networkRefresh')?.addEventListener('click',()=>load(true));$('networkSearch')?.addEventListener('input',renderEquipment);document.querySelector('[data-view="admin-network"]')?.addEventListener('click',()=>load());if($('view-admin-network')?.classList.contains('active'))load();setInterval(()=>{if(!document.hidden&&$('view-admin-network')?.classList.contains('active'))load(true)},30000)};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',bindControls,{once:true});
else bindControls();
})();
