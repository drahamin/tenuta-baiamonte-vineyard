const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../app/static/display.js'),'utf8');
const start=source.indexOf('function cameraImageTime('),end=source.indexOf('async function refreshCameras(',start);
async function render(capturedAt){
  const classes=new Set(['unavailable','placeholder']),status={textContent:''};
  const tile={dataset:{camera:'camera.example',cameraCapturedAt:new Date().toISOString()},querySelector:()=>status,classList:{add:x=>classes.add(x),remove:x=>classes.delete(x)}};
  const image={dataset:{},closest:()=>tile};
  const context={displayTimeZone:"Europe/Rome",screen:3,cameraRefreshSeconds:300,cameraFailureState:new Map(),AbortController,setTimeout:()=>1,clearTimeout:()=>{},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},fetch:async()=>({ok:true,headers:{get:k=>k==='X-Baiamonte-Camera'?'fresh':capturedAt},blob:async()=>({})})};
  const load=vm.runInNewContext(source.slice(start,end)+';loadCameraTile',context);
  await load(image,3);
  return {status:status.textContent,unavailable:classes.has('unavailable')};
}
test('missing response time cannot borrow a current tile timestamp',async()=>{
 const result=await render(null);assert.equal(result.unavailable,true);assert.match(result.status,/CAPTURE TIME UNKNOWN/);assert.doesNotMatch(result.status,/RECENT VIEW/);
});
test('future timestamp does not make a zero-age current view',async()=>{
 const result=await render(new Date(Date.now()+3600000).toISOString());assert.equal(result.unavailable,true);assert.match(result.status,/CAPTURE TIME UNKNOWN/);
});
test('old images remain visibly retained',async()=>{
 const result=await render(new Date(Date.now()-172800000).toISOString());assert.equal(result.unavailable,true);assert.match(result.status,/LAST IMAGE/);
});
test('a confirmed current response can show a current image',async()=>{
 const result=await render(new Date(Date.now()-60000).toISOString());assert.equal(result.unavailable,false);assert.match(result.status,/IMAGE/);
});

function wallHarness(){
 const revoked=[];
 class Tile{
  constructor(){this.dataset={};this.status={textContent:''};this.name={textContent:''};this.image={dataset:{},src:'logo',isConnected:true,closest:()=>this};this.classes=new Set();this.classList={add:x=>this.classes.add(x),remove:x=>this.classes.delete(x)}}
  querySelector(selector){return selector==='img'?this.image:selector==='figcaption b'?this.name:this.status}
  set innerHTML(value){this.html=value}
 }
 const wall={dataset:{},tiles:[],querySelectorAll:()=>wall.tiles,replaceChildren:(...tiles)=>{for(const tile of wall.tiles)if(!tiles.includes(tile))tile.image.isConnected=false;wall.tiles=tiles},set innerHTML(value){wall.html=value;wall.tiles=[]}};
 const context={$:()=>wall,document:{createElement:()=>new Tile()},URL:{revokeObjectURL:url=>revoked.push(url)},esc:String,cameraSnapshotSource:()=>'',displayTimeZone:'Europe/Rome'};
 const first=source.indexOf('function renderCameraWall('),last=source.indexOf('function setCameraPages(',first);
 const helperEnd=source.indexOf('async function loadCameraTile(',start);const draw=vm.runInNewContext(source.slice(start,helperEnd)+source.slice(first,last)+';renderCameraWall',context);
 return{wall,draw,revoked};
}
test('metadata refresh keeps decoded pictures and image nodes on Main cameras',()=>{
 const {wall,draw,revoked}=wallHarness(),cameras=[{entity_id:'camera.kitchen',name:'Kitchen',available:true,snapshot_updated_at:'old'}];
 draw('main',cameras,'Main');const tile=wall.tiles[0],image=tile.image;image.dataset.objectUrl='blob:retained';image.src='blob:retained';image.dataset.refreshedAt=String(Date.now());
 draw('main',[{...cameras[0],snapshot_updated_at:'new',battery:90}],'Main');
 assert.equal(wall.tiles[0],tile);assert.equal(wall.tiles[0].image,image);assert.equal(image.src,'blob:retained');assert.equal(tile.dataset.cameraSourceVersion,':new');assert.equal(revoked.length,0);
});
test('camera reorder preserves frames and removal releases only removed blobs',()=>{
 const {wall,draw,revoked}=wallHarness(),a={entity_id:'camera.a',name:'A'},b={entity_id:'camera.b',name:'B'};
 draw('main',[a,b],'Main');const [ta,tb]=wall.tiles;ta.image.dataset.objectUrl='blob:a';tb.image.dataset.objectUrl='blob:b';
 draw('main',[b,a],'Main');assert.equal(wall.tiles[0],tb);assert.equal(wall.tiles[1],ta);assert.equal(revoked.length,0);
 draw('main',[b],'Main');assert.equal(wall.dataset.cameraCount,'1');assert.deepEqual(revoked,['blob:a']);assert.equal(wall.tiles[0],tb);
});
function queueHarness(images){
 const calls=[],context={screen:12,cameraScreens:[3,4,12],cameraRefreshInFlight:false,cameraPageNext:{3:0,4:0,12:0},cameraRefreshSeconds:300,document:{querySelectorAll:()=>images},setTimeout:()=>{},Date};
 context.loadCameraTile=async(image)=>{calls.push(image.id);image.dataset.objectUrl='blob:'+image.id;image.dataset.refreshedAt=String(Date.now());image.dataset.loadedSourceVersion=image.tile.dataset.cameraSourceVersion;if(context.switchAfterFirst){context.screen=0;context.switchAfterFirst=false}};
 const first=source.indexOf('async function refreshCameras('),last=source.indexOf('\nfunction ',first);
 const refresh=vm.runInNewContext(source.slice(first,last)+';refreshCameras',context);
 return{calls,context,refresh};
}
function queueImage(id){const tile={dataset:{cameraSourceVersion:'v1'}};return{id,tile,dataset:{},closest:()=>tile}}
test('rotation resumes with unloaded cameras instead of restarting at the slow first tile',async()=>{
 const images=['a','b','c'].map(queueImage),{calls,context,refresh}=queueHarness(images);context.switchAfterFirst=true;
 await refresh();assert.deepEqual(calls,['a']);context.screen=12;await refresh();assert.deepEqual(calls,['a','b','c']);
});
test('missing or changed pictures bypass the refresh interval while loaded frames remain',async()=>{
 const images=['a','b'].map(queueImage),{calls,refresh}=queueHarness(images);
 await refresh();await refresh();assert.deepEqual(calls,['a','b']);
 images[1].tile.dataset.cameraSourceVersion='v2';await refresh();assert.deepEqual(calls,['a','b','b']);
 const extra=queueImage('c');images.push(extra);await refresh();assert.deepEqual(calls,['a','b','b','c']);
});

test('new image metadata permits one retry while unchanged failed sources stay backed off',async()=>{
 const tile={dataset:{camera:'camera.example',cameraSourceVersion:'v1'},querySelector:()=>({textContent:''}),classList:{add:()=>{},remove:()=>{}}},image={dataset:{},closest:()=>tile};let calls=0;
 const context={displayTimeZone:'Europe/Rome',screen:3,cameraRefreshSeconds:300,cameraFailureState:new Map(),AbortController,setTimeout:()=>1,clearTimeout:()=>{},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},fetch:async()=>{calls++;return{ok:false,status:503}}};
 const load=vm.runInNewContext(source.slice(start,end)+';loadCameraTile',context);
 await load(image,3);await load(image,3);assert.equal(calls,1);
 tile.dataset.cameraSourceVersion='v2';await load(image,3);assert.equal(calls,2);
 await load(image,3);assert.equal(calls,2);
});

test('retained picture immediately reflects offline state and changed details',()=>{
 const {wall,draw}=wallHarness(),camera={entity_id:'camera.a',name:'A',available:true,availability:'online',battery:90};
 draw('main',[camera],'Main');const tile=wall.tiles[0],image=tile.image;
 image.dataset.objectUrl='blob:retained';image.src='blob:retained';image.dataset.responseCapturedAt=new Date(Date.now()-60000).toISOString();image.dataset.cacheMode='fresh';
 draw('main',[{...camera,available:false,availability:'offline',battery:80}],'Main');
 assert.equal(wall.tiles[0].image,image);assert.equal(image.src,'blob:retained');assert.equal(tile.classes.has('unavailable'),true);assert.match(tile.status.textContent,/CAMERA UNAVAILABLE/);assert.match(tile.status.textContent,/BATTERY 80%/);
 draw('main',[camera],'Main');assert.equal(tile.classes.has('unavailable'),false);assert.doesNotMatch(tile.status.textContent,/UNAVAILABLE/);
});

test('selected main doorbell view requests a derived image without changing other camera requests',async()=>{
 const urls=[],tile={dataset:{camera:'camera.doorbell',cameraView:'main'},querySelector:()=>({textContent:''}),classList:{add:()=>{},remove:()=>{}}},image={dataset:{},closest:()=>tile};
 const context={displayTimeZone:'Europe/Rome',screen:3,cameraRefreshSeconds:300,cameraFailureState:new Map(),AbortController,setTimeout:()=>1,clearTimeout:()=>{},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},fetch:async url=>{urls.push(url);return{ok:true,headers:{get:()=>null},blob:async()=>({})}}};
 const load=vm.runInNewContext(source.slice(start,end)+';loadCameraTile',context);
 await load(image,3);assert.match(urls[0],/\&view=main$/);
 tile.dataset.camera='camera.other';tile.dataset.cameraView='';await load(image,3);assert.doesNotMatch(urls[1],/view=/);
 assert.equal(image.dataset.responseCapturedAt,'');
});

test('identifying a dual doorbell changes its source version immediately',()=>{
 const {wall,draw}=wallHarness(),camera={entity_id:'camera.doorbell',name:'Doorbell',snapshot_source:'event',snapshot_updated_at:'same'};
 draw('entrance',[camera],'Entrance');const tile=wall.tiles[0],version=tile.dataset.cameraSourceVersion;
 tile.image.dataset.objectUrl='blob:full';tile.image.src='blob:full';
 draw('entrance',[{...camera,model:'T8214'}],'Entrance');
 assert.equal(wall.tiles[0],tile);assert.equal(tile.image.src,'blob:full');
 assert.equal(tile.dataset.cameraView,'main');assert.notEqual(tile.dataset.cameraSourceVersion,version);
 assert.match(tile.dataset.cameraSourceVersion,/:main$/);
});

for(const changes of [false,true])test(`in-flight source transition requeues only changed requests: ${changes}`,async()=>{
 const tile={dataset:{cameraSourceVersion:'full'}},image={dataset:{},closest:()=>tile},timers=[],calls=[];let release;
 const context={screen:12,cameraScreens:[12],cameraRefreshInFlight:false,cameraPageNext:{12:0},cameraRefreshSeconds:300,document:{querySelectorAll:()=>[image]},Date,setTimeout:fn=>timers.push(fn)};
 context.loadCameraTile=async()=>{const version=tile.dataset.cameraSourceVersion;calls.push(version);if(calls.length===1)await new Promise(resolve=>release=resolve);image.dataset.objectUrl='blob:x';image.dataset.refreshedAt=String(Date.now());image.dataset.loadedSourceVersion=version};
 const fn=vm.runInNewContext(source.slice(source.indexOf('async function refreshCameras('),source.indexOf('function trafficTime('))+';refreshCameras',context);
 const pending=fn();if(changes)tile.dataset.cameraSourceVersion='main';await fn();release();await pending;
 assert.equal(timers.length,changes?1:0);if(changes){await timers[0]();assert.deepEqual(calls,['full','main']);assert.equal(image.dataset.loadedSourceVersion,'main')}
});

test('pending derived preview retains prior image and schedules bounded quick retries',async()=>{
 const tile={dataset:{camera:'camera.doorbell',cameraSourceVersion:'new:main'},querySelector:()=>({textContent:''}),classList:{add:()=>{},remove:()=>{}}},image={dataset:{objectUrl:'blob:old',loadedSourceVersion:'old'},closest:()=>tile},timers=[];
 const context={displayTimeZone:'Europe/Rome',screen:3,cameraRefreshSeconds:300,cameraFailureState:new Map(),AbortController,setTimeout:(fn,ms)=>{timers.push(ms);return 1},clearTimeout:()=>{},URL:{revokeObjectURL:()=>{throw Error('must retain image')}},fetch:async()=>({ok:false,status:503,headers:{get:()=> 'pending'}})};
 const load=vm.runInNewContext(source.slice(start,end)+';loadCameraTile',context);
 await load(image,3);assert.equal(image.dataset.loadedSourceVersion,'old');assert.equal(image.dataset.objectUrl,'blob:old');assert.ok(timers.includes(1100));
 const failure=context.cameraFailureState.get('camera.doorbell');assert.equal(failure.failures,1);assert.ok(failure.retryAt-Date.now()<=1000);
 failure.failures=3;failure.retryAt=0;timers.length=0;await load(image,3);assert.ok(!timers.includes(1100));
});

function tvRefreshHarness(storage=new Map()){
 const state={payload:{version:'old'},loadedVersion:'old',reloads:0,renders:0,offline:{hidden:true},retries:[]};
 const context={
  document:{documentElement:{dataset:{displayDevice:'office-samsung'}},querySelector:()=>({content:state.loadedVersion}),hidden:false},
  location:{reload:()=>state.reloads++},
  sessionStorage:{getItem:key=>storage.get(key)??null,setItem:(key,value)=>storage.set(key,value)},
  window:{},get:async()=>{if(state.failure)throw new Error('timeout');return state.payload},
  render:payload=>{context.window.data=payload;state.renders++},
  $:()=>state.offline,reportDisplayError:()=>{},
  setTimeout:(_callback,delay)=>state.retries.push(delay),clearTimeout:()=>{},
 };
 const helpers=source.slice(source.indexOf('const tvPageSet='),source.indexOf('function applyTvPageSet('));
 const refresh=source.slice(source.indexOf('let retriedDisplayGeneration='),source.indexOf("document.querySelectorAll('[data-go]').forEach(button=>button.onclick"));
 const actions=vm.runInNewContext(
  `let screen=0,paused=false,refreshInFlight=false,pendingDisplayData=null;
   function show(index){screen=index;saveTvView()}
   function setPaused(value){paused=value;saveTvView()}
   ${helpers}${refresh}
   ({refresh,view:()=>[screen,paused],select:(index,value)=>{show(index);setPaused(value)}})`,
  context,
 );
 return {state,...actions};
}

test('a reload restores the last TV page and pause state after the first payload',async()=>{
 const storage=new Map(),first=tvRefreshHarness(storage);
 await first.refresh();
 first.select(9,true);
 const reloaded=tvRefreshHarness(storage);
 await reloaded.refresh();
 assert.deepEqual(Array.from(reloaded.view()),[9,true]);
});

test('single TV request failure retains the current view, and recovery clears offline even when Today defers rendering',async()=>{
 const tv=tvRefreshHarness();
 await tv.refresh();
 tv.state.failure=true;
 await tv.refresh();
 assert.equal(tv.state.offline.hidden,true);
 assert.equal(tv.state.renders,1);
 assert.equal(tv.state.retries.at(-1),5000);
 await tv.refresh();
 await tv.refresh();
 assert.equal(tv.state.offline.hidden,false);
 tv.state.failure=false;
 await tv.refresh();
 assert.equal(tv.state.offline.hidden,true);
 assert.equal(tv.state.renders,1);
});

test('a release mismatch can request one reload without looping on the same assets',async()=>{
 const storage=new Map(),first=tvRefreshHarness(storage);
 first.state.payload.version='new';
 await first.refresh();
 assert.equal(first.state.reloads,1);
 const reloaded=tvRefreshHarness(storage);
 reloaded.state.payload.version='new';
 await reloaded.refresh();
 assert.equal(reloaded.state.reloads,0);
 assert.equal(reloaded.state.renders,1);
});
