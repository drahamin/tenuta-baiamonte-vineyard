(() => {
  'use strict';
  const get = id => document.getElementById(id);
  const names = {
    activeUsers:'Active users', newUsers:'New users', sessions:'Sessions', engagedSessions:'Engaged sessions',
    engagementRate:'Engagement rate', screenPageViews:'Views', keyEvents:'Key events', eventCount:'Events', totalUsers:'Total users',
    userEngagementDuration:'Engagement time', totalRevenue:'Total revenue', purchaseRevenue:'Purchase revenue',
    ecommercePurchases:'Purchases', totalPurchasers:'Purchasers', refundAmount:'Refunds', itemsViewed:'Items viewed',
    itemsAddedToCart:'Items added to cart', itemsPurchased:'Items purchased', itemRevenue:'Item revenue',
    addToCarts:'Add-to-cart events', checkouts:'Checkouts', firstUserPrimaryChannelGroup:'First user channel',
    firstUserSourceMedium:'First user source / medium', sessionPrimaryChannelGroup:'Session channel',
    sessionSourceMedium:'Session source / medium', sessionCampaignName:'Campaign', sessionManualCampaignName:'Manual campaign',
    sessionManualSourceMedium:'Manual source / medium', sessionGoogleAdsCampaignName:'Google Ads campaign', eventName:'Event',
    pagePath:'Page path', pageTitle:'Page title', landingPage:'Landing page', newVsReturning:'Visitor type', country:'Country',
    city:'City', region:'Region', language:'Language', userAgeBracket:'Age bracket', userGender:'Gender', brandingInterest:'Interest',
    audienceName:'Audience', deviceCategory:'Device', browser:'Browser', operatingSystem:'Operating system',
    screenResolution:'Screen resolution', itemName:'Item', minutesAgo:'Minutes ago', unifiedScreenName:'Page title',
    date:'Date', query:'Google search query', page:'Page', device:'Device', clicks:'Clicks', impressions:'Impressions',
    ctr:'Click-through rate', position:'Average position', cohort:'First visit', cohortNthDay:'Days since first visit',
    cohortActiveUsers:'Active users', cohortTotalUsers:'Cohort size',
  };
  const tabs = {
    Overview: [],
    Acquisition: [
      ['first-channels','User acquisition by channel'], ['first-sources','User acquisition by source / medium'],
      ['channels','Traffic acquisition by channel'], ['sources','Traffic acquisition by source / medium'],
      ['campaigns','Session campaigns'], ['non-google-campaigns','Manually tagged campaigns'], ['google-ads','Google Ads campaigns'],
      ['leads','Lead acquisition events'],
    ],
    Engagement: [['pages','Page paths'], ['page-titles','Page titles'], ['landing-pages','Landing pages'], ['events','Events'], ['key-events','Key events']],
    Retention: [['retention','New and returning users'], ['retention-cohorts','Day 0–7 acquisition cohorts']],
    Audience: [['countries','Countries'], ['regions','Regions'], ['cities','Cities'], ['languages','Languages'], ['ages','Age'], ['genders','Gender'], ['interests','Interests'], ['audiences','GA4 audiences']],
    Technology: [['devices','Devices'], ['browsers','Browsers'], ['operating-systems','Operating systems'], ['screens','Screen resolutions']],
    Monetization: [['revenue','Revenue totals'], ['products','Ecommerce products'], ['shopping','Shopping activity by day']],
    'Google Search': [['search-queries','Search queries'], ['search-pages','Organic landing pages'], ['search-countries','Countries'], ['search-devices','Devices']],
    Realtime: [],
  };
  const ranges = new Set(['7', '28', '90']);
  const percentages = new Set(['engagementRate','ctr']);
  const currencies = new Set(['totalRevenue','purchaseRevenue','refundAmount','itemRevenue']);
  const number = new Intl.NumberFormat(undefined, {maximumFractionDigits: 1});
  const day = 86400000;
  let tab = 'Overview', version = 0, page = 1, selected = '', start = '', end = '', initialized = false;
  let visibleTimer;

  function node(tag, text, className) {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (className) n.className = className;
    return n;
  }
  function button(label, cb) {
    const n = node('button',label);
    n.type = 'button';
    n.addEventListener('click', cb);
    return n;
  }
  const metric = value => value == null || value === '' || !Number.isFinite(Number(value)) ? null : Number(value);
  function displayMetric(value, key, currency) {
    const n = metric(value);
    if (n === null) return '—';
    if (percentages.has(key)) return number.format(n * 100) + '%';
    if (key === 'userEngagementDuration') return n >= 60 ? number.format(n / 60) + ' min' : number.format(n) + ' sec';
    if (currencies.has(key)) {
      if (/^[A-Z]{3}$/.test(currency || '')) return new Intl.NumberFormat(undefined, {style:'currency',currency}).format(n);
      return number.format(n) + ' (currency unavailable)';
    }
    return number.format(n);
  }
  function dateISO(timestamp) {
    return new Date(timestamp).toISOString().slice(0, 10);
  }
  function onCalendar(iso, offset = 0) {
    return dateISO(new Date(iso + 'T00:00:00Z').valueOf() + offset * day);
  }
  function preset(days) {
    const now = new Date();
    const localDate = [now.getFullYear(), String(now.getMonth()+1).padStart(2,'0'), String(now.getDate()).padStart(2,'0')].join('-');
    get('analyticsEnd').value = onCalendar(localDate, -1);
    get('analyticsStart').value = onCalendar(localDate,-days);
  }
  function fmtDimension(value, column) {
    if (value == null || value === '') return '—';
    const s = String(value);
    if (column === 'date' && /^\d{8}$/.test(s)) return s.slice(0,4)+'-'+s.slice(4,6)+'-'+s.slice(6,8);
    if (column === 'cohortNthDay' || column === 'minutesAgo') return String(Number(s));
    return s;
  }
  function fetchReport(report, from=start, through=end, offsetPage=1) {
    const params = new URLSearchParams({report, page:String(offsetPage)});
    if (!report.startsWith('live-')) { params.set('start',from); params.set('end',through); }
    return api('api/v1/admin/analytics/report?' + params);
  }
  function empty(text) { return node('p', text, 'analytics-notice'); }
  function source(result) {
    const m = result.metadata || {};
    const parts = [result.report.startsWith('search-') ? 'Google Search Console · finalized data' : 'Google Analytics 4'];
    if (m.time_zone) parts.push(m.time_zone);
    if (m.thresholded) parts.push('Google may withhold low-volume rows');
    if (m.other_row) parts.push('Some values are grouped into (other)');
    if (m.sampled) parts.push('Google sampled this report');
    if (result.fetched_at) parts.push('Fetched ' + new Date(result.fetched_at).toLocaleString());
    return node('p',parts.join(' · '),'analytics-caption');
  }
  function panel(host, label, wide=false) {
    const card = node('article',undefined,'panel analytics-card' + (wide ? ' analytics-wide' : ''));
    const head = node('h3',label);
    const content = node('div');
    content.append(empty('Loading from Google…'));
    card.append(head,content);
    host.append(card);
    return content;
  }
  function results(host, report, render, epoch, options={}) {
    return fetchReport(report, options.start, options.end, options.page).then(data => {
      if (epoch !== version || !host.isConnected) return;
      render(host,data);
    }).catch(error => {
      if (epoch !== version || !host.isConnected) return;
      host.replaceChildren(empty(error.message || 'Could not reach Google.'));
    });
  }
  function table(host, data, {max, paging=false, showSource=true}={}) {
    if (!data.rows.length) { host.replaceChildren(empty('Google returned no rows for this report.'), source(data)); return; }
    const box = node('div',undefined,'analytics-table-wrap');
    box.tabIndex = 0;
    box.setAttribute('role','region');
    box.setAttribute('aria-label','Report data');
    const t = node('table'), header = t.createTHead().insertRow();
    const cols = [...data.dimensions,...data.metrics];
    for (const [index,column] of cols.entries()) {
      const h = node('th',names[column] || column,index < data.dimensions.length ? '' : 'analytics-num');
      h.scope = 'col'; header.append(h);
    }
    const body = t.createTBody();
    for (const row of max ? data.rows.slice(0,max) : data.rows) {
      const tr = body.insertRow();
      for (const [index,column] of data.dimensions.entries()) tr.insertCell().textContent = fmtDimension(row.dimensions[index],column);
      for (const [index,column] of data.metrics.entries()) {
        const cell = tr.insertCell();
        cell.className = 'analytics-num';
        cell.textContent = displayMetric(row.metrics[index],column,data.metadata.currency);
      }
    }
    box.append(t);
    host.replaceChildren(box);
    if (paging && (data.has_more || page > 1)) {
      const nav = node('div',undefined,'analytics-pages');
      const prev = button('Previous',()=>{page--; renderTab();}), next = button('Next',()=>{page++; renderTab();});
      prev.disabled = page === 1; next.disabled = !data.has_more;
      nav.append(prev,node('span','Page '+page+(data.row_count != null ? ' · '+number.format(data.row_count)+' rows' : '')),next);
      host.append(nav);
    }
    if (showSource) host.append(source(data));
  }
  function cards(host, data, previous) {
    const line = data.rows[0];
    if (!line) { host.replaceChildren(empty('Google returned no totals for this view.'),source(data)); return; }
    const grid = node('div',undefined,'analytics-kpis');
    for (const [i,k] of data.metrics.entries()) {
      const value = metric(line.metrics[i]), baseline = metric(previous?.rows[0]?.metrics[i]);
      const tile = node('div',undefined,'analytics-kpi');
      tile.append(node('span',names[k]),node('strong',displayMetric(line.metrics[i],k,data.metadata.currency)));
      if (value !== null && baseline !== null) {
        const delta = percentages.has(k) ? (value-baseline)*100 : baseline ? (value-baseline)/baseline*100 : null;
        if (delta !== null) tile.append(node('small',(delta > 0 ? '+' : '') + number.format(delta) + (percentages.has(k) ? ' pp' : '%') + ' vs prior period'));
      }
      grid.append(tile);
    }
    host.replaceChildren(grid,source(data));
  }
  function geography(host, data) {
    const cities = data.report === 'cities';
    const display = v => v == null || v === '' || /^[\s(]*(not set|unknown)\)?$/i.test(String(v)) ? 'Not reported' : v;
    if (!data.rows.length) {host.replaceChildren(empty('Google returned no location data.'),source(data));return;}
    const rows = data.rows.slice(0,6);
    const maximum = Math.max(1,...rows.map(r=>metric(r.metrics[0]) ?? 0));
    const list = node('ol',undefined,'analytics-location-list');
    for (const row of rows) {
      const n = metric(row.metrics[0]);
      const item = node('li');
      const label = node('div',undefined,'analytics-location-label');
      label.append(node('b',display(row.dimensions[0])));
      if (cities) {
        const detail = [...new Set(row.dimensions.slice(1).map(display))].join(', ');
        label.append(node('small',detail));
      }
      const bar = node('span',undefined,'analytics-location-track');
      const fill = node('span');
      fill.style.width = Math.max(0, Math.min(100, (n ?? 0)/maximum*100))+'%';
      bar.setAttribute('aria-hidden','true');
      bar.append(fill);
      item.append(label,node('strong',displayMetric(n,'sessions')),bar);
      list.append(item);
    }
    const onward = button(cities?'See all cities':'See all countries',()=>{
      tab='Audience';selected=data.report;page=1;renderTab();
      get('analyticsTabs').querySelector('[aria-pressed=true]')?.focus();
    });
    host.replaceChildren(node('p','Ranked by sessions','analytics-caption'),list,onward,source(data));
  }
  function chart(host, data, metricKey) {
    const isMinute = data.report === 'live-minutes';
    const svgNS = 'http://www.w3.org/2000/svg';
    const svgEl = (tag, attrs={}) => {
      const el = document.createElementNS(svgNS, tag);
      for (const [key,val] of Object.entries(attrs)) el.setAttribute(key, val);
      return el;
    };
    if (!data.rows.length) { host.replaceChildren(empty('Google returned no activity for this period.'),source(data)); return; }
    const i = data.metrics.indexOf(metricKey);
    const byDate = new Map(data.rows.map(r => [fmtDimension(r.dimensions[0],data.dimensions[0]),metric(r.metrics[i])]));
    const timeline = isMinute ? Array.from({length:30},(_,j)=>String(29-j)) : Array.from(
      {length: Math.round((Date.parse(end)-Date.parse(start))/day)+1}, (_,j)=>onCalendar(start,j));
    const values = timeline.map(t=>byDate.get(t) ?? null);
    if (!values.some(v=>v!==null)) { host.replaceChildren(empty('Google returned no values for this metric.'),source(data)); return; }
    const w = 680, textX = 63, right = w-24, top = 18, bottom = 156;
    const minY = Math.min(0,...values.filter(v=>v!==null)), maxY = Math.max(0,...values.filter(v=>v!==null));
    const span = maxY-minY || 1;
    const x = idx => values.length === 1 ? (textX+right)/2 : textX+(right-textX)*idx/(values.length-1);
    const y = v => bottom-(bottom-top)*(v-minY)/span;
    const svg = svgEl('svg',{viewBox:'0 0 680 188',role:'img','aria-label': names[metricKey]+(isMinute?' by minute':' by day')});
    for (let tick=0; tick<=2;tick++) {
      const value = minY+span*tick/2, lineY = y(value);
      const line = svgEl('line',{x1:textX,x2:right,y1:lineY,y2:lineY,class:'analytics-gridline'});
      const label = svgEl('text',{x:textX-8,y:lineY+4,'text-anchor':'end'});
      label.textContent = displayMetric(value,metricKey,data.metadata.currency);
      svg.append(line,label);
    }
    for (const j of [...new Set([0,Math.floor((timeline.length-1)/2),timeline.length-1])]) {
      const label = svgEl('text',{x:x(j),y:182,'text-anchor':j===0?'start':j===timeline.length-1?'end':'middle'});
      label.textContent = isMinute ? (j===29?'Now':timeline[j]+' min ago') : timeline[j];
      svg.append(label);
    }
    let path = '', previousDrawn = false;
    values.forEach((v,j)=>{
      if (v === null) {previousDrawn = false; return;}
      path += (previousDrawn?' L':' M')+x(j)+' '+y(v);
      previousDrawn = true;
    });
    if (!isMinute) svg.append(svgEl('path',{d:path,class:'analytics-line'}));
    values.forEach((v,j)=>{
      if (v === null) return;
      const mark = isMinute ? svgEl('rect',{x:x(j)-4,y:y(v),width:8,height:Math.max(1,bottom-y(v)),class:'analytics-point'}) :
        svgEl('circle',{cx:x(j),cy:y(v),r: values.length > 95 ? 1.25 : 3,class:'analytics-point'});
      const title = svgEl('title');
      title.textContent = timeline[j]+(isMinute?' min ago':'')+': '+displayMetric(v,metricKey,data.metadata.currency);
      mark.append(title);svg.append(mark);
    });
    const content = node('div',undefined,'analytics-chart');
    const select = node('select');select.setAttribute('aria-label','Chart metric');
    for(const key of data.metrics) {const opt=node('option',names[key]);opt.value=key;opt.selected=key===metricKey;select.append(opt);}
    select.addEventListener('change',()=>chart(host,data,select.value));
    const details = node('details');
    details.append(node('summary',isMinute?'View minute data':'View daily data'));
    const grid = node('div');table(grid,data,{showSource:false});details.append(grid);
    if (data.metrics.length > 1) content.append(select);
    content.append(svg,details);
    host.replaceChildren(content,source(data));
  }
  function dropdown(host, options, current) {
    const field = node('label','Report','analytics-picker');
    const sel = node('select');sel.setAttribute('aria-label','Choose report');
    for (const [id,title] of options) {const o=node('option',title);o.value=id;o.selected=current===id;sel.append(o);}
    sel.addEventListener('change',()=>{selected=sel.value;page=1;renderTab();});
    field.append(sel);host.append(field);
  }
  function addLive(host, epoch, full) {
    const live = panel(host,'Active users · last 30 minutes',full);
    results(live,'live-total',cards,epoch);
    const minutes = panel(host,'Active users per minute',full);
    results(minutes,'live-minutes',(n,d)=>chart(n,d,'activeUsers'),epoch);
    if (full) {
      for (const [id,title] of [['live-countries','Top countries'],['live-pages','Active pages'],['live-events','Recent events']]) {
        results(panel(host,title),id,table,epoch);
      }
    }
  }
  function renderTab() {
    const epoch = ++version;
    clearInterval(visibleTimer);
    const host = get('analyticsDetail');
    host.replaceChildren();
    for (const b of get('analyticsTabs').children) b.setAttribute('aria-pressed',String(b.textContent===tab));
    get('analyticsScope').textContent = tab==='Realtime' ? 'Rolling 30 minutes · independent of date range' : start+' through '+end;
    if (tab === 'Realtime') {
      addLive(host,epoch,true);
      visibleTimer = setInterval(()=>{if (!document.hidden && get('view-admin-analytics').classList.contains('active')) renderTab();},60000);
      return;
    }
    if (tab === 'Overview') {
      const totals = panel(host,'Website performance',true);
      const days = Math.round((Date.parse(end)-Date.parse(start))/day)+1;
      const previous = fetchReport('overview',onCalendar(start,-days),onCalendar(start,-1)).catch(()=>null);
      results(totals,'overview',(n,d)=>{
        cards(n,d,null);
        previous.then(p=>{if(epoch===version && p) cards(n,d,p);});
      },epoch);
      results(panel(host,'Daily traffic',true),'trend',(n,d)=>chart(n,d,'activeUsers'),epoch);
      results(panel(host,'Top countries'),'countries',geography,epoch);
      results(panel(host,'Top cities'),'cities',geography,epoch);
      host.append(node('p','Locations are approximate. Google can omit or group some locations.','analytics-caption analytics-wide'));
      results(panel(host,'New users by first channel'),'first-channels',(n,d)=>table(n,d,{max:5}),epoch);
      results(panel(host,'Sessions by channel'),'channels',(n,d)=>table(n,d,{max:5}),epoch);
      addLive(host,epoch,false);
      return;
    }
    const options = tabs[tab];
    if (!options.some(([id])=>id===selected)) selected=options[0][0];
    if (tab === 'Google Search') {
      results(panel(host,'Google organic search',true),'search-total',cards,epoch);
      results(panel(host,'Search performance by day',true),'search-daily',(n,d)=>chart(n,d,'clicks'),epoch);
      host.append(node('p','Search Console reports Google Search, not all organic traffic. Recent days and some low-volume queries can be missing.','analytics-caption analytics-wide'));
    }
    dropdown(host,options,selected);
    if (selected === 'retention-cohorts') host.append(node('p','Up to four first-visit days, seven days apart. Each cohort has a full seven-day observation window within the selected period.','analytics-caption analytics-wide'));
    if (selected === 'leads') host.append(node('p','Standard lead lifecycle events only. Custom key events are listed under Engagement.','analytics-caption analytics-wide'));
    if (selected === 'non-google-campaigns') host.append(node('p','Manually tagged campaigns, including any manually tagged Google traffic.','analytics-caption analytics-wide'));
    const content = panel(host,options.find(([id])=>id===selected)[1],true);
    results(content,selected,(n,d)=>{
      if (selected === 'revenue') cards(n,d);
      else if (selected === 'shopping') chart(n,d,'ecommercePurchases');
      else table(n,d,{paging:true});
    },epoch,{page});
  }
  function applyDates() {
    const a = get('analyticsStart'), b = get('analyticsEnd');
    b.setCustomValidity('');
    if (!a.value || !b.value || a.value > b.value || Date.parse(b.value)-Date.parse(a.value) >= 366*day) {
      b.setCustomValidity('Choose a date range of 1–366 days.');b.reportValidity();return;
    }
    start = a.value;end = b.value;page = 1;
    renderTab();
  }
  window.loadWebsiteAnalytics = () => {
    if (!get('analyticsTabs')) return;
    if (initialized) {renderTab();return;}
    initialized = true;
    for (const name of Object.keys(tabs)) get('analyticsTabs').append(button(name,()=>{
      if (tab===name) return;
      tab=name;page=1;selected='';renderTab();
    }));
    get('analyticsRange').addEventListener('submit',event=>{event.preventDefault();applyDates();});
    get('analyticsPeriod').addEventListener('change',event=>{
      if (ranges.has(event.target.value)) {preset(Number(event.target.value));applyDates();}
    });
    for (const id of ['analyticsStart','analyticsEnd']) get(id).addEventListener('change',()=>{
      get('analyticsPeriod').value='custom';get('analyticsEnd').setCustomValidity('');
    });
    get('analyticsRefresh').addEventListener('click',renderTab);
    preset(28);applyDates();
  };
})();
