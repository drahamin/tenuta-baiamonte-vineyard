function deferWorkspaceScript(method,filename){
  let pending;
  const load=(...args)=>{
    if(pending)return pending;
    pending=new Promise((resolve,reject)=>{
      const script=document.createElement('script');
      const version=document.querySelector('meta[name="baiamonte-version"]')?.content||'';
      script.src=`assets/assets/${filename}.js?v=${encodeURIComponent(version)}`;
      script.onload=()=>resolve();
      script.onerror=()=>{script.remove();reject(new Error('Could not load this workspace.'))};
      document.head.append(script);
    }).then(()=>{
      if(window[method]===load)throw new Error("Could not initialize this workspace.");
      return window[method](...args);
    }).catch(error=>{
      pending=null;
      toast(error.message);
    });
    return pending;
  };
  window[method]=load;
}
deferWorkspaceScript('loadAdminNetwork','network-operations');
deferWorkspaceScript('loadRemoteErp','remote-erp');

/* Release 1.7 startup and on-demand resource loading. */
let fullWorkspaceYear=0;
const loadViewFeatureBase=loadViewFeature;
const loadAllWorkspace=loadAll,workspaceLoads=new Map(),workspaceReady=new Set();
const operationsViews=new Set(['quick','projects','issues','records','inbox','alert-settings']);
const agronomyViews=new Set(['agronomy','damage','treatments','treatment-simulator','projections','olives','blocks','weather','agronomy-admin']);
const enologyViews=new Set(['cellar','harvest','lab','history','enology-admin']);
function workspaceFamily(view){if(view==='finance')return'finance';if(operationsViews.has(view))return'operations';if(agronomyViews.has(view))return'agronomy';if(enologyViews.has(view))return'enology';return null}
async function workspaceCore(year){const[dashboard,reference,tasks,alerts]=await Promise.all([api(`api/v1/dashboard?year=${year}`),api(`api/v1/reference?year=${year}`),api('api/v1/tasks'),optionalApi('api/v1/alerts',[])]);return{dashboard,reference,tasks,alerts}}
function renderWorkspaceFamily(family){renderInitial();if(family==='finance'){renderFinance();return}if(family==='operations'){renderProjects();renderActivities();renderIssues();renderAlerts();renderSafely('alert settings',renderAlertSettings);renderIntake();renderProcessingLog();return}if(family==='agronomy'){renderGrapes();renderGrapeHistory();renderGrapeLots();renderHarvestRecommendations();renderAgronomy();renderProjections();renderOlives();renderSafely('atlas',renderBlocks);renderIssues();renderWeather();renderWeatherAdvisories();renderPressure();renderSafely('treatments',renderTreatments);return}renderHarvest();renderGrapes();renderGrapeHistory();renderGrapeLots();renderHarvestRecommendations();renderCellar();applyHistoricalCellarSummary();renderCellarHistory();renderLabBoard();renderLabHistory();renderLabTrends();renderHistory();renderHistoricalEvidence();renderEnologyProcess();setupLabAnalytes()}
async function fetchWorkspaceFamily(family,year){const corePromise=workspaceCore(year);if(family==='finance'){const[core,finance]=await Promise.all([corePromise,state.session.permissions.finance?optionalApi(`api/v1/finance/dashboard?year=${year}&document_limit=30&document_status=open`,null):Promise.resolve(null)]);return{...core,finance}}if(family==='operations'){const[core,issues,intake,processingLog,alertSettings]=await Promise.all([corePromise,optionalApi(`api/v1/issues?year=${year}`,[]),optionalApi('api/v1/intake',[]),optionalApi('api/v1/processing-log?limit=100',[]),optionalApi('api/v1/alert-settings',null)]);return{...core,issues,intake,processingLog,alertSettings}}if(family==='agronomy'){const[core,grapes,agronomy,projections,olives,blocks,atlas,issues,pressure,treatmentDashboard,weatherCurrent,weatherComparison]=await Promise.all([corePromise,optionalApi(`api/v1/grapes/dashboard?year=${year}`,null),optionalApi(`api/v1/agronomy/dashboard?year=${year}&scope=summary`,null),optionalApi(`api/v1/projections?year=${year}`,null),optionalApi(`api/v1/olives/dashboard?year=${year}`,null),optionalApi(`api/v1/blocks/plan?year=${year}`,[]),optionalApi('api/v1/vineyard/atlas',{parcels:[],terraces:[],nursery:[]}),optionalApi(`api/v1/issues?year=${year}`,[]),optionalApi('api/v1/disease-pressure',[]),optionalApi(`api/v1/treatments/dashboard?year=${year}`,null),optionalApi('api/v1/weather/current',{current:{},forecast:[]}),optionalApi(`api/v1/weather/comparison?from_year=2023&to_year=${year}`,[])]);return{...core,grapes,agronomy,projections,olives,blocks,atlas,issues,pressure,treatmentDashboard,treatments:treatmentDashboard?.treatments||[],weatherCurrent,weatherComparison}}const[core,grapes,cellar,enologyProcess,projections,labBoard,labTrends,labAnalytes,labHistory,history,weatherComparison]=await Promise.all([corePromise,optionalApi(`api/v1/grapes/dashboard?year=${year}`,null),optionalApi(`api/v1/cellar/dashboard?year=${year}`,null),optionalApi(`api/v1/enology/process?year=${year}&scope=summary`,null),optionalApi(`api/v1/projections?year=${year}`,null),optionalApi(`api/v1/labs/decision-board?year=${year}`,{queue:[],latest:[],reference_ranges:[],year}),optionalApi(`api/v1/labs/trends?from_year=2020&to_year=${year}`,{annual:[],coverage:[]}),optionalApi('api/v1/labs/analytes',[]),optionalApi(`api/v1/labs/history?from_year=${year}&to_year=${year}`,[]),optionalApi(`api/v1/history/overview?from_year=2020&to_year=${year}`,[]),optionalApi(`api/v1/weather/comparison?from_year=2023&to_year=${year}`,[])]);return{...core,grapes,cellar,enologyProcess,projections,labBoard,labTrends,labAnalytes,labHistory,history,weatherComparison}}
async function loadWorkspaceView(view,force=false){const family=workspaceFamily(view);if(!family)return loadAllWorkspace();const year=state.year,key=`${year}:${family}`;if(!force&&workspaceReady.has(key)){renderWorkspaceFamily(family);return true}if(workspaceLoads.has(key))return workspaceLoads.get(key);const work=fetchWorkspaceFamily(family,year).then(data=>{if(year!==state.year)return false;Object.assign(state,data);workspaceReady.add(key);renderWorkspaceFamily(family);activateRequestedView();return true}).catch(error=>{toast(error.message);return false}).finally(()=>workspaceLoads.delete(key));workspaceLoads.set(key,work);return work}
function loadWeatherWorkspace(){
  const year=state.year,revision=apiWriteRevision,key=`${year}:weather:${revision}`;
  if(workspaceLoads.has(key))return workspaceLoads.get(key);
  const current=optionalApi('api/v1/weather/current',{current:{},forecast:[]}).then(data=>{
    if(year!==state.year||revision!==apiWriteRevision)return;
    state.weatherCurrent=data;renderWeather();renderWeatherAdvisories();
  });
  const history=optionalApi(`api/v1/weather/comparison?from_year=2023&to_year=${year}`,[]).then(data=>{
    if(year!==state.year||revision!==apiWriteRevision)return;
    state.weatherComparison=data;renderWeather();
  });
  const work=Promise.all([current,history]).finally(()=>workspaceLoads.delete(key));
  workspaceLoads.set(key,work);return work;
}
function dedicatedWorkspaceLoader(view){
  const loaders={
    'admin-ai':()=>loadAdminAi(), 'admin-docs':()=>loadSystemDocs(),
    'admin-network':()=>window.loadAdminNetwork?.(), 'admin-security':()=>window.loadSecurityWorkspace?.(),
    'admin-remote-erp':()=>window.loadRemoteErp?.(), 'admin-ivr':()=>loadViewFeatureBase(view),
    'tv-config':()=>loadTvConfig(), mail:()=>loadViewFeatureBase(view),
    whatsapp:()=>loadViewFeatureBase(view), social:()=>loadSocial(),
    cameras:()=>loadCameraDashboard(), solar:()=>window.loadSolarWorkspace?.(), water:()=>window.loadWaterWorkspace?.(),
    hospitality:()=>window.loadHospitality?.(), register:()=>window.loadRegister?.(),
    bottling:()=>window.loadBottling?.(), fertilization:()=>window.loadFertilization?.(),
    nutrition:()=>window.loadNutritionProgram?.(), etna:()=>loadEtna(false), worker:()=>loadWorkerPortal(), weather:()=>loadWeatherWorkspace(),
  };
  return loaders[view]||null;
}
loadAll=function(){const requested=requestedView().view,active=document.querySelector('.view.active')?.id.replace(/^view-/,'')||'today',view=!requestedRouteApplied&&requested!=='today'?requested:active;if(view==='today')return loadInitial();if(['admin','admin-labor','admin-people'].includes(view)){activateRequestedView();return loadAdminControl()}const dedicated=dedicatedWorkspaceLoader(view);if(dedicated){activateRequestedView();return Promise.resolve(dedicated())}return workspaceFamily(view)?loadWorkspaceView(view,true):loadAllWorkspace()};window.loadAll=loadAll;
async function ensureAgronomyAdminData(view){if(view!=='agronomy-admin'||state.cellar?.year===state.year)return;const cellar=await optionalApi(`api/v1/cellar/dashboard?year=${state.year}`,null);if(cellar&&Number(cellar.year)===Number(state.year)){state.cellar=cellar;renderAgronomy()}}
loadViewFeature=function(view){if(view==='today')void refreshTodayPresence();if(view==='weather')return loadWeatherWorkspace();const family=workspaceFamily(view);if(family)return loadWorkspaceView(view).then(()=>ensureAgronomyAdminData(view)).then(()=>loadViewFeatureBase(view));return loadViewFeatureBase(view)};
if($('refresh'))$('refresh').onclick=()=>document.querySelector('#view-today.active')?loadInitial():loadAll();
function renderInitial(){const d=state.dashboard;if(!d)return;$('openTasks').textContent=d.counts.open_tasks;$('harvestKg').textContent=fmt(d.counts.total_fruit_received_kg??d.counts.harvest_kg);if($('harvestKgDetail'))$('harvestKgDetail').textContent=`${fmt(d.counts.estate_harvest_kg||0)} estate + ${fmt(d.counts.purchased_fruit_kg||0)} purchased kg`;$('workHours').textContent=fmt(d.counts.work_hours);$('openAlerts').textContent=state.alerts.length;renderTodayGreeting();renderTodayContext();renderSystemLights();renderSolarToday();renderCisternLevel();window.renderVineyardVisualWatch?.();renderUrgentFocus();renderNowPlaying();renderTasks();renderActivities();renderHarvest();renderWeather();renderWeatherAdvisories();renderAlerts();renderDataStatus()}
async function loadDeferredData(request,year){const [reference,grapes,projections,olives,systemStatus]=await Promise.all([api(`api/v1/reference?year=${year}`),optionalApi(`api/v1/grapes/dashboard?year=${year}`,null),optionalApi(`api/v1/projections?year=${year}`,null),optionalApi(`api/v1/olives/dashboard?year=${year}`,null),optionalApi('api/v1/system/status',null)]);if(request!==loadAllRequest||year!==state.year)return;Object.assign(state,{reference,grapes,projections,olives,systemStatus});renderInitial();renderGrapes();renderGrapeHistory();renderGrapeLots();renderHarvestRecommendations();renderProjections();renderTodayOlives();renderHarvestCountdown();renderTodayHarvestDates();renderTodayVintageProgress();ensureCurrentAssetVersion();activateRequestedView()}
async function loadCurrentWeather(request,year){const weatherCurrent=await optionalApi('api/v1/weather/current',{current:{},forecast:[]});if(request!==loadAllRequest||year!==state.year)return;state.weatherCurrent=weatherCurrent;renderTodayGreeting();renderWeather();renderWeatherAdvisories()}
async function loadInitial(){const request=++loadAllRequest,year=state.year,refresh=$('refresh'),yearSelect=$('year');if(refresh){refresh.disabled=true;refresh.textContent='…'}if(yearSelect)yearSelect.disabled=true;try{state.session=state.session||await api('api/v1/session');applyAccess();void refreshTodayPresence();if(state.session.permissions?.worker&&state.session.permissions?.hourly_worker&&!state.session.permissions?.write){await loadWorkerPortal();return}if(requestedView().view!=='today'){await loadAll();return}activateRequestedView();const[dashboard,tasks,alerts]=await Promise.all([api(`api/v1/dashboard?year=${year}`),api('api/v1/tasks'),optionalApi('api/v1/alerts',[])]);if(request!==loadAllRequest||year!==state.year)return;Object.assign(state,{dashboard,tasks,alerts});renderInitial();void loadCurrentWeather(request,year).catch(error=>{if(request===loadAllRequest)console.warn(`Current weather refresh failed: ${error.message}`)});setTimeout(()=>loadDeferredData(request,year).catch(error=>{if(request===loadAllRequest)toast(error.message)}),400)}catch(error){if(request===loadAllRequest)toast(error.message)}finally{if(request===loadAllRequest){if(refresh){refresh.disabled=false;refresh.textContent='↻'}if(yearSelect)yearSelect.disabled=false}}}

let leafletLoadPromise=null;
function ensureLeaflet(){if(window.L)return Promise.resolve(window.L);if(leafletLoadPromise)return leafletLoadPromise;if(!document.getElementById('leafletStyles')){const link=document.createElement('link');link.id='leafletStyles';link.rel='stylesheet';link.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';document.head.append(link)}const load=src=>new Promise((resolve,reject)=>{const script=document.createElement('script');script.src=src;script.crossOrigin='anonymous';script.onload=()=>window.L?resolve(window.L):reject(new Error('Map library did not initialize'));script.onerror=()=>reject(new Error('Map library could not be loaded'));document.head.append(script)});leafletLoadPromise=load('https://unpkg.com/leaflet@1.9.4/dist/leaflet.js').catch(()=>load('https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js')).catch(error=>{leafletLoadPromise=null;throw error});return leafletLoadPromise}
async function openEstateMap(){try{await ensureLeaflet()}catch(error){console.warn(error.message)}estateLeafletMap?refreshEstateMapSize():renderEstateMap()}
function currentEstateMapSignature(){const atlas=state.atlas||{};return JSON.stringify({estate:atlas.estate||{},parcels:atlas.parcels||[],blocks:atlas.blocks||[]})}
function geometryCenter(value){const points=geoPoints(value).filter(([lon,lat])=>Math.abs(lon)<=180&&Math.abs(lat)<=90);if(!points.length)return null;return[points.reduce((sum,point)=>sum+point[1],0)/points.length,points.reduce((sum,point)=>sum+point[0],0)/points.length]}
function refreshEstateMapSize(){
  if(!estateLeafletMap||!$('view-blocks')?.classList.contains('active'))return;
  if(estateMapDataSignature!==currentEstateMapSignature()){renderEstateMap();return}
  requestAnimationFrame(()=>{
    estateLeafletMap?.invalidateSize({pan:false,animate:false});
    estateLeafletMap?.eachLayer(layer=>layer?.redraw?.());
    setTimeout(()=>{estateLeafletMap?.invalidateSize({pan:false,animate:false});estateLeafletMap?.eachLayer(layer=>layer?.redraw?.())},260);
  });
}
function readEstateMapPreferences(){
  try{
    const saved=JSON.parse(localStorage.getItem(estateMapPreferenceKey)||'null'),lat=Number(saved?.center?.[0]),lon=Number(saved?.center?.[1]),zoom=Number(saved?.zoom);
    if(!saved||!Number.isFinite(lat)||!Number.isFinite(lon)||!Number.isFinite(zoom)||Math.abs(lat)>90||Math.abs(lon)>180||zoom<3||zoom>21)return null;
    return{center:[lat,lon],zoom,base:saved.base,overlays:saved.overlays||{}};
  }catch{return null}
}
function writeEstateMapPreferences(map,baseLayers,overlays){
  if(!map)return;
  try{
    const center=map.getCenter(),base=Object.entries(baseLayers).find(([,layer])=>map.hasLayer(layer))?.[0]||'Satellite';
    localStorage.setItem(estateMapPreferenceKey,JSON.stringify({center:[center.lat,center.lng],zoom:map.getZoom(),base,overlays:Object.fromEntries(Object.entries(overlays).map(([name,layer])=>[name,map.hasLayer(layer)]))}));
  }catch{}
}
