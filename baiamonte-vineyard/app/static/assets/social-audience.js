function socialCaptionKey(row){return String(row.message||row.caption||'').normalize('NFKD').replace(/[^a-z0-9]+/gi,'').toLowerCase().slice(0,120)}
function socialInstagramImage(row){const id=String(row.id||'').trim();return id?`api/v1/social/media/instagram/${encodeURIComponent(id)}`:''}
function socialPost(row, network, fallbackImage = '') {
  const facebook = network === 'Facebook';
  const cachedImage = row.full_picture || row.media_url || row.thumbnail_url;
  const image = (facebook ? fallbackImage : socialInstagramImage(row)) || cachedImage;
  const caption = row.message || row.caption || 'Media post', when = row.created_time || row.timestamp;
  const counts = facebook
    ? [['Reactions', row.reactions?.summary?.total_count], ['Comments', row.comments?.summary?.total_count]]
    : [['Likes', row.like_count], ['Comments', row.comments_count]];
  const engagement = counts.map(([label, count]) => {
    const value = Number.isFinite(count) ? fmt(count) : '—';
    const title = Number.isFinite(count) ? '' : ' title="Count unavailable"';
    return `<span${title}>${label} <strong>${esc(value)}</strong></span>`;
  }).join('');
  return `<a class="social-post${image ? '' : ' social-post-text'}" href="${esc(row.permalink_url || row.permalink || '#')}" target="_blank" rel="noopener">
    ${image ? `<img src="${esc(image)}" alt="${esc(network)} post" loading="lazy" onerror="this.onerror=null;this.src='assets/baiamonte-logo.png'">` : ''}
    <span><b>${esc(String(caption).slice(0,180))}</b><small>${when ? new Date(when).toLocaleDateString() : ''}</small>
      <span class="social-post-engagement">${engagement}</span>
    </span>
  </a>`;
}

function socialPeople(rows, emptyText, describe=()=> 'Review public profile ↗') {
  return rows.length
    ? rows.map(row => `<a href="${esc(row.profile_url || `https://www.instagram.com/${encodeURIComponent(row.username)}/`)}" target="_blank" rel="noopener"><b>@${esc(row.username)}</b><span>${esc(describe(row))}</span></a>`).join('')
    : `<p>${esc(emptyText)}</p>`;
}

async function socialFormWithRetry(path, data, attempts = 4) {
  let lastError;
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try { return await formApi(path, data); }
    catch (error) {
      lastError = error;
      if (attempt < attempts - 1) await new Promise(resolve => setTimeout(resolve, 500 * (attempt + 1)));
    }
  }
  if (String(lastError?.message || '').toLowerCase().includes('load failed')) {
    throw new Error('The connection dropped during import after automatic retries. Reopen Social and try the same file again.');
  }
  throw lastError;
}

function socialSigned(value, suffix = '') {
  const number = Number(value || 0);
  return `${number > 0 ? '+' : ''}${fmt(number)}${suffix}`;
}

function socialAuditMetric(label, value, note, tone = '') {
  return `<article class="${tone}"><span>${esc(label)}</span><strong>${esc(String(value))}</strong><small>${esc(note)}</small></article>`;
}

function renderFacebookInsights(facebook) {
  const insight = facebook.insights || {};
  const labels = {
    page_media_view: 'Content views',
    page_total_media_view_unique: 'Unique content viewers',
    page_post_engagements: 'Post engagements',
    page_views_total: 'Page visits'
  };
  const metrics = Object.entries(insight.metrics || {})
    .filter(([key, value]) => Object.hasOwn(labels, key) && Number.isFinite(value));
  const likes = facebook.account?.fan_count;
  const minimum = Number.isFinite(likes) && likes < 100
    ? ` Meta lists a 100-like minimum for Page Insights. This Page has ${fmt(likes)}.`
    : '';
  $('facebookInsights').innerHTML = metrics.length
    ? `<div class="social-audit-metrics">${metrics.map(([key, value]) => socialAuditMetric(labels[key], fmt(value), `Last ${insight.period_days || 28} days · Meta`)).join('')}</div>`
    : `<p class="safety-note">Meta has returned no Page Insights.${esc(minimum)}</p>`;
}

function renderSocialAudit(data) {
  const audience = data.audience || {}, relationship = data.relationships || {}, rel = relationship.summary || {};
  const summary = audience.summary || {}, coverage = audience.coverage || {}, stats = data.stats || {};
  const facebook = stats.facebook || {}, instagram = stats.instagram || {}, imports = relationship.imports || [];
  const currentInstagram = (audience.accounts || []).find(row => row.platform === 'instagram') || {};
  const page = data.facebook?.account || {};
  const facebookSnapshot = (audience.accounts || []).find(row => row.platform === 'facebook');
  const pageFollowers = page.followers_count ?? facebookSnapshot?.followers_count;
  const pageLikes = page.fan_count == null ? 'Page likes unavailable' : `${fmt(page.fan_count)} Page likes`;
  const cache = data.cache || {}, latestImport = imports[0] || {};
  const apiCapturedAt = currentInstagram.captured_at ? new Date(currentInstagram.captured_at).getTime() : 0;
  const importedAt = latestImport.imported_at ? new Date(latestImport.imported_at).getTime() : 0;
  const preferImport = importedAt > apiCapturedAt || Boolean(cache.stale);
  const currentFollowers = preferImport ? latestImport.followers_count ?? rel.followers ?? currentInstagram.followers_count ?? 0 : currentInstagram.followers_count ?? data.instagram?.account?.followers_count ?? rel.followers ?? 0;
  const currentFollowing = preferImport ? latestImport.following_count ?? rel.following ?? currentInstagram.following_count ?? 0 : currentInstagram.following_count ?? data.instagram?.account?.follows_count ?? rel.following ?? 0;
  const namedCoverage = rel.followers == null ? 'no complete named export' : `${fmt(rel.followers)} named in latest valid export${preferImport ? ' · newest trusted source' : ''}`;
  const facebookLimited = data.facebook?.engagement_limited === true;
  const engagements = Number(facebook.total_engagements ?? facebook.shares ?? 0) + Number(instagram.total_engagements || 0);
  const posts30 = Number(facebook.posts_30d || 0) + Number(instagram.posts_30d || 0);
  $('socialAuditMetrics').innerHTML = [
    socialAuditMetric('Instagram followers', fmt(currentFollowers), namedCoverage, Number(summary.net_change_30d || 0) < 0 ? 'loss' : 'gain'),
    socialAuditMetric('Facebook Page followers', pageFollowers == null ? '—' : fmt(pageFollowers), pageLikes),
    socialAuditMetric('Following', fmt(currentFollowing), `${fmt(rel.following || 0)} named in latest valid export`),
    socialAuditMetric('Follow-back rate', rel.follow_back_rate == null ? '—' : `${fmt(rel.follow_back_rate)}%`, `${fmt(rel.not_following_back || 0)} do not follow back`, rel.follow_back_rate != null && Number(rel.follow_back_rate) < 50 ? 'attention' : ''),
    socialAuditMetric('Net audience · 30d', socialSigned(summary.net_change_30d || 0), `+${fmt(summary.net_follows_30d || 0)} gained · −${fmt(summary.net_unfollows_30d || 0)} lost`, Number(summary.net_change_30d || 0) < 0 ? 'loss' : 'gain'),
    socialAuditMetric('Named changes', `${fmt(rel.new_followers || 0)} / ${fmt(rel.recent_unfollowers || 0)}`, 'new followers / unfollowers · latest comparison'),
    socialAuditMetric('Publishing · 30d', fmt(stats.published_30d || 0), `${fmt(stats.failed_30d || 0)} failed attempts`, Number(stats.failed_30d || 0) > 0 ? 'attention' : ''),
    socialAuditMetric('Recent post activity', fmt(posts30), facebookLimited
      ? `${fmt(engagements)} in cache · Facebook reactions and comments unavailable`
      : `${fmt(engagements)} reactions, comments and shares in cache`),
    socialAuditMetric('Audit evidence', fmt(Number(coverage.snapshot_count || 0) + Number(rel.import_count || 0)), `${fmt(coverage.snapshot_count || 0)} API snapshots · ${fmt(rel.import_count || 0)} official imports`)
  ].join('');
  const fbInsights = data.facebook?.insights || {}, igInsights = data.instagram?.insights || {};
  const trends = audience.trends || [], trendNode = $('socialAuditTrends');
  renderFacebookInsights(data.facebook || {});
  const insightRows = Object.entries(igInsights.metrics || {}).map(([metric, value]) => ({platform: 'Instagram', metric, value}));
  trendNode.classList.toggle('empty', !trends.length && !insightRows.length);
  trendNode.innerHTML = (trends.length || insightRows.length)
    ? `${trends.length ? `<h4>90-day account movement</h4>${trends.map(row => `<div><span><b>${esc(row.platform)}</b><small>${fmt(row.samples_90d || 0)} measurements</small></span><strong class="${Number(row.change_90d || 0) < 0 ? 'loss' : 'gain'}">${socialSigned(row.change_90d || 0)}</strong><small>${row.growth_percent_90d == null ? 'baseline building' : socialSigned(row.growth_percent_90d, '%')}</small></div>`).join('')}` : ''}${insightRows.length ? `<h4 class="social-insights-heading">Instagram insights · 30d</h4>${insightRows.map(row => `<div><span><b>${esc(row.metric.split('_').join(' '))}</b><small>${esc(row.platform)}</small></span><strong>${fmt(row.value)}</strong><small>automatic</small></div>`).join('')}` : ''}`
    : 'Growth history will appear after snapshots accumulate.';
  const fresh = cache.last_checked_at ? timeLabel(cache.last_checked_at) : 'not checked';
  const latestImportLabel = imports[0]?.imported_at ? timeLabel(imports[0].imported_at) : 'not imported';
  const health = $('socialAuditHealth');
  health.classList.remove('empty');
  health.innerHTML = `<h4>Audit source health</h4><div><span>Meta aggregate refresh</span><b class="${cache.stale ? 'attention' : 'good'}">${esc(cache.stale ? `stale · ${fresh}` : fresh)}</b></div>${cache.refresh_error?`<div><span>Live refresh error</span><b class="attention">${esc(cache.refresh_error)}</b></div>`:''}<div><span>Named relationship export</span><b>${esc(latestImportLabel)}</b></div><div><span>Export cadence</span><b class="${relationship.export_due ? 'attention' : 'good'}">${relationship.export_due ? 'due now' : 'current'}</b></div><div><span>Facebook insights</span><b class="${fbInsights.available ? 'good' : ''}">${fbInsights.available ? 'automatic' : 'No data from Meta'}</b></div><div><span>Instagram insights</span><b class="${igInsights.available ? 'good' : ''}">${igInsights.available ? 'automatic' : 'optional / unavailable'}</b></div>`;
  const status = [];
  if (cache.stale && cache.refresh_error) status.push('Meta refresh incomplete');
  if (relationship.export_due) status.push('official export due');
  if (Number(stats.failed_30d || 0)) status.push(`${fmt(stats.failed_30d)} publish failure${Number(stats.failed_30d) === 1 ? '' : 's'}`);
  $('socialAuditStatus').textContent = status.length ? status.join(' · ') : 'Audit sources current';
  $('socialFollowersSummary').textContent = imports.length
    ? `${fmt(rel.followers || 0)} followers · ${fmt(rel.mutual || 0)} mutual · ${fmt(rel.not_following_back || 0)} not following back`
    : 'Snapshots, change history, named comparisons and official imports';
}

function renderSocialAudience(data) {
  const audience = data.audience || {}, summary = audience.summary || {}, relationships = data.relationships || {};
  const accounts = audience.accounts || [], events = audience.events || [], imports = relationships.imports || [];
  const accountNode = $('socialAudienceAccounts'), historyNode = $('socialAudienceHistory');
  renderSocialAudit(data);
  $('socialAudienceStatus').textContent = accounts.length ? `${accounts.length} account${accounts.length === 1 ? '' : 's'} stored · 90-day history` : 'Waiting for first live snapshot';
  accountNode.classList.toggle('empty', !accounts.length);
  accountNode.innerHTML = accounts.length ? accounts.map(row => `<article><span>${esc(row.platform)}</span><strong>${fmt(row.followers_count || 0)}</strong><small>followers · ${row.following_count == null ? 'following not supplied' : fmt(row.following_count) + ' following'}<br>Captured ${timeLabel(row.captured_at)}</small></article>`).join('') : 'No audience snapshots yet.';
  historyNode.classList.toggle('empty', !events.length);
  historyNode.innerHTML = `<div class="social-change-totals"><span><b>+${fmt(summary.net_follows_30d || 0)}</b><small>net gains · 30d</small></span><span><b>−${fmt(summary.net_unfollows_30d || 0)}</b><small>net losses · 30d</small></span><span><b>${socialSigned(summary.net_change_30d || 0)}</b><small>net change · 30d</small></span></div><div class="social-change-list">${events.length ? events.slice(0, 12).map(row => `<div class="${row.event_type === 'net_follow' ? 'gain' : 'loss'}"><b>${row.event_type === 'net_follow' ? '+' : '−'}${fmt(row.audience_change)}</b><span>${esc(row.platform)} · ${fmt(row.previous_count)} → ${fmt(row.current_count)}</span><time>${timeLabel(row.detected_at)}</time></div>`).join('') : '<p>No count change has been detected yet.</p>'}</div>`;
  $('socialAudienceNote').textContent = audience.identity_note || 'Meta provides aggregate audience totals; individual identities require an official account export.';
  const cadence = $('socialExportCadence'), due = Boolean(relationships.export_due);
  const next = relationships.next_export_due_at ? new Date(relationships.next_export_due_at).toLocaleDateString() : null;
  cadence.className = `social-export-cadence ${due ? 'due' : 'current'}`;
  cadence.innerHTML = `<div><b>${due ? 'Official export due' : 'Automatic 10-day check is current'}</b><span>${due ? 'Request the Followers and following JSON export in Meta Accounts Center. Once selected below, import and comparison are automatic.' : `Next official export due ${esc(next || 'in 10 days')}. Aggregate follower totals continue updating automatically.`}</span></div><a href="https://accountscenter.instagram.com/info_and_permissions/dyi/" target="_blank" rel="noopener">Open Accounts Center ↗</a>`;
  const quarantined = relationships.quarantined_imports || [];
  $('socialRelationshipSummary').classList.toggle('empty', !imports.length && !quarantined.length);
  $('socialRelationshipSummary').innerHTML = `${imports.length ? `<b>Latest valid import: ${fmt(imports[0].followers_count)} followers · ${fmt(imports[0].following_count)} following</b><span>${new Date(imports[0].imported_at).toLocaleString()} · ${esc(imports[0].source_filename || 'Meta export')}${imports.length > 1 ? ` · compared with ${new Date(imports[1].imported_at).toLocaleDateString()}` : ''}</span>` : '<b>No valid relationship export has been imported.</b>'}${quarantined.length ? `<span class="attention">Ignored incomplete export: ${fmt(quarantined[0].followers_count)} followers · ${esc(quarantined[0].validation_note || 'select All time when exporting from Meta')}</span>` : ''}`;
  $('socialRecentFollowers').innerHTML = socialPeople(relationships.recent_followers || [], 'Import two exports to identify new followers.');
  $('socialRecentUnfollowers').innerHTML = socialPeople(relationships.recent_unfollowers || [], 'Import two exports to identify changes.');
  const history = relationships.all_time_unfollowers || [];
  const start = relationships.unfollowers_history_started_at;
  const historyPanel = $('socialAllTimeUnfollowersPanel');
  historyPanel.hidden = Number(relationships.summary?.import_count || 0) < 2;
  $('socialAllTimeUnfollowersCount').textContent = `(${fmt(history.length)})`;
  $('socialUnfollowersCoverage').textContent = start
    ? `Observed between saved exports since ${new Date(start).toLocaleDateString()}`
    : 'Observed between saved exports';
  $('socialAllTimeUnfollowers').innerHTML = socialPeople(history, 'No unfollowers found in the saved exports.', row => {
    const date = new Date(row.last_detected_at).toLocaleDateString();
    return `Absent in export ${date}${row.follows_now ? ' · follows again' : ''}`;
  });
  $('socialNotFollowingBack').innerHTML = socialPeople(relationships.not_following_back || [], 'Everyone in the import follows you back.');
  $('socialNotFollowedBack').innerHTML = socialPeople(relationships.not_followed_back || [], 'You follow everyone in the import.');
}

function bindSocialAudience() {
  const importer = $('socialAudienceImport');
  if (!importer) return;
  importer.onsubmit = async event => {
    event.preventDefault();
    const button = event.submitter, data = new FormData(importer), file = data.get('file');
    if (!file?.size) return toast('Choose a Meta Instagram export');
    button.disabled = true; button.textContent = 'Importing…';
    try {
      let result;
      if (file.size <= 512 * 1024) {
        result = await formApi('api/v1/social/audience-import', data);
      } else {
        const chunkSize = 700 * 1024, totalChunks = Math.ceil(file.size / chunkSize);
        const uploadId = globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;
        let completed = 0;
        const uploadPart = async index => {
          const offset = index * chunkSize, chunk = file.slice(offset, Math.min(file.size, offset + chunkSize));
          const piece = new FormData();
          piece.set('upload_id', uploadId); piece.set('filename', file.name);
          piece.set('chunk_index', String(index)); piece.set('total_chunks', String(totalChunks));
          piece.set('offset', String(offset)); piece.set('total_size', String(file.size));
          piece.set('file', chunk, `${file.name}.part-${index}`);
          let lastError;
          for (let attempt = 0; attempt < 3; attempt += 1) {
            try {
              await socialFormWithRetry('api/v1/social/audience-import-part', piece, 2);
              completed += 1;
              button.textContent = `Uploading… ${Math.round((completed / totalChunks) * 100)}%`;
              return;
            } catch (error) {
              lastError = error;
              if (attempt < 2) await new Promise(resolve => setTimeout(resolve, 400 * (attempt + 1)));
            }
          }
          throw lastError;
        };
        let nextIndex = 0;
        const worker = async () => { while (nextIndex < totalChunks) await uploadPart(nextIndex++); };
        await Promise.all(Array.from({length: Math.min(3, totalChunks)}, worker));
        button.textContent = 'Processing relationships…';
        const finalize = new FormData();
        finalize.set('upload_id', uploadId); finalize.set('filename', file.name);
        finalize.set('total_chunks', String(totalChunks)); finalize.set('total_size', String(file.size));
        result = await socialFormWithRetry('api/v1/social/audience-import-finalize', finalize);
      }
      state.social.relationships = result.relationships;
      await loadSocial(false, true);
      importer.reset();
      toast(`Imported ${result.followers} followers and ${result.following} following`);
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false; button.textContent = 'Import followers & following';
    }
  };
}
