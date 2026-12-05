/* Administrator-only estate vehicle security workspace. */
let securityWorkspace=null;

async function saveSecurityReview(path,options){
  let lastError;
  for(let attempt=0;attempt<3;attempt+=1){try{return await api(path,options)}catch(error){lastError=error;if(!/Request failed \((502|503|504)\)/.test(String(error?.message||error))||attempt===2)throw error;await new Promise(resolve=>setTimeout(resolve,700*(attempt+1)))}}
  throw lastError;
}

function securityVehicleName(row){
  const appearance=[row.vehicle_color,row.vehicle_make,row.vehicle_model,row.vehicle_type]
    .filter(value=>value&&!['unknown','unclear'].includes(String(value).toLowerCase())).join(' ');
  const name=row.tag_label||row.staff_name||row.display_name||appearance||'Unidentified vehicle';
  return row.tag_label&&row.known_vehicle_id&&row.review_status==='unreviewed'&&!row.staff_name
    ? `Possible match · ${name}` : name;
}
const securityDateValue=()=>$('securityDay')?.value||new Date().toLocaleDateString('en-CA',{timeZone:'Europe/Rome'});
const securityMetric=(label,value,note='')=>`<article><small>${esc(label)}</small><strong>${esc(value)}</strong>${note?`<span>${esc(note)}</span>`:''}</article>`;

function renderSecurityWorkspace(data){
  securityWorkspace=data;
  if($('securityDay')&&!$('securityDay').value)$('securityDay').value=data.day;
  if($('securityPolicy'))$('securityPolicy').textContent=data.policy;
  const summary=data.summary||{};
  if($('securityLedgerFreshness'))$('securityLedgerFreshness').textContent=`Updated ${new Date().toLocaleTimeString([],{hour:'numeric',minute:'2-digit'})}`;
  $('securityPrimaryKpis').innerHTML=[
    securityMetric('Needs review',summary.needs_review||0,summary.needs_review?'admin decisions waiting':'queue clear'),
    securityMetric('Gate entries / exits',`${summary.gate_entries||0} / ${summary.gate_exits||0}`,`${summary.gate_confirmed||0} confirmed gate sightings`),
    securityMetric('Vehicles observed',summary.vehicles||0,'all camera findings'),
    securityMetric('Flagged',summary.flagged||0,summary.flagged?'check today':'none today')
  ].join('');
  $('securityKpis').innerHTML=[
    securityMetric('Recent people sightings',summary.recent_recognized_sightings||0,`${summary.recent_recognized_people||0} recognized · ${summary.recognized_sightings||0} selected day`),securityMetric('Readable plates',summary.plates||0,'genuinely legible'),
    securityMetric('Known vehicles',summary.known_vehicles||0,`${summary.known_observations||0} sightings`),securityMetric('Camera events today',summary.camera_events||0,`${(data.cameras||[]).filter(row=>row.enabled).length} evidence cameras`)
  ].join('');
  const cameraAudit=data.camera_audit||{},cameraIssues=(cameraAudit.missing||[]).length+(cameraAudit.unavailable||[]).length+(cameraAudit.name_drift||[]).length;
  $('securityStatusLights').innerHTML=`<span class="${cameraIssues?'warning':'ok'}"><i></i><b>${(data.cameras||[]).filter(row=>row.enabled).length} cameras</b><small>${cameraIssues?`${cameraIssues} audit issue${cameraIssues===1?'':'s'}`:'audit clear'}</small></span><span class="${summary.needs_review?'warning':'ok'}"><i></i><b>${summary.needs_review||0} reviews</b><small>${summary.needs_review?'attention':'clear'}</small></span><span class="${summary.known_flagged?'warning':'ok'}"><i></i><b>${summary.known_flagged||0} known flags</b><small>registry</small></span>`;
  if($('securityCameraAudit'))$('securityCameraAudit').textContent=cameraIssues?`Attention: ${(cameraAudit.missing||[]).length} missing, ${(cameraAudit.unavailable||[]).length} unavailable, ${(cameraAudit.name_drift||[]).length} renamed camera assignment${cameraIssues===1?'':'s'}.`:`Camera audit clear: ${cameraAudit.enabled||0} enabled sources match current Home Assistant entities and names. ${cameraAudit.available_unconfigured||0} other available cameras remain optional.`;
  const checks=data.camera_checks||[],latest=checks.map(row=>row.checked_at).filter(Boolean).sort().at(-1),processAt=data.analysis_process?.occurred_at,status=$('securityActionStatus');
  if(status&&['Ready','Loading the selected ledger day…'].includes(status.textContent)){status.textContent=latest?`Last camera analysis ${timeLabel(latest)}`:processAt?`Camera sync ${timeLabel(processAt)} · no analyzed frame`:'No completed camera analysis yet'}
  renderSecurityMovements(data.movements||[]);
  renderSecurityReviewQueue(data.movements||[],data.review_groups);
  renderSecurityPersonSightings(data.recent_recognized_sightings||[],data.day);
  renderKnownVehicles(data.known_vehicles||[],summary);
  renderSecurityCameras(data.cameras||[],data.camera_catalog||[]);
}

function securityConfidenceLabel(value){
  if(value===null||value===undefined||value==='')return 'Confidence unavailable';
  const confidence=Number(value);
  return Number.isFinite(confidence)?`${Math.round(confidence)}% confidence`:'Confidence unavailable';
}

function renderSecurityPersonSightings(rows,selectedDay){
  const list=$('securityPersonSightings');if(!list)return;
  if(!rows.length){list.className='security-movement-list empty';list.textContent='No recognized-person evidence in the recent seven-day window.';return}
  list.className='security-movement-list';
  list.innerHTML=rows.map(row=>{const localDay=String(row.observed_at||'').slice(0,10),dayLabel=localDay===selectedDay?'Selected day':localDay||'Recent';return `<article class="security-movement"><div class="security-movement-icon">●</div><div><header><b>${esc(row.name||'Recognized person')}</b><span>${esc(dayLabel)}</span></header><p>${esc(row.camera_name||row.camera_entity_id||'Camera')} · ${esc(row.observation_zone||'estate')} · ${row.observed_at?esc(timeLabel(row.observed_at)):'—'}</p><small>${esc(row.source_label||'Identity evidence')} · ${esc(securityConfidenceLabel(row.confidence_pct))} · ${esc(row.review_status||'unreviewed')}</small></div>${row.movement_id?`<div class="security-movement-actions"><button type="button" data-security-review="${esc(row.movement_id)}">Review vehicle match</button></div>`:''}</article>`}).join('');
  bindSecurityMovements(list);
}

function securityMovementMarkup(row){return `<article class="security-movement ${row.flagged?'flagged':''} ${row.review_status==='rejected'?'rejected':''}">
    <div class="security-movement-icon">${row.movement_state==='entry'?'→':row.movement_state==='exit'?'←':row.movement_state==='parked'?'P':'•'}</div>
    <div><header><b>${esc(securityVehicleName(row))}</b><span>${esc(row.movement_state||'unknown')}</span>${row.flagged?'<em>FLAGGED</em>':''}</header><p>${esc(row.camera_name||row.camera_entity_id)} · ${esc(row.observation_zone||'estate')} · ${row.observed_at?esc(timeLabel(row.observed_at)):'—'}</p><small>${row.license_plate?`Plate ${esc(row.license_plate)} · `:''}${esc(row.subject_category||'unknown')} · ${Math.round(Number(row.confidence_pct||0))}% confidence · ${esc(row.review_status||'unreviewed')}${row.edge_event_types?.includes('identity_source:reviewed_vehicle_reference')?' · Compared with reviewed crops':''}${row.edge_event_types?.includes('identity_source:parking_crop_repeat')?' · Repeat parking sighting':''}${row.edge_event_types?.includes('identity_context:verified_gate_arrival')?' · Verified gate arrival':''}</small></div>
    <div class="security-movement-actions">${row.evidence_id?`<button type="button" class="secondary" data-security-frame="${esc(row.evidence_id)}">View frame</button>`:''}<button type="button" data-security-review="${esc(row.id)}">Review / tag</button></div>
  </article>`}

function bindSecurityMovements(list){
  list.querySelectorAll('[data-security-frame]').forEach(button=>button.onclick=()=>viewRetainedCameraEvidence(button.dataset.securityFrame,button));
  list.querySelectorAll('[data-security-review]').forEach(button=>button.onclick=()=>openSecurityReview(button.dataset.securityReview));
}

function renderSecurityMovements(rows){
  const list=$('securityMovementList');
  const filter=$('securityLedgerFilter')?.value||'unreviewed';
  if(filter!=='all')rows=rows.filter(row=>row.review_status===filter);
  if(!rows.length){list.className='security-movement-list empty';list.textContent='No sightings in this view for the selected day.';return}
  list.className='security-movement-list';
  list.innerHTML=rows.map(securityMovementMarkup).join('');bindSecurityMovements(list);
}

function renderSecurityReviewQueue(rows,groups){
  const byId=new Map(rows.map(row=>[row.id,row]));
  const reviewGroups=(groups||rows.filter(row=>row.review_status==='unreviewed').map(row=>[row.id]))
    .map(ids=>ids.map(id=>byId.get(id)).filter(Boolean)).filter(group=>group.length);
  const list=$('securityReviewList');
  $('securityReviewCount').textContent=`${reviewGroups.length} open`;
  if(!reviewGroups.length){list.className='security-movement-list empty security-clear-state';list.innerHTML='<b>Review queue clear</b><span>New vehicle findings will appear here before they teach the known-car registry.</span>';return}
  list.className='security-movement-list security-review-list';list.innerHTML=reviewGroups.map(([first,...repeats])=>`${securityMovementMarkup(first)}${repeats.length
    ?`<details><summary>${repeats.length} more sightings with this suggested match</summary>${repeats.map(securityMovementMarkup).join('')}</details>`:''
    }`).join('');
  bindSecurityMovements(list);
}

function renderKnownVehicles(rows,summary){
  $('securityKnownStats').innerHTML=[securityMetric('Known',rows.length),securityMetric('Confirmed sightings',summary.known_observations||0),securityMetric('Staff-linked',rows.filter(row=>row.person_entity).length),securityMetric('Flagged',rows.filter(row=>row.flagged).length)].join('');
  const list=$('securityKnownVehicles');
  if(!rows.length){list.className='security-known-list empty';list.textContent='Confirm and tag an observation to begin the known-car database.';return}
  list.className='security-known-list';
  list.innerHTML=rows.map(row=>`<div class="security-known-vehicle ${row.flagged?'flagged':''}"><div><b>${esc(securityVehicleName(row))}</b><small>${esc([row.vehicle_color,row.vehicle_make,row.vehicle_model,row.license_plate].filter(Boolean).join(' · ')||'Appearance retained from reviewed evidence')}</small><span>${esc(row.subject_category||'unknown')} · ${Number(row.confirmed_observations||0)} confirmed · last ${row.last_seen_at?esc(timeLabel(row.last_seen_at)):'—'}</span>${row.flag_reason?`<em>${esc(row.flag_reason)}</em>`:''}</div><button type="button" class="secondary" data-archive-known="${esc(row.id)}">Archive</button></div>`).join('');
  list.querySelectorAll('[data-archive-known]').forEach(button=>button.onclick=async()=>{if(!confirm('Archive this known-car record? Earlier evidence remains in the audit ledger.'))return;button.disabled=true;try{await api(`api/v1/admin/security/known-vehicles/${encodeURIComponent(button.dataset.archiveKnown)}`,{method:'DELETE'});toast('Known car archived');await loadSecurityWorkspace()}catch(error){toast(error.message)}finally{button.disabled=false}});
}

function securityCameraRow(row,catalog){
  const selected=row.camera_entity_id||'';
  const options=[...catalog];if(selected&&!options.some(item=>item.entity_id===selected))options.push({entity_id:selected,name:row.display_name||selected});
  return `<div class="security-camera-row"><label>Camera<select name="camera_entity_id">${options.map(item=>`<option value="${esc(item.entity_id)}" ${item.entity_id===selected?'selected':''}>${esc(item.name||item.entity_id)}</option>`).join('')}</select></label><label>Name<input name="display_name" value="${esc(row.display_name||'')}"></label><label>Role<select name="source_role">${[['entry_exit','Entry / exit'],['parking','Parking'],['doorbell','Doorbell'],['perimeter','Perimeter'],['supporting','Supporting']].map(([value,label])=>`<option value="${value}" ${row.source_role===value?'selected':''}>${label}</option>`).join('')}</select></label><label>Direction<select name="direction_rule">${[['none','No direction rule'],['front_right_entry','Vehicle front right = entry'],['front_left_entry','Vehicle front left = entry'],['toward_entry','Toward camera = entry'],['away_entry','Away from camera = entry']].map(([value,label])=>`<option value="${value}" ${row.direction_rule===value?'selected':''}>${label}</option>`).join('')}</select></label><label class="security-camera-check"><input type="checkbox" name="enabled" ${row.enabled==null||Boolean(row.enabled)?'checked':''}>Enabled</label><label class="security-camera-check"><input type="checkbox" name="always_analyze" ${row.always_analyze?'checked':''}>Always analyze</label><button type="button" class="danger" data-remove-security-camera>Remove</button></div>`;
}

function renderSecurityCameras(rows,catalog){
  const list=$('securityCameraList');list.dataset.catalog=JSON.stringify(catalog);list.innerHTML=rows.map(row=>securityCameraRow(row,catalog)).join('');bindSecurityCameraRows();
}
function bindSecurityCameraRows(){$('securityCameraList')?.querySelectorAll('[data-remove-security-camera]').forEach(button=>button.onclick=()=>button.closest('.security-camera-row').remove())}

let securityReviewEvidenceRequest;

function resetSecurityReviewEvidence(){
  securityReviewEvidenceRequest?.abort();
  $('securityMovementEvidence')?.querySelectorAll('img').forEach(image=>{
    if(image.dataset.objectUrl)URL.revokeObjectURL(image.dataset.objectUrl);
    image.removeAttribute('src');
    delete image.dataset.objectUrl;
    image.hidden=true;
  });
}

async function renderSecurityEvidenceImage(panel,evidenceId,signal){
  const image=panel.querySelector('img'),status=panel.querySelector('[data-frame-status]');
  status.hidden=false;
  if(!evidenceId){
    status.textContent='No retained image is available.';
    return;
  }
  status.textContent='Loading retained image…';
  try{
    const response=await fetch(`api/v1/admin/vehicle-learning/evidence/${encodeURIComponent(evidenceId)}`,{
      cache:'no-store',credentials:'same-origin',signal,
    });
    if(!response.ok)throw new Error(`Retained image unavailable (${response.status})`);
    const blob=await response.blob();
    if(signal.aborted)return;
    const url=URL.createObjectURL(blob);
    image.src=url;
    image.dataset.objectUrl=url;
    image.hidden=false;
    status.hidden=true;
  }catch(error){
    if(!signal.aborted)status.textContent=error.message||'Retained image unavailable';
  }
}

function loadSecurityReviewEvidence(row){
  const form=$('securityMovementForm');
  let stage=$('securityMovementEvidence');
  if(!stage){
    form.querySelector('.dialog-head').insertAdjacentHTML('afterend',`
      <figure id="securityMovementEvidence" class="security-review-evidence">
        <div class="security-review-images">
          <section data-review-context><h3>Full camera frame</h3>
            <div class="security-review-frame"><span data-frame-status></span><img alt="Full camera frame" hidden></div>
          </section>
          <section data-review-subject><h3></h3>
            <div class="security-review-frame"><span data-frame-status></span><img alt="Image for the vehicle being reviewed" hidden></div>
          </section>
        </div>
        <figcaption></figcaption>
        <div class="security-partial-plate" hidden><small></small><strong></strong></div>
      </figure>`);
    stage=$('securityMovementEvidence');
  }
  resetSecurityReviewEvidence();
  securityReviewEvidenceRequest=new AbortController();
  const {signal}=securityReviewEvidenceRequest;
  const context=stage.querySelector('[data-review-context]'),subject=stage.querySelector('[data-review-subject]');
  const separateCrop=Boolean(row.frame_evidence_id&&row.evidence_id&&row.frame_evidence_id!==row.evidence_id);
  context.hidden=!separateCrop;
  const selected=row.other_vehicles?.length?`Vehicle ${Number(row.vehicle_index)+1}`:'Vehicle';
  subject.querySelector('h3').textContent=separateCrop?`Reviewing ${selected} · crop`:`Reviewing ${selected} · retained image`;
  const caption=stage.querySelector('figcaption');
  caption.textContent=[row.camera_name||row.camera_entity_id,row.observed_at?timeLabel(row.observed_at):'',
    row.other_vehicles?.length&&!separateCrop?'Separate crop unavailable or original frame expired. Check the evidence before confirming.':'',
  ].filter(Boolean).join(' · ');
  const pattern=String(row.partial_plate_pattern||'').trim(),views=Number(row.plate_evidence_views||0);
  const plate=stage.querySelector('.security-partial-plate');
  plate.hidden=!pattern;
  plate.querySelector('small').textContent=`${views>1?`Combined from ${views} views · `:'Partial plate evidence · '}? means unreadable`;
  plate.querySelector('strong').textContent=pattern;
  if(separateCrop)renderSecurityEvidenceImage(context,row.frame_evidence_id,signal);
  renderSecurityEvidenceImage(subject,row.evidence_id||row.frame_evidence_id,signal);
}

function renderParkingGateContext(form, candidates){
  let section=form.querySelector('#securityParkingGateContext');
  if(!section){
    section=document.createElement('section');
    section.id='securityParkingGateContext';
    section.className='security-partial-plate';
    form.querySelector('.security-review-grid').before(section);
  }
  section.hidden=!Array.isArray(candidates);
  section.replaceChildren();
  if(section.hidden)return;

  const heading=document.createElement('b');
  heading.textContent='Gate context for this parking sighting';
  section.append(heading);
  const note=document.createElement('small');
  note.textContent=candidates.length
    ? 'Compare these confirmed arrivals with the parking image before linking a vehicle.'
    : 'No recent plate-matched arrival available for comparison.';
  section.append(note);
  for(const candidate of candidates){
    const item=document.createElement('div');
    item.className='security-movement-actions';
    const label=document.createElement('span');
    label.textContent=`${candidate.name} · ${candidate.camera_name} · entered ${timeLabel(candidate.observed_at)}`;
    const view=document.createElement('button');
    view.type='button';
    view.className='secondary';
    view.textContent='View gate frame';
    view.onclick=()=>viewRetainedCameraEvidence(candidate.evidence_id,view);
    item.append(label,view);
    const select=form.elements.known_vehicle_id;
    if([...select.options].some(option=>option.value===String(candidate.known_vehicle_id))){
      const choose=document.createElement('button');
      choose.type='button';
      choose.className='secondary';
      choose.textContent='Select vehicle';
      choose.onclick=()=>{
        select.value=String(candidate.known_vehicle_id);
        select.dispatchEvent(new Event('change',{bubbles:true}));
        select.focus();
      };
      item.append(choose);
    }
    section.append(item);
  }
}

const normalizeReviewPlate=value=>String(value||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const reviewPlateConflict=(plate,vehicle)=>Boolean(normalizeReviewPlate(plate)&&normalizeReviewPlate(vehicle?.license_plate)
  &&normalizeReviewPlate(plate)!==normalizeReviewPlate(vehicle.license_plate));
const reviewKnownVehicleLabel=vehicle=>{
  const name=vehicle.display_name||securityVehicleName(vehicle);
  const description=[vehicle.vehicle_color,vehicle.vehicle_make,vehicle.vehicle_model].filter(Boolean).join(' ');
  return description&&!name.toLowerCase().includes(description.toLowerCase())?`${name} · ${description}`:name;
};
const reviewVehicleOption=vehicle=>{
  const plate=vehicle.license_plate?` · ${vehicle.license_plate}`:'';
  return `<option value="${esc(vehicle.id)}">${esc(reviewKnownVehicleLabel(vehicle)+plate)}</option>`;
};
const reviewVehicleChoices=()=>[...(securityWorkspace?.known_vehicles||[])]
  .sort((a,b)=>reviewKnownVehicleLabel(a).localeCompare(reviewKnownVehicleLabel(b)));

function setupReviewSaveFeedback(form,known){
  let feedback=form.querySelector('#securityReviewSaveFeedback');
  if(!feedback){
    feedback=document.createElement('div');
    feedback.id='securityReviewSaveFeedback';
    feedback.className='security-review-save-feedback';
    feedback.innerHTML='<p role="status" data-review-message></p><button class="secondary" type="submit" data-vehicle-only hidden>Confirm vehicle only</button><button class="secondary" type="button" data-request-phone hidden>Check phone GPS</button><p role="status" data-phone-status hidden></p>';
    form.querySelector('.dialog-actions').before(feedback);
  }
  const message=feedback.querySelector('[data-review-message]');
  const alternative=feedback.querySelector('[data-vehicle-only]');
  const sync=()=>{
    const vehicle=known.find(item=>String(item.id)===form.elements.known_vehicle_id.value);
    const conflict=form.elements.review_status.value==='confirmed'&&reviewPlateConflict(form.elements.license_plate.value,vehicle);
    alternative.hidden=!conflict;
    message.textContent=conflict
      ? `The reading differs from the registered plate (${vehicle.license_plate}). Confirm vehicle only to save the match and keep the disputed reading in camera evidence.`
      : '';
  };
  form.elements.license_plate.oninput=sync;
  form.elements.review_status.onchange=sync;
  sync();
  return sync;
}

function setupPhonePresenceReview(form,row){
  const people=form.elements.staff_person_entity;
  const button=form.querySelector('[data-request-phone]');
  const message=form.querySelector('[data-phone-status]');
  const dialog=form.closest('dialog');
  const scopedPeople=new Set(row.phone_presence_people||[]);
  const sync=()=>{
    button.hidden=!scopedPeople.has(people.value);
    message.hidden=true;
    button.disabled=false;
  };
  people.onchange=sync;
  sync();
  button.onclick=async()=>{
    const selected=people.value;
    const sameReview=()=>dialog.open&&form.elements.id.value===row.id&&people.value===selected;
    const path=`api/v1/admin/security/movements/${encodeURIComponent(row.id)}/phone-presence`;
    button.disabled=true;
    message.hidden=false;
    message.textContent='Checking the selected phone…';
    try{
      let result=await api(path,{method:'POST',body:JSON.stringify({person_entity:selected})});
      for(let attempt=0;attempt<4&&result.status==='waiting'&&sameReview();attempt++){
        message.textContent='Waiting for a fresh fix…';
        await new Promise(resolve=>setTimeout(resolve,4000));
        if(!sameReview())return;
        result=await api(`${path}?person_entity=${encodeURIComponent(selected)}`,{cache:'no-store'});
      }
      if(sameReview()){
        message.textContent=result.status==='on_site'?'Phone GPS confirms estate presence.'
          :result.status==='away'?'The phone reported outside the estate. Review the camera evidence for the crossing.'
          :'No qualifying fix received. Review this sighting using the camera evidence.';
      }
    }catch(error){
      if(sameReview())message.textContent=error.message||'Phone request unavailable.';
    }finally{
      if(sameReview())button.disabled=false;
    }
  };
  return sync;
}

function reviewVehicleLabel(row){
  return `Vehicle ${Number(row.vehicle_index)+1} · ${securityVehicleName(row)}`;
}

function renderOtherVehicleReviews(form, current){
  let section=form.querySelector('#securityOtherVehicles');
  if(!section){
    section=document.createElement('section');
    section.id='securityOtherVehicles';
    section.className='security-other-vehicles';
    form.elements.known_vehicle_id.closest('label').after(section);
  }
  const other=current.other_vehicles||[];
  section.hidden=!other.length;
  section.replaceChildren();
  if(!other.length)return;

  const known=reviewVehicleChoices();
  const staff=securityWorkspace?.staff||[];
  const heading=document.createElement('h3');
  heading.textContent=other.length===1?'Other vehicle in this frame':'Other vehicles in this frame';
  section.append(heading);
  for(const row of other){
    const card=document.createElement('article');
    card.className='security-other-vehicle';
    card.innerHTML=`<header><b>${esc(reviewVehicleLabel(row))}</b><small data-other-status role="status">${esc(row.review_status||'unreviewed')}</small></header>
      <div class="security-review-grid">
        <label>Known vehicle<select data-other-known><option value="">No known vehicle</option>${known.map(reviewVehicleOption).join('')}</select></label>
        <label>Staff / contractor<select data-other-staff><option value="">Not linked</option>${staff.map(person=>
          `<option value="${esc(person.person_entity)}">${esc(person.name)}</option>`).join('')}</select></label>
      </div>
      <div class="dialog-actions">
        ${row.evidence_id?`<button type="button" class="secondary" data-other-evidence>${row.evidence_id===current.evidence_id?'View shared frame':'View vehicle crop'}</button>`:''}
        <button type="button" data-other-save>Save vehicle ${Number(row.vehicle_index)+1}</button>
      </div>`;
    const knownSelect=card.querySelector('[data-other-known]');
    const staffSelect=card.querySelector('[data-other-staff]');
    const save=card.querySelector('[data-other-save]');
    const status=card.querySelector('[data-other-status]');
    const heading=card.querySelector('header b');
    knownSelect.value=String(row.known_vehicle_id||'');
    if(knownSelect.selectedIndex<0)knownSelect.selectedIndex=0;
    staffSelect.value=String(row.staff_person_entity||'');
    if(staffSelect.selectedIndex<0)staffSelect.selectedIndex=0;
    let savedKnown=knownSelect.value, savedStaff=staffSelect.value;
    save.disabled=true;
    const saveLabel=save.textContent;
    const update=()=>{
      save.disabled=knownSelect.value===savedKnown&&staffSelect.value===savedStaff;
      const conflict=reviewPlateConflict(row.license_plate,known.find(item=>String(item.id)===knownSelect.value));
      save.textContent=conflict&&!save.disabled?'Confirm vehicle only':saveLabel;
      status.textContent=save.disabled?'':conflict?'Plate differs from registry. Camera evidence is retained.':'Unsaved assignment';
    };
    knownSelect.onchange=()=>{
      const vehicle=known.find(item=>String(item.id)===knownSelect.value);
      staffSelect.value=vehicle?.person_entity||'';
      if(staffSelect.selectedIndex<0)staffSelect.selectedIndex=0;
      update();
    };
    staffSelect.onchange=update;
    const evidence=card.querySelector('[data-other-evidence]');
    if(evidence)evidence.onclick=()=>viewRetainedCameraEvidence(row.evidence_id,evidence);
    save.onclick=async()=>{
      const vehicle=known.find(item=>String(item.id)===knownSelect.value);
      const staffChanged=staffSelect.value!==savedStaff;
      const knownChanged=knownSelect.value!==savedKnown;
      const payload={
        movement_state:row.movement_state,
        license_plate:row.license_plate||'',
        subject_category:vehicle?.subject_category||(staffChanged&&staffSelect.value?'staff':row.subject_category),
        staff_person_entity:staffSelect.value,
        tag_label:vehicle?.display_name||(knownChanged?'':row.tag_label||''),
        known_vehicle_id:knownSelect.value,
        flagged:vehicle?Boolean(vehicle.flagged):Boolean(row.flagged),
        flag_reason:vehicle?.flag_reason??row.flag_reason??'',
        review_status:'confirmed',
        confirm_vehicle_only:reviewPlateConflict(row.license_plate,vehicle),
        review_notes:row.review_notes||'',
      };
      save.disabled=knownSelect.disabled=staffSelect.disabled=true;
      status.textContent='Saving…';
      try{
        const result=await saveSecurityReview(`api/v1/admin/security/movements/${encodeURIComponent(row.id)}`,{method:'PATCH',body:JSON.stringify(payload)});
        savedKnown=String(result.known_vehicle_id||'');
        knownSelect.value=savedKnown;
        if(knownSelect.selectedIndex<0)knownSelect.selectedIndex=0;
        savedKnown=knownSelect.value;
        savedStaff=staffSelect.value;
        Object.assign(row,payload,{
          known_vehicle_id:result.known_vehicle_id,
          license_plate:result.plate_disputed?'':payload.license_plate,
          staff_name:staff.find(person=>person.person_entity===savedStaff)?.name,
        });
        heading.textContent=reviewVehicleLabel(row);
        save.textContent=saveLabel;
        status.textContent=result.plate_disputed?'Vehicle saved. Plate evidence retained.':'Saved';
        await loadSecurityWorkspace();
      }catch(error){
        status.textContent=error.message;
        save.disabled=false;
      }finally{
        knownSelect.disabled=staffSelect.disabled=false;
      }
    };
    section.append(card);
  }
}

async function openSecurityReview(id){
  let row;
  try{row=await api(`api/v1/admin/security/movements/${encodeURIComponent(id)}?_live=${Date.now()}`,{cache:'no-store',headers:{'Cache-Control':'no-cache'}})}catch(error){toast(error.message||'That vehicle observation could not be loaded');return}
  const form=$('securityMovementForm');form.reset();form.elements.id.value=row.id;form.elements.movement_state.value=row.movement_state||'unknown';form.elements.license_plate.value=row.license_plate||'';form.elements.subject_category.value=row.subject_category||'unknown';form.elements.tag_label.value=row.tag_label||row.staff_name||'';form.elements.flagged.checked=Boolean(row.flagged);form.elements.flag_reason.value=row.flag_reason||'';form.elements.review_status.value=row.review_status==='rejected'?'rejected':'confirmed';form.elements.review_notes.value=row.review_notes||'';
  const staffSelect=form.elements.staff_person_entity,linkedPerson=String(row.staff_person_entity||'');staffSelect.innerHTML='<option value="">Not linked</option>'+((securityWorkspace?.staff)||[]).map(person=>`<option value="${esc(person.person_entity)}">${esc(person.name)}</option>`).join('');staffSelect.value=[...staffSelect.options].some(option=>option.value===linkedPerson)?linkedPerson:'';staffSelect.dispatchEvent(new Event('change',{bubbles:true}));
  const knownSelect=form.elements.known_vehicle_id;
  const known=reviewVehicleChoices();
  knownSelect.innerHTML='<option value="">Choose a known vehicle or enter a new tag</option>'+known.map(reviewVehicleOption).join('');
  knownSelect.value=known.some(vehicle=>String(vehicle.id)===String(row.known_vehicle_id))?String(row.known_vehicle_id):'';
  const syncKnown=()=>{
    const vehicle=known.find(item=>String(item.id)===knownSelect.value);
    form.elements.tag_label.readOnly=Boolean(vehicle);
    if(!vehicle)return;
    form.elements.flagged.checked=Boolean(vehicle.flagged);
    form.elements.flag_reason.value=vehicle.flag_reason||'';
    form.elements.tag_label.value=vehicle.display_name||'';
    staffSelect.value=[...staffSelect.options].some(option=>option.value===vehicle.person_entity)?vehicle.person_entity:'';
    form.elements.subject_category.value=vehicle.subject_category||'unknown';
  };
  const syncReviewFeedback=setupReviewSaveFeedback(form,known);
  const syncPhoneReview=setupPhonePresenceReview(form,row);
  knownSelect.onchange=()=>{
    form.elements.tag_label.value='';
    staffSelect.value='';
    form.elements.subject_category.value='unknown';
    syncKnown();
    syncReviewFeedback();
    syncPhoneReview();
  };
  syncKnown();
  const gateFrame=Boolean(row.evidence_id)&&['front_gate','rear_gate'].includes(row.observation_zone);
  if((row.edge_event_types||[]).includes('identity_source:confirmed_gate_visit'))staffSelect.value=linkedPerson;
  syncPhoneReview();
  const visitButton=form.querySelector('[data-visit-only]');
  visitButton.hidden=!gateFrame;
  renderParkingGateContext(form,row.gate_candidates);
  renderOtherVehicleReviews(form,row);
  const dialog=$('securityMovementDialog');
  if(!dialog.dataset.evidenceCleanup){
    dialog.dataset.evidenceCleanup='true';
    dialog.addEventListener('close',resetSecurityReviewEvidence);
  }
  $('securityMovementTitle').textContent=row.other_vehicles?.length?reviewVehicleLabel(row):securityVehicleName(row);
  form.querySelector('.dialog-actions button[type="submit"]').textContent=row.other_vehicles?.length
    ? `Save vehicle ${Number(row.vehicle_index)+1}` : 'Save review';
  dialog.showModal();
  loadSecurityReviewEvidence(row);
}

function renderEufyRoster(data){
  const people=Object.entries(data.people||{}).sort((a,b)=>a[1].localeCompare(b[1]));
  const personOptions=(selected='')=>{
    const unavailable=selected&&!Object.hasOwn(data.people||{},selected)
      ? `<option value="${esc(selected)}" selected disabled>Unavailable: ${esc(selected)}</option>` : '';
    return '<option value="">Unlinked</option>'+unavailable+people.map(([entity,name])=>
      `<option value="${esc(entity)}"${entity===selected?' selected':''}>${esc(name)}</option>`
    ).join('');
  };
  const entries=new Map((data.entries||[]).map(item=>[item.reference,item]));
  const links=(data.links||[]).slice().sort((a,b)=>
    (entries.get(a.reference)?.name||a.name).localeCompare(entries.get(b.reference)?.name||b.name)
  );
  const savedReferences=new Set(links.map(link=>link.reference).filter(Boolean));
  const renderRow=(entry,link)=>{
    const name=entry?.name||link.name,reference=entry?.reference||link?.reference||'';
    const source=entry?.homebase||(reference?'Missing from the latest roster':'Exact-name link');
    const label=link ? `${name} → ${data.people?.[link.person_entity]||link.person_entity}` : name;
    return `<form class="eufy-roster-row" data-eufy-roster-link>
      <div><b>${esc(label)}</b><small>${esc(source)}</small></div>
      <input type="hidden" name="name" value="${esc(name)}">
      <input type="hidden" name="reference" value="${esc(reference)}">
      <label>Estate person<select name="person_entity">${personOptions(link?.person_entity)}</select></label>
      <button type="submit">${link?'Update link':'Save link'}</button></form>`;
  };
  $('securityEufySavedTitle').textContent=`Saved links (${links.length})`;
  $('securityEufySaved').innerHTML=links.map(link=>renderRow(entries.get(link.reference),link)).join('')
    || '<p class="muted">No saved links yet.</p>';
  $('securityEufyLinks').innerHTML=[...entries.values()].filter(entry=>!savedReferences.has(entry.reference))
    .sort((a,b)=>a.name.localeCompare(b.name)).map(entry=>renderRow(entry)).join('')
    || '<p class="muted">No other roster entries loaded.</p>';
  $('securityEufyManual').elements.person_entity.innerHTML=personOptions();
  const timestamp=data.refreshed_at?communicationTimeForRoster(data.refreshed_at):'';
  $('securityEufyStatus').textContent=timestamp?`${data.partial?'Partial Eufy roster':'Eufy roster refreshed'} · ${timestamp}`:'No Eufy roster snapshot saved.';
}

function communicationTimeForRoster(value){
  return new Date(value).toLocaleString([],{month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZone:'Europe/Rome'});
}

async function loadEufyRoster(refresh=false){
  const control=$('securityEufyRefresh'),status=$('securityEufyStatus');
  control.disabled=true;
  status.textContent=refresh?'Reading Familiar Faces from HomeBase…':'Loading roster links…';
  try{
    renderEufyRoster(await api(`api/v1/admin/security/eufy-roster${refresh?'/refresh':''}`,refresh?{method:'POST'}:{}));
  }catch(error){status.textContent=error.message}
  finally{control.disabled=false}
}

async function submitEufyRosterLink(event){
  event.preventDefault();
  const form=event.target,button=event.submitter,fields=new FormData(form);
  if(!fields.has('person_entity')){
    $('securityEufyStatus').textContent='Choose an available estate person or select Unlinked.';
    return;
  }
  button.disabled=true;
  try{
    const data=await api('api/v1/admin/security/eufy-roster/link',{method:'PUT',body:JSON.stringify(Object.fromEntries(fields))});
    if(form.id==='securityEufyManual')form.reset();
    renderEufyRoster(data);
    toast('Eufy roster link saved');
  }catch(error){$('securityEufyStatus').textContent=error.message}
  finally{button.disabled=false}
}

$('securityEufyRoster')?.addEventListener('toggle',event=>{if(event.target.open)loadEufyRoster()});
$('securityEufyRefresh')?.addEventListener('click',()=>loadEufyRoster(true));
$('securityEufySaved')?.addEventListener('submit',submitEufyRosterLink);
$('securityEufyLinks')?.addEventListener('submit',submitEufyRosterLink);
$('securityEufyManual')?.addEventListener('submit',submitEufyRosterLink);

async function loadSecurityWorkspace(){
  if(!$('view-admin-security')||!state.session?.permissions?.admin)return;
  const path=`api/v1/admin/security/dashboard?day=${encodeURIComponent(securityDateValue())}&_live=${Date.now()}`;
  try{const data=await api(path,{cache:'no-store',headers:{'Cache-Control':'no-cache'}});renderSecurityWorkspace(data);return data}catch(error){$('securityMovementList').className='security-movement-list empty';$('securityMovementList').textContent=error.message;return null}
}

if($('securityDay'))$('securityDay').value=new Date().toLocaleDateString('en-CA',{timeZone:'Europe/Rome'});
$('securityRefresh')?.addEventListener('click',async event=>{const button=event.currentTarget,status=$('securityActionStatus'),label=button.textContent;button.disabled=true;button.textContent='Refreshing…';if(status)status.textContent='Loading the selected ledger day…';try{const data=await loadSecurityWorkspace();if(!data)throw new Error('Could not refresh the Security ledger');if(status)status.textContent=`Updated · ${data.summary?.vehicles||0} vehicle finding${data.summary?.vehicles===1?'':'s'}`}catch(error){if(status)status.textContent=error.message;toast(error.message)}finally{button.disabled=false;button.textContent=label}});
$('securityDay')?.addEventListener('change',loadSecurityWorkspace);
$('securityLedgerFilter')?.addEventListener('change',()=>renderSecurityMovements(securityWorkspace?.movements||[]));
$('securityScan')?.addEventListener('click',async event=>{const button=event.currentTarget,status=$('securityActionStatus'),label=button.textContent;button.disabled=true;button.textContent='Analyzing…';if(status)status.textContent='Checking recurring presence cameras…';try{const result=await api('api/v1/admin/security/scan',{method:'POST'}),results=result.results||[],duplicates=results.filter(row=>row.duplicate).length,checked=results.length,message=result.movements?`${result.movements} new vehicle finding${result.movements===1?'':'s'} added`:`${checked} camera${checked===1?'':'s'} checked${duplicates?` · ${duplicates} unchanged`:''}`;await loadSecurityWorkspace();if(status)status.textContent=message;toast(message)}catch(error){if(status)status.textContent=error.message;toast(error.message)}finally{button.disabled=false;button.textContent=label}});
$('securityAddCamera')?.addEventListener('click',()=>{const list=$('securityCameraList'),catalog=JSON.parse(list.dataset.catalog||'[]');if(!catalog.length){toast('No Home Assistant cameras are currently available');return}list.insertAdjacentHTML('beforeend',securityCameraRow({enabled:true,source_role:'supporting',direction_rule:'none'},catalog));bindSecurityCameraRows()});
$('securityCameraForm')?.addEventListener('submit',async event=>{event.preventDefault();const button=event.submitter,rows=[...$('securityCameraList').querySelectorAll('.security-camera-row')].map(node=>{const get=name=>node.querySelector(`[name="${name}"]`);return{camera_entity_id:get('camera_entity_id').value,display_name:get('display_name').value,source_role:get('source_role').value,direction_rule:get('direction_rule').value,enabled:get('enabled').checked,always_analyze:get('always_analyze').checked}});button.disabled=true;try{await saveSecurityReview('api/v1/admin/security/cameras',{method:'PUT',body:JSON.stringify({cameras:rows})});toast('Security camera pipeline saved');await loadSecurityWorkspace()}catch(error){toast(error.message)}finally{button.disabled=false}});
$('securityMovementForm')?.addEventListener('submit',async event=>{
  event.preventDefault();
  const fields=event.currentTarget,form=new FormData(fields),button=event.submitter;
  const message=fields.querySelector('[data-review-message]');
  const payload=Object.fromEntries(form);
  delete payload.id;
  payload.flagged=form.has('flagged');
  payload.confirm_vehicle_only=Boolean(button?.hasAttribute('data-vehicle-only'));
  payload.confirm_visit_only=Boolean(button?.hasAttribute('data-visit-only'));
  if(payload.confirm_visit_only)payload.review_status='confirmed';
  const buttons=[...fields.querySelectorAll('button[type="submit"]')];
  buttons.forEach(control=>control.disabled=true);
  if(message)message.textContent='Saving review…';
  try{
    const result=await saveSecurityReview(`api/v1/admin/security/movements/${encodeURIComponent(form.get('id'))}`,{method:'PATCH',body:JSON.stringify(payload)});
    if(result.plate_disputed){
      fields.elements.license_plate.value='';
      fields.querySelector('[data-vehicle-only]').hidden=true;
    }
    const text=result.visit_only?'Gate visit confirmed':result.plate_disputed?'Vehicle confirmed. Plate reading kept in camera evidence.':'Review saved';
    if(message)message.textContent=text;
    if($('securityOtherVehicles')?.hidden!==false)$('securityMovementDialog').close();
    toast(text);
    await loadSecurityWorkspace();
  }catch(error){
    if(message){message.textContent=error.message;message.setAttribute('role','alert')}
    else toast(error.message);
  }finally{
    buttons.forEach(control=>control.disabled=false);
  }
});

window.loadSecurityWorkspace=loadSecurityWorkspace;
