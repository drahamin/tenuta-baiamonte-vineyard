## 1.11.211

- Show the latest saved Water inspection photo on the TV cistern tile when it is newer than the camera proxy image. Preserve the photo timestamp.

## 1.11.210

- Distinguish a detected but uncalibrated waterline from a visibility problem. Try the next capture source when the camera repeats the saved cistern frame, and reject a clearly out-of-date camera timestamp before updating the dashboard snapshot or water level.

## 1.11.209

- Use confirmed parking crops from different capture periods and viewpoints when matching repeat sightings. Keep the existing identity confirmation rules.

## 1.11.208

- Use Home Assistant Core uptime to keep restored phone locations from confirming presence or satisfying a phone refresh. Show an unconfirmed location as last known and prioritize confirmed estate presence on the People card.

## 1.11.207

- Keep phone update status visible during People refreshes, honor the 15-minute cooldown, and use a fresh linked phone fix when the selected location source is stale.

## 1.11.206

- Show the original camera frame alongside the selected vehicle crop and strengthen duplicate detection and review checks.

## 1.11.205

- Add Admin Analytics with live, read-only Google Analytics and Search Console reports.
- Put top countries and cities on the overview and add country, region and city detail under Audience.

## 1.11.204

- Request an on-demand location fix from a verified linked phone in Admin People.

## 1.11.203

- Show linked private places in Admin People with a last-known label for older GPS fixes.

## 1.11.202

- Check a linked phone’s estate presence from a recent gate review, requesting a fresh fix only when needed.
- Accept Wi-Fi evidence from linked phone SSID sensors when they report an exact configured estate network.
- Load Admin People separately from Payroll and show observed GPS time at tracked sites.
- Load the person map on demand with street and satellite layers, a built-in marker, and an exact pin link.

## 1.11.201

- Confirm on-site presence from fresh, accurate GPS fixes that fit inside the configured estate boundary.

## 1.11.200

- Use a configured gate exit and quiet period to show likely departures, with fresh linked Wi-Fi phone evidence shown separately.

## 1.11.199

- Confirm gate visits independently of the known-vehicle roster and show linked camera times on Today.

## 1.11.198

- Use independently confirmed parking crops from the active gate visit to recognize repeat sightings without reopening review.

## 1.11.197

- Use reviewed gate identifications to corroborate parking matches, preserve confirmed passing times, and collapse exact duplicate gate crossings in Security.

## 1.11.196

- Keep the weather forecast, seasonal guidance, and next decision readable on the TV Today page.
- Restore the TV station fields and support a local GW2000 read for missing readings.

## 1.11.195

- Fit the newest complete lab sample cards on the TV Intelligence page and show how many fit.

## 1.11.194

- Show Facebook reactions and comments and Instagram likes and comments on each post. Show Facebook Page Insights when Meta supplies them.

## 1.11.193

- Keep the Admin Email close button visible while a message scrolls, use native dialog dismissal, and ignore message responses after dismissal.

## 1.11.192

- Show Instagram unfollowers across saved exports and expose Facebook Page followers and likes in Social.

## 1.11.191

- Load Facebook posts with the existing Page permissions when Meta restricts reaction and comment counts.

## 1.11.190

- Check new gate recordings independently of the estate-wide camera refresh and use the matched recording time for crossings.
- Show confirmed parking times in presence with their source and count gate crossings separately.

## 1.11.189

- Put the kiosk name, device ID and LAN address inside the shared TV header.

## 1.11.188

- Give Atlas operational blocks a distinct purple layer, recorded variety and vine count, and one clickable map key entry per block.

## 1.11.187

- Show owner-approved working vine boundaries as separate older-vine and pending-registration layers. Preserve official register geometry and acreage.

## 1.11.186

- Prefer the INGV thermal camera on the TV Etna page after local sunset, with visible-light cameras during daylight.

## 1.11.185

- Add a separate Atlas Imagery Review layer backed by an optional private snapshot. Leave official footprints and acreage unchanged.

## 1.11.184

- Keep Atlas lines visible over the base map, give property boundaries and vine footprints separate visible controls, and add an expanded map view.

## 1.11.183

- Keep cadastral boundaries separate from verified registered vine footprints and new vines pending registration. Show coverage for sheet 83 parcels 76, 77, 78, and 93 without guessing missing locations.
- Display Grenache as Alicante in the register without changing the source records.

## 1.11.182

- Compact the Today presence card and use its full width for earlier sightings when nobody is currently reported on site.

## 1.11.181

- Give each known vehicle a separate reference pool ordered by the latest human review. Ignore duplicated and conflicting parking crops when learning from reviews.

## 1.11.180

- Process timestamped gate event images after short camera alerts end and restrict higher-resolution replacements to the same camera and event time.
- Use confirmed Giancarlo vehicle sightings for the blue calendar dot and identify the evidence in its accessible label.

## 1.11.179

- Show calendar presence for confirmed on-estate parking linked to an active known vehicle. Keep the named presence marker tied to person sightings.

## 1.11.178

- Resume the last TV page and rotation setting after a reload. Retry temporary display-data failures and prevent repeated reloads for the same release mismatch.

## 1.11.177

- Remove retired Full Alarm controls from the managed Vineyard Overview dashboard.

## 1.11.176

- Retire the secondary webserver ERP sync and its Admin controls. Vineyard releases install independently through Home Assistant.
- Share Home Assistant snapshots across weather consumers, reuse unchanged TV camera images, and honor retry delays during scheduled recovery.

## 1.11.175

- Show the latest valid TV weather reading per sensor and flag missing or older readings. Keep prior-day rain out of today’s total.

## 1.11.174

- Show the latest vineyard screening and its weather timestamp on the TV. Flag expired data and keep recorded plans visible.

## 1.11.173

- Load TV maps on first use, retain one briefly on Pi kiosks, and reuse chart buffers and unchanged vineyard thumbnail markup.

## 1.11.172

- Show saved Eufy Familiar Faces matches and their count above the remaining HomeBase roster entries in Admin Security.

## 1.11.171

- Add Admin Security controls for linking Eufy Familiar Faces entries to existing Home Assistant people.
- Refresh the protected roster and keep saved relationships through temporary provider outages and roster label changes.

## 1.11.170

- Record retained, Eufy-classified person events in Security using the provider time and recording ID.
- Persist named edge sightings only when a name timestamp matches the same camera's recognition event.

## 1.11.169

- Replace the TV Work plan lists with a monthly calendar, category colors, timed-overlap markers, and an upcoming month preview.
- Show day-level on-estate presence and named Giancarlo sightings through the private kiosk feed.

## 1.11.168

- Show recent laboratory samples across report dates in TV Intelligence, with the sample date on every card.
- Keep open alerts first and fill spare panel space with muted recently resolved alerts.

## 1.11.167

- Match the approved communications kiosk layout with distinct channel icons, legible review and alert rows, and a compact counter strip in the existing Baiamonte theme.

## 1.11.166

- Put review first on the communications kiosk and show compact channel status, stored intake and processing alerts without exposing message contents.

## 1.11.165

- Compare more reviewed parking crops and confirm parked repeats when visual scoring and the reference comparison independently agree.
- Group repeated parking suggestions by camera and known vehicle in Admin Security while keeping individual sightings reviewable.
- Check retained gate events alongside live events and show gate times and the first-to-last sighting span on Today and TV.

- Patched the bridge’s transitive WebSocket dependency to satisfy the release security audit.

## 1.11.164

- Show the TV estate presence card on the authenticated GUI Today page.
- Include recent Garage and BBQ Eufy person activity with or without a familiar-person name, and suppress dismissed signals.

## 1.11.163

- Include linked Eufy person events and show distinct daily sightings beside each TV presence portrait.
- Serve Today presence through the existing private kiosk VPN relay.

## 1.11.162

- Add a compact estate presence panel to the internal TV Today page, with profile photos, vehicle evidence and earlier sightings.
- Resolve stable parked-car repeats from individually reviewed crops and use verified gate arrivals as corroboration.
- Keep weak scheduled stills out of the Security review queue.
- Keep Today panels within the visible area when the alert and presence panels are shown together.

## 1.11.161

- Show consistent vehicle descriptions in both Security review pickers.
- Keep generic and grouped sightings out of the known-vehicle registry.

## 1.11.160

- Compare new parking sightings against human-confirmed vehicle crops from the same camera.
- Keep uncertain vehicles unidentified and preserve the priority of readable plates.

## 1.11.159

- Serve the last good TV data while one background refresh runs and display the snapshot timestamp.
- Use tiny, indexed enology retention batches after prediction commits.
- Keep live camera scans independent of HomeBase index requests and back off local index timeouts.
- Load Network and Remote ERP browser scripts when opened.

## 1.11.158

- Show Security review validation inline and allow explicit vehicle-only confirmation for disputed plate evidence.
- Reuse registered vehicles when plates or unique staff and appearance records match.
- Keep confirmed and rejected reviews out of the default list, with filters for each status.

## 1.11.157

- Deliver all TV layout styles with the page to prevent partially styled kiosk screens after a restart.
- Correct the Estate default stylesheet path in the static template.

## 1.11.156

- Show the other detected vehicles in the same Security review with independent staff and known-vehicle assignments.

## 1.11.155

- Preserve genuine zero confidence in the sightings API and use the stored provider-availability marker to distinguish absent scores. Keep native metadata provenance out of ordinary UI payloads.

## 1.11.154

- Import native Eufy named-event metadata even when no vehicle-analysis cameras are configured.
- Display absent provider confidence as unavailable; preserve real numeric confidence values.

## 1.11.153

- Import named people from authenticated Eufy event metadata into Admin Security, independently of frame downloads and external image analysis.
- Require an exact, unambiguous current-camera match and a dated recording. Deduplicate by event and person, preserve the provider time, and leave identity unlinked when a HA profile cannot be matched uniquely.
- Keep provider recognition separate from manual review and avoid inventing recognition confidence.

## 1.11.152

- Rotate enabled access cameras by Security scan attempt and prioritize retained gate evidence.
- Allow the HomeBase event index to finish and report archive coverage in scheduled results.
- Keep untimed gate snapshots from creating directional crossings.

## 1.11.151

- Show gate entry and exit sightings separately in Admin Security.
- Bring confirmed, plate-matched gate arrivals into parking reviews with their retained evidence.

## 1.11.150

- Inspect parking vehicles individually and retain each car crop for review.
- Prioritize readable plates and require confirmation for appearance-only matches.
- Select an existing known vehicle directly when reviewing a sighting.

## 1.11.149

- Keep the Today greeting and dashboard on the TV theme background. Weather animation stays on the Weather page.

## 1.11.148

- Show a review of the last recorded readings in occupied cellar vessels, with guard warnings first.
- Give Today weather values and labels visible borders and spacing across TV sizes.

## 1.11.147

- Improve the Mount Etna TV layout with a wider camera, larger activity status, and recent INGV earthquakes. Distinguish the current aviation code from archived ash advisories.

## 1.11.146

- Defer automatic camera captures to Security while its full-inventory snapshot maintenance worker is running; retain cache reads and the legacy capture fallback.

## 1.11.145

- Fit all 15 display tabs at 1080p by giving wider labels more room.

## 1.11.144

- Add the Spaces camera page with Cistern Internal featured alongside Solar Room and Generator Room.

## 1.11.143

- Let TV administrators set one to six camera slots per page and choose the larger view when three cameras are shown. Six-camera pages retain the equal-sized grid.

## 1.11.142

- Split the Baiamonte Main camera group into Inside and Buildings.
- Add a configurable fourth TV camera page and honor saved camera groups in both TV page sets.

## 1.11.141

- Move Production capability below the tank cards in Cellar.

## 1.11.140

- Correct the MariaDB migration grammar for the separate Palmento vessel records discovered during the 1.11.139 live rollout; no cellar data was changed by the failed migration attempt.

## 1.11.139

- Record the three Grecanico demijohns as separate 95%-full physical vessels at Baiamonte Palmento instead of one 275 L aggregate.
- Add multi-vessel wine-lot placements so TV and Vineyard records use each vessel's own volume and readings without copying the whole lot into every container.
- Reconcile the Palmento's separate 300 L Grenache 2025 tank and the 200 L Nerello 2026 tail held in a separate 300 L tank.

## 1.11.138

- Report provider failures, keep diagnostic and communications details out of TV feeds, and time display payload generation.
- Align battery runtime across displays and distinguish stale cistern and incomplete disease evidence.

## 1.11.137

- Show the upper/main lens on dual-doorbell TV tiles instead of the two-image composite.
- Keep the full source image and capture-time evidence unchanged; derive the selected display view only when requested.

## 1.11.136

- Show battery charge, measured power and estimated discharge runtime on TV Today.
- Show each sample from the newest laboratory date and make disease-pressure gauges and data freshness readable.

## 1.11.135

- Fit the full Harvest projection card on 720p TV displays.

## 1.11.134

- Scale text and labels throughout the wide TV rotation, give Intelligence a larger lower row, and keep long Cellar, Etna and Communications lists within their cards.

## 1.11.133

- Scale Today text on wide TVs, use two rows at 4K, and keep the decision text readable when space is tight.

## 1.11.132

- Make all three TV camera pages use the height available between the page heading and bottom navigation.

## 1.11.131

- Give TV weather advisories enough room to display their full instructions above the radar.

## 1.11.130

- Fit both views of dual-doorbell snapshots inside the TV tile instead of cropping their portrait composite.
- Show stable, recently received event previews on TV when dated evidence is over a day old, with capture time unknown; retain verified images for evidence.
- Stop old cache-file rewrites from renewing an image's cache lifetime.
- Give Vineyard visual-watch its full bounded HA capture budget and read directly from HA after capture.

## 1.11.129

- Preserve loaded TV camera images across metadata refreshes and camera reordering.
- Load missing or changed tiles without a page-wide five-minute block.
- Resume sequential still-image requests after rotation so slow cameras cannot starve later tiles.
- Release removed image blobs. Automatic live playback remains disabled.

## 1.11.128

- Shorten the single-row TV page buttons and return the saved space to the display content.

## 1.11.127

- Adopt newer verified saved snapshots before serving a TV worker's older memory frame.
- Bound memory caching to one minute and retry missing capture metadata without inventing timestamps.
- Request one staggered camera still when its evidence is over 24 hours old or undated, with hourly failure backoff and active-stream protection.
- Preserve prior verified images on camera or metadata failures; TV page visits never start live playback.

## 1.11.126

- Use one full-width, lower-height page selector on large landscape TVs; keep navigation and smaller layouts unchanged.

## 1.11.125

- Correct Backyard/Back Driveway Mid and front-gate location bindings across camera dashboards and shared camera names.
- Preserve source capture times when serving snapshots; an HTTP 200 or recent file write does not establish fresh imagery for TV or recognition.
- Keep memory-cache image/time pairs together and show unknown/future capture times as retained evidence.

## 1.11.124

- Connect Garage camera cards in the estate overview, iPad and legacy Home Assistant dashboards to the restored Garage feed.

## 1.11.123

- Assign the verified Garage C31 feed to Main cameras, reusing the duplicate East 360 slot when needed.

## 1.11.122

- Apply the legacy solar dashboard update using the shared Home Assistant authentication path.

## 1.11.121

- Use the shared Baiamonte local forecast across Solar, Today, TV and Home Assistant dashboards. Keep recorded input and Solcast comparisons labeled.

## 1.11.120

- Compare local and Solcast day-ahead errors against recorded daily solar production.

## 1.11.119

- Complete native Energy forecast registration after the integration has initialized.

## 1.11.118

- Add date navigation and hourly inspection for Solar production and both forecast curves.
- Allow the local forecast to serve the native Home Assistant Energy graph.

## 1.11.117

- Show daily energy in kWh and hourly forecast power in kW on the Home Assistant comparison.

## 1.11.116

- Compare the local power-balance forecast with Solcast on the Solar chart and Home Assistant Energy forecasts view.

## 1.11.115

- Support Samsung channel-key events for TV page navigation and let OK open display controls from an unfocused page or map.

## 1.11.114

- Preserve explicitly in-progress work when a linked planning source remains open; completed sources and closed canonical tasks retain their existing safeguards.

## 1.11.113

- Expose exact sample and wine-lot IDs in laboratory history and a bounded, estate-scoped read-only tank/lot reference lookup for verified sample linking. No new write capability, authentication change, or migration.

## 1.11.112

- Deduplicate manually recovered report review alerts against their verified parent message, including nested recovery links. Parent lookups retain exact estate/source boundaries; missing or cyclic links stay isolated.
- Preserve the message-scoping fix from 1.11.111.

## 1.11.111

- Keep intake review evidence scoped to one source message. System WhatsApp account prefixes and opaque imported IDs no longer join unrelated messages.
- Retain real email/Meta message parts and recovered reports through exact source identities and explicit parent links; escape literal SQL wildcard characters and retain estate boundaries.
- Scope lab-report companion archiving and review-alert deduplication to the same message.

## 1.11.110

- Expose an estate-scoped, read-only MCP lookup for one existing intake item, including source evidence and related attachment metadata. This does not change ingestion or review status.

## 1.11.109

- Compare current cistern images with retained, hash-verified owner references so a full cistern can be recognised while the floor is submerged. Reject changed camera geometry and unsupported interpolation.
- Raise one ongoing review alert when camera calibration fails rather than leaving an old reading unexplained.

## 1.11.108

- Hold unmatched Sebastiano Personal WhatsApp readings for review until the source can be independently authenticated, and detect exact or conflicting candidate IDs without recording a new reading.
- Preserve the supplied message evidence in the review response; this does not automatically create a review-queue item or change Business WhatsApp ingestion.

## 1.11.107

- Parse each INGV VONA table row independently so a header cannot hide the newest Etna aviation colour-code notice.
- Preserve the official notice timestamp and PDF link; show the controlling VONA issue date on the TV instead of the older activity-chain start. Leave historical VAAC advisory handling and other monitoring sources unchanged.

## 1.11.106

- Local review candidate only; not published or approved for production.
- Retire immutable migration 235 without replay; verify schema-only successor 236 before recording its real ledger entry. Preserve existing MLF blocks, measured volumes, provenance and approvals.
- Require exact structural MLF qualification, explicit migration disposition and current lab/temperature evidence. Historical 235 business effects remain unknown and unreconciled.
- Future startup includes production DDL from 236 and requires separate approval plus qualified external MariaDB backup and preflight.

# Changelog

## 1.11.104

- Add an explicit gated malolactic-fermentation stage for red lots, with VP41 MBR linked to current malic/lactic acid, pH, free/total SO2, actual alcohol, residual sugar, temperature, current measured wine volume and enologist suitability.
- Record the 2026 Nerello and Grenache VP41 purchase plans separately from inoculation: 7 small sachets for the provisional 1,600 L Nerello basis and 1-2 for the provisional 240-300 L Grenache range, while excluding the invalid 450 L skins-inclusive figure.
- Keep all purchase quantities provisional, require the exact MBR pack label and whole-sachet coverage, keep VP41 1-STEP separate, and block dosing until current liters and Sebastiano/enologist confirmation are recorded.

## 1.11.103

- Add existing vineyard outside temperature and humidity readings to the spare space in the Miami panel status strip, retaining the same two-row height.
- Apply the same numeric Solar fallback to the Baiamonte kitchen panel and compact its existing security, battery and appliance statuses alongside supply power, sunrise readiness and cistern level. Preserve its weather header and all existing kitchen controls.
- Preserve all three gauges, shortcut spacing, navigation, device access restrictions and explicit unavailable readings. No new top menus, sensor sources or controls.

## 1.11.102

- Keep the Miami office panel solar gauge numeric: prefer the existing solar source, show a clearly labelled Solcast forecast when it is unavailable, and show source offline when neither is numeric.
- Compact Batteries, Supplying, Sunrise and Cistern into a short status strip and reduce shortcut icon height so all four navigation buttons fit on the physical 480 by 480 panel.
- Preserve dashboard user restrictions, navigation, energy sources, controls and all mobile contracts. Physically verified on the Miami panel before packaging.

## 1.11.101

- Bound the complete opt-in cellar response to the existing 2 MiB relay budget using serialized UTF-8 JSON bytes, including envelope and escaping overhead.
- Reject oversized results with the existing small source-unavailable 503 response before transport; never return partial assignments or raise the relay cap.
- Preserve legacy records, authorization, source rows, worker-thread reads, existing feature settings, per-metric weather reports and diagnostic windows. No schema, grant, control or Core change.

## 1.11.100

- Add an opt-in mobile weather projection with individual station report times, canonical units and request-time freshness for twenty fixed metrics, using the existing HA cache without additional polling.
- Require exact source bindings, matching entity identities, known units and aware nonfuture clocks. Preserve unavailable metadata for unverified aliases and distinguish reported, updated and changed timestamps.
- Reject nonfinite and Boolean numeric sensor states. Preserve legacy weather responses, current sessions, approved read grants, diagnostics, collector schedules and physical controls.

## 1.11.99

- Separate successful authorized database-read completion from domain source freshness in the existing mobile Work, Review and no-projection records responses.
- Add optional completion metadata with per-authorized-source counts and explicit limit-hit warnings, without asserting complete datasets, atomic snapshots or current measurements.
- Reject date-only and timezone-less business timestamps as unverified source clocks; retain the explicit UTC session-table clock rules unchanged.
- Preserve exact cellar, lights and crop-history DTOs, approved flags/grants, all existing sessions, source records, diagnostics, collectors and physical controls. No new permission, migration or Core restart is required.

## 1.11.98

- Replace persisted, expiring Fatture in Cloud S3 links with a stable authenticated local document route.
- Refresh the authoritative Fatture in Cloud source URL only when an authorized finance user opens an original, and prevent caching or referrer disclosure on the redirect.
- Keep purchases, payment states and accounting records unchanged; scheduled pulls now store only the stable application route.

## 1.11.97

- Package separately disabled native read projections for exactly eight reviewed ordinary-light states and estate/year-scoped grape receipts, vintage summaries and olive milling/oil records.
- Require independent Admin session capabilities (`lights.read` or `harvest.read`) and explicit default-false feature flags before any source access. Installation does not grant either capability or enable either read.
- Preserve exact identities, nulls, reported quantities and source calendar dates; reject unqualified source clocks, cross-estate joins, unsupported filters and oversized results. No control method or general HA route is added.
- Keep the deployed cellar projection and original mobile responses compatible, including existing sessions. Work/Review diagnostic windows, battery history exclusions, source writers, migrations and physical controls remain unchanged.

## 1.11.96

- Add an explicit opt-in current cellar assignment projection on the existing mobile records route, under unchanged cellar record permissions.
- Return exact container and wine-lot IDs across currently assigned vintages; preserve multiple links and reported lot volumes without choosing a winner or asserting measured fill.
- Keep unqualified container observation history unavailable. Reject cross-estate, malformed, duplicate, conflicting or oversized source results instead of returning guessed or partial data.
- Preserve the original no-projection mobile response, all session grants, source records, diagnostic windows, migrations and physical controls. No Core restart is required.

## 1.11.95

- Reject missing, date-only and timezone-less Home Assistant station report clocks as unverified freshness, rather than marking missing dates fresh or guessing UTC.
- Preserve genuine zero measurements, aware offset timestamps, source-age boundaries and report times for unchanged sensor values.
- Keep mobile contracts, history exclusions, lighting permissions, source records, collectors, diagnostic windows and physical controls unchanged. No schema migration or Core restart is required.

## 1.11.94

- Download GUI scripts concurrently with ordered deferred execution so feature downloads do not serialize the initial page load.
- Refresh standalone pages through their own loaders rather than the legacy whole-workspace read; show current weather independently of the comparison chart.
- Remove duplicate navigation loaders and restrict background Admin refreshes to pages that consume Admin Control data.
- Preserve backend routes, source records, authentication, mobile projections, diagnostic activation windows, and physical controls.

## 1.11.93

- Preserve the seven forecast fields consumed by the existing native weather UI, bounded to seven rows. Keep forecasts separate from station observations and emit null for missing or unverified units/values; never invent a forecast validity or issue time.
- Carry only provider-declared Celsius, millimetre and km/h units from the existing weather read, with no additional entity/service query. Unknown units remain unknown.
- Stop treating cache fetch time or a maximum update across separate station entities as a shared measurement timestamp. Existing mobile weather stays conservatively stale/unknown until a real observation clock is available.
- Keep existing routes, authentication, role/capability policy, migrations, all diagnostic windows and physical controls unchanged. No v2 route, new grant or tasks-validation activation.

## 1.11.92

- Prepare a separate disabled-by-default tasks-only HA Admin validation: at most two estate-scoped read-only captures, reviewed column contract, transactional-engine and pre-fetch size guards, authoritative reporting-token comparison and internal pagination checks.
- Return only aggregate evidence; source records, identifiers, tokens, notes and cursors stay inside the app. Unknown timestamps remain unknown; view dependencies stay blocked. Each run needs a separately approved ten-minute UTC window and is one attempt per process, including failures.
- Preserve all existing mobile routes/grants, source writes, migrations, network and device/control behavior. No earlier diagnostic window is reused. No production validation or mobile parity activation is implied by packaging.

## 1.11.91

- Add a separate default-off, trusted HA Admin metadata inspection for the fixed six Work/Review objects, two view definitions and current timezone settings. Never select source records or underlying tables.
- Bound schema/definition/response sizes, use a rollback-only read and one attempt per process within an independently approved maximum ten-minute UTC window. No automatic retry or fallback; private view SQL is not public reporting data.
- Preserve the previous diagnostic window, all mobile routes/grants, migrations and device/control behavior. Installation does not activate either diagnostic; no website activation or new credential is introduced.

## 1.11.90

- Package the reviewed fixed six-source Work/Review Admin diagnostic on existing HA ingress, disabled by its empty default activation window.
- Restrict an explicitly approved run to one attempt per process in a maximum 15-minute window, bounded read-only schema/identity/nullness checks, rollback/close and aggregate-only results.
- Preserve the existing nine mobile routes, role/capability policy, Battery/Weather/Etna contracts and all source/write/control behavior. No new credentials, network access, migrations, parity routes or grants.
- This release does not activate or execute the qualifier. Publication, installation and an exact timed run require separate action-time approval and a current scoped backup.

## 1.11.89

- Isolate mobile Catalog, Records, Work and Review from the full TV/dashboard builder so cold HA/planning/communications dependencies cannot stall initial mobile refresh before Battery is reached.
- Read only bounded, estate/season-scoped reporting fields with existing role/capability/object permissions; retain current contracts, actual timestamps and unknown values.
- Use only the permitted filtered lab queue and fail unavailable on an unverified schema rather than reporting a falsely empty/current queue. Preserve exact cellar/lot relationships and reading provenance.
- Require one unambiguous current-season lot per container; leave measurements unknown where lot-only observations or manual profiles cannot prove container provenance. Future/invalid clocks and date-only events do not establish fresh data.
- No authentication changes, longer relay timeouts, new HA routes, grants, credentials, controls or migrations. Battery transport, Weather, Etna and legacy solar behavior are unchanged.

## 1.11.88

- Add the authenticated Admin/energy battery projection on the existing mobile energy GET route while preserving the default legacy solar response.
- Read only five exact internal HA telemetry sources with per-source report timestamps, validated units and the existing signed Felicity power convention. Missing solar does not suppress battery or estate-load readings.
- Bound the asynchronous source fan-out by a total two-second deadline, disable inherited proxies and redirects, and cap each raw source response at 16 KiB. Preserve completed independent readings when another source times out.
- Keep unverified history explicitly unavailable; do not synthesize history, remaining battery energy, missing dates or private metadata. No new controls, capability grants, credentials, migrations or public HA routes are enabled.
- Pin HTTPX 0.28.1 explicitly and include the reviewed energy modules in the release integrity manifest. Preserve the existing permanent-worker and gate-plate release unchanged.

## 1.11.87

- Preserve permanent part-time employment on worker profiles and use year-round hourly cards with part-time payroll scope.
- Independently read plate crops from original gate-camera images, including plates already reported by the first analysis.
- Give exact, unique plate matches priority over vehicle appearance, and leave shared plate identities unresolved.

## 1.11.86

- Move approved payroll cards into a separate awaiting-payment section, preserving payment history, deposits, batch payment controls and all-period balances.
- Keep only pending work in the review period and approval area; separate work dates and unresolved owner drafts remain independently reviewable.
- Force a fresh payroll read after successful approval or payment commands and discard older in-flight snapshots so approved cards cannot reappear from a stale refresh.

## 1.11.85

- Replace the disabled remote display wildcard relay with explicit label, field-task and POS-catalog read-only profiles. No local display or existing phone gateway behavior changes.
- Require a private, fail-closed resource policy plus a cryptographically verified Cloudflare Access assertion for the exact issuer, app audience and enabled principal; bind kiosks and tanks independently and reject legacy bearer URLs.
- Serve minimized SELECT-only projections and isolated non-cacheable assets; deny writes, enrollment, TV/traffic, cameras, payroll, payments, general HA APIs and controls. Manual-only label data and unknown POS availability are explicitly marked as limited projections, not full workflow parity.
- Disable remote gateway request logging/proxy-header trust. Keep the gateway disabled by default; do not create policy files, credentials, grants, hostnames or routes during installation. Activation requires separate reviewed configuration and owner approval.

## 1.11.84

- Separate owner-confirmed olive inputs, rate-based estimates and unverified inputs; show the mixed subtotal, unknown stages and non-payment/final-actual-cost guardrails explicitly. Confirm only matching persisted owner evidence, not a filled field alone.
- Add a Payroll review-period selector and count owner drafts alongside pending worker submissions without changing approved payment rows, payable totals, identities or approval gates.
- Extract the owner review UI into a focused asset while retaining revision checks, exact displayed amounts, disabled-by-default confirmation and the unknown-wage worksheet block.

## 1.11.83

- Load Payroll directly from the authoritative labor and payment records without waiting for unrelated runtime, AI, camera or live Home Assistant directory requests.
- Load Control through its smaller runtime response and optimize current-error lookup while preserving error acknowledgements and ledger totals.
- Share duplicate browser reads, prevent overlapping Admin refreshes, and release blocked read slots after 25 seconds so Today and Finance can continue loading.
- Bound Home Assistant directory socket reads and shared-cache lock waits; use recent cached presence evidence for payroll and report unknown when it is unavailable.
- Keep payroll approval and payment commands unchanged and show a visible load error when payroll cannot be fetched.

## 1.11.82

- Add a separate administrator review for existing October owner-reconciliation wage drafts, with exact record revisions, atomic audit, idempotent command retries and no payment action. Unknown wages and additional expenses require separate review.
- Keep monthly aggregates distinct from shift records and preserve unknown overtime and the separate Vincenzo identities.
- Correct Contract Rates light/dark colors and label olive volume conversion as L/100 kg, not a measured mass yield.

## 1.11.81

- Preserve a valid installed vendor login page in restore mode, and reject historical templates whose JavaScript bundles are missing from the installed frontend. Do not replace a current page with an incompatible historical backup.

## 1.11.80

- Include the changelog required by the runtime integrity manifest in the container image, and verify Docker COPY packaging in regression tests. No API or permission change.

## 1.11.79

- Stage disabled-by-default direct-site native mobile and remote-display gateways without publishing HA, Vineyard, TV, label or database ports.
- Exchange recent immutable HA identity for a short-lived audience-bound app session using a dedicated request-bound HMAC, durable atomic nonce replay claims, policy-version checks and independent idempotent revocation.
- Add role/object/field-minimized read-only mobile projections with truthful weather, Etna and display freshness, while excluding generic HA APIs, WebSocket, SQL, cameras, communications and every service/device/power control.
- Gate the additive session and nonce tables behind a separate schema approval flag and expose administrator-only readiness evidence; keep display publication disabled pending its separate TV/ADS-B/AIS data-scope review.
- Hand the enabled mobile relay and dedicated HMAC key from add-on options to Core through one atomic mode-`0600` runtime file, with strict host/origin/key validation and fail-closed loading.
- Keep remote label HTML, assets, manifests, service workers and refresh APIs under the `/labels` allowlist while preserving the existing local and HA label paths.

## 1.11.78

- Remove old wine and vintage suffixes from stable special-vessel names while retaining the physical capacity or model description.
- Flag a `T-xx` code used on a non-tank vessel, such as a demijohn, for explicit identity review instead of presenting it as a numbered tank.

## 1.11.77

- Suppress stale manual variety text whenever a vessel is empty and has no assigned wine lot.
- Derive every numbered tank's physical display name from its permanent `T-xx` code while retaining stable manufacturer or capacity details.
- Mark legacy vessel codes that contain a wine or vintage, and legacy lot-code formats, for explicit identity review instead of guessing a replacement.

## 1.11.76

- Give every cellar vessel one permanent physical code and compose its current identity uniformly as vintage, tank, variety and wine lot.
- Normalize new tank codes to `T-01`, `T-02`, `T-03` and keep physical asset names separate from changing wine contents.
- Treat Grenache and Alicante cellar labels as one canonical `Grenache / Alicante` display identity while preserving the underlying source records.
- Show the same identity on cellar cards, selectors, process views and tank-label displays; empty tanks no longer claim a vintage.

## 1.11.74

- Add an exact David-only, fresh-HA-step-up `light.control` contract for the eight verified ordinary estate lights, disabled by default until reviewed activation.
- Enforce a fixed entity allowlist, on/off-only commands, expected-state conflicts, 30-second expiry, UUID deduplication, audit events and post-command state verification without arbitrary Home Assistant services.
- Replicate only bounded light state and observation time; exclude device attributes, power data, automation details and all non-allowlisted entities.

## 1.11.73

- Add a separate read-only `olive_harvests` reporting projection from authoritative olive records for the website and mobile operator/admin interfaces.
- Exclude worker identity, labor, notes, evidence, costs and financial fields; keep every missing harvest or mill date and quantity unknown.
- Enforce estate scoping and a narrower viewer role while preserving the existing one-way snapshot and conflict-safe write architecture.

## 1.11.72

- Record recurring integration completions with an explicit UTC database timestamp so MariaDB's local session clock cannot postpone Energy, Etna or other source refreshes after a restart.
- Restore scheduler cadence from the latest inserted event rather than the greatest wall-clock value, and clamp legacy future-dated completion rows to the current process time.
- Preserve measured-versus-estimated Energy semantics: unavailable Growatt power remains unknown while verified battery and estate measurements continue on their normal cadence.

## 1.11.71

- Give the scoped mobile-intake release a unique version and an immutable packaged manifest covering its entrypoint, migrator, routes, sync worker, SQL files, configuration and build recipe.
- Add an administrator-only, read-only release-evidence endpoint that fails closed unless the running image hashes, exact two-file allowlist, migration ledger and intake schema all match the reviewed contract.
- Keep database rows, SQL text, credentials and unrelated schema details out of release evidence while preserving the existing default-off intake and human-review gates.

## 1.11.70

- Stop probing an optional Meta test WhatsApp account with the production access token when its dedicated test token is not configured.
- Recover a stale disabled-test sender selection by using the configured production phone number, business account and access token.

## 1.11.69

- Load the selected year's olive dashboard during the optimized Today startup path and render its recorded olive and oil summary after deferred data arrives.
- Keep unavailable values and dates unknown while preserving the existing source-backed olive totals, yield convention, provenance and empty-state behavior.

## 1.11.68

- Improve the weather TV with a keyless local RainViewer presentation, current estate-weather context, pressure direction, solar and wind summaries, forecast rain and aviation conditions.
- Remove credential prompts from the kiosk weather view while retaining the local proxy, automatic reconnect and existing display compatibility checks.

## 1.11.67

- Reconcile the 2026 olive cost model with the signed Consoli 2026/2027 service contract while keeping contract estimates distinct from final invoices.
- Apply the unambiguous €0.18/kg VAT-inclusive milling rate and €4.27 gross 3 L can rate, and show the €630.91 listed-service estimate with every tax, glass, label, filtering and optional-service caveat still visible.
- Track Nunzio's pending transport invoice and Giancarlo's forthcoming crew hours, with Giancarlo's own harvest time recorded as additional.

## 1.11.66

- Restore the olive dashboard by ordering its current labor-rate reference with columns that exist in the authoritative labor ledger.
- Add a release regression check so an unsupported labor timestamp cannot break the olive page again.

## 1.11.65

- Allow confirmed fixed-price contractor charges to be saved through the authoritative record bridge with their service amount, category, approval state, and source details intact.

## 1.11.64

- Replace the olive worksheet's zero-filled estimate with an evidence-aware harvest, mill, transport, filtering, mixed-packaging and reconciliation cost workflow.
- Show the recorded 2026 olive-to-oil outcome, packaging plan, current approved estate labor-rate reference and every cost input still awaiting an invoice or explicit zero.
- Collapse completed harvest planning, add a compact production log and prevent final per-liter or per-package costs from appearing until all production stages are reconciled.

## 1.11.63

- Route approved WhatsApp contractor charges into the fixed-price labor/service form with the extracted euro amount, worker, source date, and description intact.
- Keep deposits separate from service costs and prevent summary totals such as "total work to date" from being posted as duplicate expenses.
- Standardize future finance extraction fields and require arithmetic mismatches to remain explicit review issues.

## 1.11.62

- Capture a fresh Main Parking frame on every 15-minute security cycle and rotate one gate or access camera alongside it, so parked-car presence does not depend on a short-lived Eufy event pulse.
- Analyze selected security cameras with bounded parallelism, allowing the six-camera administrator scan to finish without serial browser timeouts.
- Preserve Eufy retained-event recovery while making current parking presence an independent source of truth.

## 1.11.61

- Cap Eufy event ingestion at a 15-minute interval even when an older saved Admin / Control value requested a 90-minute camera gap.
- Keep routine scheduled checks on cached-frame deduplication while reserving forced fresh snapshots for the administrator's Analyze cameras action.
- Show today's raw Eufy camera-event count and the last camera-sync outcome alongside analyzed vehicle movements.

## 1.11.60

- Recover unseen retained HomeBase security-event frames that occurred between scheduled sensor polls, so short gate and parking events are not silently missed.
- Request a bounded fresh camera still before recurring or manual security analysis instead of repeatedly accepting an unchanged proxy image.
- Show the most recent completed camera-analysis time in Admin / Security, distinguishing a current ledger refresh from actual image analysis.

## 1.11.59

- Initialize the saved per-TV assignment map before building the Admin / TV response, fixing the 500 that left display rows and cameras empty.
- Add a release regression contract for the populated per-device page-set response.

## 1.11.58

- Load Admin / TV settings and the Home Assistant camera catalog directly whenever the TV tab opens, with visible loading and failure status instead of an indefinitely empty panel.
- Reflow the large desktop Admin menu into readable rows so all administration destinations remain visible without clipping at the screen edges.

## 1.11.57

- Make the office Samsung resolve to the Estate default page set before the administrator has saved the new assignment panel for the first time.
- Keep unassigned and non-office displays on Original so the staged rollout and rollback boundary remain intact.

## 1.11.56

- Add independently assignable `Original` and `Estate default` TV page sets under Admin / TV, with the office Samsung assigned to the new set and every other display retained on the rollback-safe original set.
- Keep the estate page set on the existing live display runtime so moving weather, GW2000 conditions, forecasts, Mount Etna, ADS-B, AIS, cellar, cameras and Samsung remote controls remain available.
- Distribute all configured cameras across the estate rotation and add responsive, data-sized layouts for denser large-TV use without changing the original page set.

## 1.11.55

- Restore the shared weather render context so a missing source label can no longer stop Review, alerts, intake and processing-log panels from rendering.
- Keep the weather source and cache-refresh status visible while live and last-known readings are used.

## 1.11.54

- Close both idle and actively leased database connections during a graceful service shutdown, preventing a final in-flight connection from being abandoned during add-on updates and restarts.

## 1.11.53

- Drain idle MariaDB pools during graceful shutdown in the TV display, cellar-label and MCP companion services as well as the main API.
- Prevent the final secondary-process connection from appearing as abandoned when Home Assistant updates, restarts or backs up the add-on.
- Leave the full-version manual unchanged because this is a focused database connection-lifecycle correction.

## 1.11.52

- Use only the latest GDD forecast revision for each variety when calculating treatment-to-harvest timing, rather than reading every historical revision.
- Add the measured latest-forecast index and an estate/entity/time index for treatment audit history.
- Replace the non-indexable treatment-audit `YEAR()` filter with explicit annual date bounds.
- Leave the full-version manual unchanged because this is a focused query-shape and database-index release.

## 1.11.51

- Add targeted MariaDB indexes for the live-profiled integration-event log, current failure checks, newer-event correlation and GDD forecast lookups.
- Make processing-log ordering deterministic by event time and identifier so the measured estate/time index serves the exact UI query.
- Preserve the bounded parameter-free profiler from 1.11.50 and use it to verify the same live endpoints after migration.
- Leave the full-version manual unchanged because this is a focused database indexing release.

## 1.11.50

- Attribute database work to its API endpoint or background process and retain bounded, parameter-free query timings for administrator diagnostics.
- Log only queries exceeding the configurable slow-query threshold, using a fingerprint and table label without recording parameter values or credentials.
- Close every idle pooled MariaDB connection during graceful shutdown so add-on updates, restarts and backups do not leave abandoned sessions behind.
- Add an administrator-only database-performance endpoint for evidence-based index selection and live verification.
- Leave the full-version manual unchanged because this is a focused database observability and connection-lifecycle release.

## 1.11.49

- Return the most recent complete weather snapshot immediately while Home Assistant refreshes conditions and the daily forecast in the background.
- Fall back to the last recorded GW2000 observation on a cold start or temporary Home Assistant outage, with explicit source, freshness and refresh-state metadata.
- Bound Home Assistant weather calls to 1.5 seconds, coalesce concurrent refreshes and back off repeated failures instead of holding up every weather reader.
- Label cached and stored last-known conditions accurately in the Weather view instead of presenting them as new live readings.
- Leave the full-version manual unchanged because this is a focused weather-delivery resilience release.

## 1.11.48

- Request one bounded Eufy snapshot before using the Home Assistant fixed-view fallback; Visual Watch does not start live video.
- Reject a purportedly fresh fallback when its image bytes are identical to the prior accepted observation, preventing a retained HomeBase event from acquiring a new timestamp.
- Label accepted fallback evidence as a forced snapshot so its provenance remains explicit.
- Leave the full-version manual unchanged because this is a focused snapshot-freshness correction.

## 1.11.47

- Allow the dedicated Vineyard North fixed-view camera through the bounded Home Assistant snapshot path even when it is not assigned to a rotating TV camera page.
- Preserve the private stream boundary: the fixed-view source exposes only one guarded still and never publishes its stream URL or credentials.
- Leave the full-version manual unchanged because this is a focused Visual Watch source-recovery release.

## 1.11.46

- Restore the Today page's current-season card by invoking its renderer from the optimized initial-data path.
- Schedule Vineyard Visual Watch independently of the heavier estate-camera awareness cycle so camera backoff or failures cannot suppress hourly fixed-view observations.
- Check the fixed view every five minutes while retaining its one-hour capture cadence and five-minute recovery retry.
- Expose image age, freshness and the latest bounded capture error; visibly label overdue observations on both the application and TV instead of presenting stale evidence as current.
- Clear a prior transient camera error as soon as a new observation succeeds.
- Remove the duplicated cellar and treatment payloads from normal Agronomy page loading; fetch cellar detail only when the Agronomy administration page is opened.
- Paginate Fatture in Cloud documents in 30-row server-side pages, with status-aware filtering and an explicit “Load older documents” control.
- Preserve the complete Agronomy and Finance dashboard contracts for existing integrations while the browser opts into the compact paths.
- Leave the full-version manual unchanged because this release changes runtime reliability and loading behavior without changing operating procedures.

## 1.11.45

- Reduce the initial Enology process payload from about 3.2 MB to a compact operational summary of about 0.4 MB.
- Load the selected lot's complete recipe and recommendations separately, then reuse them while the operator remains on that lot.
- Defer the manufacturer product catalog and historical chemistry and fermentation overlays until their corresponding Enology sections are opened.
- Preserve the complete Enology endpoint for integrations while adding summary, lot, catalog and history response scopes.
- Keep the one-minute additions refresh compact instead of repeatedly downloading every recipe, product and historical comparison.
- Leave the full-version manual unchanged because this is a focused Enology loading-efficiency release.

## 1.11.44

- Make the latest INGV VONA aviation colour code authoritative over older unclosed event notices, so the October 16 GREEN final notice clears the stale October 12 activity alert.
- Add the official INGV VONA feed, INGV satellite emissions and thermal dashboard, and Sicily Civil Protection Etna notices to the monitored source set.
- Separate current volcanic status, current Toulouse VAAC ash advisories, Sicily's local operational phase and Catania airport restrictions; concluded ash advisories remain visible only as history.
- Expand Catania Airport closure/reopening recognition in English and Italian, sort official notices by publication time, and state explicitly when no current public closure evidence was found.
- Link the official ENAV pre-flight/NOTAM authority and retain the guardrail that airport news or a GREEN VONA does not by itself prove flight operations are unrestricted.
- Resolve durable Etna alerts when current official signals clear, while preserving nearby-earthquake alerts and historical source evidence.
- Leave the full-version manual unchanged because this is a focused Etna and aviation operational-accuracy release.

## 1.11.43

- Load Operations, Agronomy, Enology and Finance as independent per-year data families instead of downloading the complete application workspace when the first non-Today page opens.
- Reuse each loaded family while moving between its pages, and refresh only the active family after a save, manual refresh or year change.
- Reduce first-open API fan-out from 27 requests to 8 for Operations, 15 for Agronomy, 14 for Enology and 5 for Finance while preserving direct links and current page rendering.
- Keep standalone Camera, Water, Solar, Etna, Hospitality, Register and administration loaders independent from the large operational payloads.
- Leave the full-version manual unchanged because this is a focused page-loading efficiency release.

## 1.11.42

- Keep the Today page responsive by loading only its live vineyard, forecast and system-status data; defer cellar, enology, agronomy, laboratory, history and finance work until an operational workspace is opened.
- Reduce simultaneous browser reads from six to four so the MariaDB-backed add-on retains capacity for interactive requests and Home Assistant updates.
- Back off failed TV camera sources exponentially for up to 30 minutes while preserving the last good frame, instead of retrying a disconnected camera on every ordinary camera-page refresh.
- Keep manual refresh available for operators and preserve the current screen layout and TV rotation behavior.
- Leave the full-version manual unchanged because this is a focused runtime-efficiency release.

## 1.11.41

- Replace the newest laboratory report's repeated result cards with compact per-analyte comparison charts, preserving exact measured values without mixing unlike units on one scale.
- Keep sample identities and decision-support notes available in a concise expandable section below the charts, including responsive phone and tablet layouts.
- Align the display-panel test with the current compact Kitchen status layout so repository-wide checks validate the active interface.
- Leave the full-version manual unchanged because this is a focused Laboratory presentation and release-contract correction.

## 1.11.36

- Escape the legacy purchased-lot name fallback for the MariaDB driver so the live designation dashboard can classify older lots without treating the SQL wildcard as a parameter marker.
- Preserve the measured 70/30 source allocation and the intervening Miami desk dashboard releases in one paired build.

## 1.11.33

- Classify measured blend lots as estate or purchased from harvest traceability, with a conservative purchased-lot name fallback for older records.
- Apply the selected estate/purchased Alicante split to actual liters, instead of distributing the blend proportionally across whatever tank volumes happen to be available.
- Preserve the source classification with every locked designation plan so its 70/30 calculation remains auditable.
- Leave the full-version manual unchanged because this is a focused measured-blend correction.

## 1.11.32

- Replace the expired September olive estimate with the owner's October 26–November 1 planning window for Giancarlo and team while preserving the historical forecast as an auditable baseline.
- Add a live olive capacity plan from structurally comparable estate history: expected crop, 15 kg crate demand, oil output, crew status and mill status without mixing in pre-removal tree counts.
- Add an editable operational harvest plan for dates, crew, crate size, crop estimate, team throughput and mill appointment, and repair the existing harvest-strategy save action.
- Keep unknown team size, crop estimate, work rate and mill booking visibly unknown instead of inventing operational certainty.

## 1.11.31

- Show useful camera-source metadata on the TV: HomeBase event, camera event, on-demand still or retained image, plus Wi-Fi signal when exposed.
- Keep the verified source capture time and image age authoritative so cache writes and TV reloads cannot make an old frame look new.
- Continue retaining the last verified pixels while the bridge performs non-live serial-scoped recovery for quiet cameras.

## 1.11.30

- Let the Vintage simulator attach multiple measured Nerello and Alicante/Grenache cellar lots to one final-wine decision, with durable source-lot traceability.
- Use selected measured lot volumes ahead of grape-based predictions, consume only the Alicante liters needed for the chosen blend percentage, and reserve the remaining Alicante as its separate wine.
- Add an explicit production waterfall from pre-loss liquid through tails/excluded fraction and future racking loss to finished bottleable liters and 750 ml bottles.
- Keep loss assumptions editable and default them to zero so an already-cleaned measured lot is never reduced twice without an explicit enology decision.
- Preserve Sebastian's measured 1,640 L + 300 L Nerello and 250 L + 385 L Alicante lots as the natural source basis when those cellar lots are selected.
- Leave the full-version manual unchanged because this is a focused Vintage blend-yield and traceability release.

## 1.11.29

- Rebuild TV configuration around an always-visible, full-width camera-page editor with numbered
  navigation, clearer labels, an unsaved-change notice, and reachable save, undo and display actions.
- Keep each TV tile's last-good pixels visible when a refresh fails and show the actual Eufy/HomeBase
  source time instead of incorrectly presenting the local cache-write time as the image age.
- Add useful, glanceable camera state, model, battery, PTZ and active Eufy classification metadata
  while keeping device identifiers and other technical internals off the shared display.

## 1.11.28

- Treat Alicante and Grenache as recognized synonyms throughout the live blend calculator and make Alicante the primary vineyard-facing name.
- Continue calculating an Alicante/Grenache what-if when Etna DOC is selected, while preventing the plan from being represented as compliant because the current official Etna Rosso specification does not list red Alicante among its admitted components.
- Keep written authority as the required path for overriding that legal guardrail rather than silently treating regional variety suitability as Etna DOC eligibility.
- Leave the full-version manual unchanged because this is a focused legal-guardrail terminology correction.

## 1.11.27

- Refresh Cistern Internal from its protected always-on local source before trying Eufy's P2P
  capture, then atomically retain that verified image for the TV. The source address and camera
  credentials remain private, and no live Eufy session is started when the local source works.

## 1.11.26

- Recalculate the Nerello–Grenache allocation live when blend percentage, estate/purchased split, designation or available fruit changes.
- Distinguish available Grenache totals from the calculated kilograms assigned to the blend and the balance reserved for the separate wine.
- Show matching documentary legal-production scenarios beside the changing plan, including grapes, liters, bottles and the plan's difference from each ceiling; retain the explicit non-entitlement warning.
- Explain immediately that Etna DOC cannot use the Grenache blend controls instead of leaving apparently unchanged quantities on screen.
- Collapse Sebastian's reconciliation evidence into a compact summary with small measurement cards.
- Leave the full-version manual unchanged because this is a focused Vintage simulator usability release.

## 1.11.25

- Make the camera center's explicit Refresh snapshot action capture and persist one bounded frame,
  so a camera such as Cistern Internal can recover its TV image when no retained HomeBase event is
  available. Automatic TV refreshes remain cache-only and never start live video.

## 1.11.23

- Allocate Grenache into the Nerello blend by predicted finished-wine volume, with an adjustable 5–20% target and a 10% default.
- Split the blend's Grenache between estate and purchased fruit with an adjustable source ratio, defaulting to 70% estate and 30% purchased.
- Reserve every remaining kilogram of Grenache as a separate single wine with its own predicted liters, bottles and IGT/Vino planning designation.
- Validate the combined blend and separate-wine allocations against received inventory so one grape source cannot be counted twice.
- Leave the full-version manual unchanged because this is a focused Vintage simulator release.

## 1.11.22

- Put a prominent final-wine designation simulator in Vintage with Nerello–Grenache, Etna DOC Rosso and Grecanico scenarios, source-aware kg-to-liter prediction, cellar-batch attachment and an audited lock decision.
- Keep the Nerello–Grenache final blend on a compatible non-Etna path while allowing a separate Etna DOC Rosso candidate with a documented 1 kg Nerello Cappuccio purchase; reject Grenache in the Etna DOC simulation and keep all legal eligibility review-required.
- Add a direct Grecanico Superiore back-off to ordinary Sicilia DOC Grecanico without requiring a laboratory report for the lower internal designation decision.
- Record Sebastian's 24 October cellar reconciliation as review-required source evidence, using the clear measured volumes while flagging the internally inconsistent Grecanico bottle calculation for confirmation.
- Show designation intent and blend details on cellar batches, and keep documentary designation ceilings expanded and visible.
- Make the TV Cellar page show occupied vessels first and hide empty containers, while keeping empty vessels available in Tank Records.
- Leave the full-version manual unchanged because this is a focused Vintage decision-support and reconciliation release.

## 1.11.21

- Replace the single shared TV-camera pool with three independently named, enabled and assigned camera pages, each limited to six cameras.
- Preserve the existing Entrance/Vineyard grouping until an administrator saves the new page configuration, then render the third page in TV rotation when enabled.
- Use one reversible retirement registry in both Payroll and the Estate team directory, with Retire, closed-archive and Restore controls in either workflow.
- Keep retired people's historical labor, payments, account configuration and Home Assistant identity intact.

## 1.11.20

- Show the retained camera frame directly inside Review vehicle match, with its camera and observation time.
- Size the outer review dialog explicitly, constrain every field to its grid column and add safe internal scrolling so the form no longer clips or overflows.
- Keep the evidence image contained and responsive on desktop, tablet and phone layouts.
- Show evidence-supported partial plate characters separately, preserving every unreadable position as `?` and never treating a partial pattern as a confirmed plate.
- Combine compatible plate patterns across multiple retained views of the same known vehicle, resolving corroborated positions and leaving conflicts or unreadable positions as `?` until a complete consistent plate is established.
- Bind Staff / contractor by the movement's exact stable person ID and update selection persistence immediately; if the ID is unavailable, fail closed to Not linked instead of showing another worker.

## 1.11.19

- Add a reversible Retire action that moves workers out of active payroll and time-entry choices into a closed archive without changing their historical hours, payments, or balances.
- Keep archived worker logs accessible and allow an administrator to restore a worker to the active roster.
- Explain each active worker's live presence status using fresh Home Assistant, camera, stale-location, or unavailable-evidence diagnostics.

## 1.11.18

- Load the selected vehicle movement directly from the protected Security API before opening Review vehicle match.
- Avoid dependence on an older in-memory seven-day dashboard payload and surface loading errors instead of silently ignoring a click.

## 1.11.17

- Apply the Security workspace's bounded gateway retry protection to camera role and direction saves so a brief add-on reload does not surface as a failed configuration change.
- Preserve all five live camera direction rules; the production configuration was verified with an idempotent save after restart.

## 1.11.16

- Make Review vehicle match open the correct review dialog for recognized-vehicle sightings from any day in the seven-day ledger, not only the currently selected day.
- Keep the complete reviewable movement fields with each recent sighting so confirming an older match cannot erase its existing classification.

## 1.11.15

- Use the highest-resolution stored HomeBase event frame available for people, staff-vehicle and estate vehicle/plate analysis while preserving the normal thumbnail as a fallback.
- Reuse Eufy's HomeBase Pro AI object categories, crop counts, recognized-face counts, trigger type, video type and storage source as supporting evidence metadata.
- Revisit retained unreadable plate events with a matching stored HomeBase recording frame when one remains available.
- Never start a live camera stream for recognition; high-quality frames are extracted only from already-recorded HomeBase evidence.

## 1.11.14

- Make the Admin Security headline show seven-day recognized-person totals while retaining the selected-day count as context.
- Add a lower-vehicle high-detail plate search when the first analysis locates a vehicle but cannot provide a tight plate box.
- Retry retained frames that were incorrectly marked complete without a plate crop, processing a bounded batch per administrator scan.
- Continue to reject guessed or incomplete plate characters; low-resolution and headlight-obscured frames remain honestly unreadable.

## 1.11.13

- Integrate Eufy familiar-person names from Home Assistant while discarding idle values such as “No Person,” “Unknown,” and “Not Recognized.”
- Keep the recognized-person ledger limited to real Eufy labels or clearly identified staff-vehicle evidence.

## 1.11.12

- Add a seven-day recognized-people ledger to Admin Security, combining direct familiar-person detections with clearly labeled staff-vehicle matches.
- Keep selected-day counts distinct from recent context so yesterday's valid sighting remains visible without misrepresenting vehicle evidence as facial recognition.
- Preserve the existing administrator-only review, retention and payroll separation policies.

## 1.11.11

- Escape the remaining literal percent sign in the annual wine-output SQL label.
- Exercise every rollover query through the real PyMySQL formatter in the release test so literal-percent regressions fail before deployment.
- Preserve all existing records; the failed 1.11.10 initialization transaction rolled back completely.

## 1.11.10

- Escape the literal percent sign in the annual separate-varietal allocation SQL so MariaDB completes the season bootstrap.
- Preserve the 1.11.9 rollover behavior and all existing records; the failed initialization transaction made no partial data changes.

## 1.11.9

- Switch the GUI, TV payload, API defaults and MCP overview to the Europe/Rome vineyard year at January 1, including clients left open across midnight.
- Add an idempotent annual season bootstrap that activates the new vintage, advances the prior vintage to cellar status, and creates missing varietal settings, production baselines, separate-varietal allocations and wine-output forecasts.
- Preserve all harvest, agronomy, laboratory, treatment and cellar actuals in their original vintage while refreshing learned harvest timing for the new season.
- Make concurrent GUI and TV startup safe when both processes initialize the same new season, and prevent the TV cache from carrying the prior year across the boundary.
- Keep the operator manual unchanged because this is an automatic lifecycle and data-integrity improvement.

## 1.11.8

- Refresh the WhatsApp bridge lockfile to body-parser 1.20.9 after a newly published compressed-request denial-of-service advisory blocked the 1.11.7 release check.
- Preserve the season-aware GUI and TV Today views introduced in 1.11.7.

## 1.11.7

- Add one shared vineyard-year stage to the GUI and TV Today pages, derived from recorded harvest lots before calendar timing.
- Advance the completed 2026 vintage to post-harvest recovery, with concise priorities for vine recovery, cellar follow-through and the transition to leaf fall and dormancy.
- Keep the established Today-page visual design while making historical-year views explicit and allowing the stage to advance automatically through dormancy, budbreak, flowering, fruit set, veraison and harvest.
- Keep the operator manual unchanged because this is a focused Today-page presentation improvement.

## 1.11.6

- Add owner-only Remote ERP entry for dated manual tank Babo and Celsius readings while retaining Home Assistant validation and authority.
- Lock the exact replicated tank profile revision, reject sensor-mode or broader edits, and append attributed fermentation history atomically with the current manual profile.
- Deduplicate concurrent retries under MariaDB repeatable-read semantics and preserve backdated observations without replacing a newer current reading or inventing missing measurements.
- Refresh patched transitive WhatsApp bridge dependencies after the release security gate identified newly published redirect-header and media-parser advisories.

## 1.11.5

- Keep the approved owner identity in the website's private configuration instead of public application source.
- Require HMAC-protected commands to carry a nonempty actor identity plus enabled administrator status before authoritative dispatch.
- Retain exact configured-owner enforcement in the website command service without adding a credential or permission.

## 1.11.4

- Restrict Remote ERP command submission and execution to the exact configured, enabled administrator identity.
- Carry signed actor authorization metadata with every leased command and fail closed before invoking authoritative domain APIs.
- Preserve viewer reporting access while preventing viewer, disabled-user and unknown-user writes.

## 1.11.3

- Add the outbound Remote ERP command worker with bounded leasing, durable result retry and strict mappings to authoritative task and issue APIs.
- Lock source rows and compare the exact snapshot revision before updates; record applied command UUIDs in the existing audit transaction so retries cannot apply twice.
- Reject unsupported record edits and inventory transfers instead of using generic SQL, and expose only the currently backed domain fields in the remote editor.

## 1.11.2

- Pair every reviewed Vineyard Operations release with a deterministic, contract-matched Remote ERP artifact before installation.
- Keep the owner signing key on the Studio while CI audits the public ERP source, verifies deterministic archives and rejects private deployment material.
- Derive Remote ERP snapshot version metadata from the packaged add-on manifest when the build environment does not inject a version.

## 1.11.1

- Exclude repeated internal GDD calibration evidence from the remote reporting projection while preserving every forecast value, date, confidence and record needed by the website.
- Keep full atomic snapshots for deletion correctness while sharply reducing source reads, serialization, upload and website storage pressure.
- Make staged remote cameras strictly on demand: one global request, manual refresh, ten-second user rate limit, 35-second browser timeout, single-flight HA work, metadata-only idle backoff and source-pressure pause.

## 1.11.0

- Add the approved public-source Mount Etna cache as one synthetic Remote ERP reporting object without creating a source database table or repeating HA's official-source fetches.
- Carry per-source fetch, expiry and stale/unavailable state while preserving last-good official data and never inferring an all-clear from missing results.
- Add single-flight snapshot execution, measured database/payload/duration metrics and a cheap due-time host-pressure guard; keep cameras disabled and on demand.

## 1.10.99

- Add the disabled-by-default David-only signed camera-path relay for the exact 12-camera allowlist without sending image bytes, HA tokens, RTSP URLs, audio or controls through the website.
- Publish Remote ERP source-version and contract metadata so incompatible future payloads fail closed before activation.

## 1.10.98

- Add privacy-minimized Remote ERP views for Hospitality packages and booking schedules, including operational timing, status, guest count, language, source and assigned manager.
- Exclude guest identity and contact details, preferences, notes, pricing, deposits, partners, commissions, payments and communications from the website reporting contract.
- Expand the signed reporting manifest from 58 to 60 objects without adding source-table write access or device controls.

## 1.10.97

- Compress signed Remote ERP snapshots before transmission, authenticate the exact compressed bytes, and allow a bounded 180-second upload window so large consistent reporting snapshots can cross the vineyard uplink reliably.
- Keep decompression receiver-side and bounded after HMAC verification; unsupported encodings and oversized payloads fail closed.

## 1.10.96

- Add an administrator-only Remote ERP page with connection health, snapshot freshness, bounded 58-object scope, safe diagnostics and a protected owner-entered key field that is never returned.
- Add a disabled-by-default, signed HTTPS snapshot worker that reads only the approved reporting manifest through one consistent database snapshot and excludes credential, finance and security-sensitive columns.
- Require a same-origin custom CSRF header for Remote ERP configuration and manual-run writes, validate all settings, record non-secret audit details and retain the authoritative Vineyard database as the source of truth.
- Keep power/device controls and unrelated services outside the Remote ERP integration.

## 1.10.95

- Reconcile the approved damage assessment with completed harvest lots and keep the measured harvest authoritative.
- Back-calculate a clearly labeled no-damage yield estimate from actual harvested kilograms and each variety's approved loss percentage, while retaining the earlier plans as historical comparisons.
- Keep configured Home Assistant weather entities visible through temporary outages and automatically retry current conditions and forecasts while the Today or Weather page is open.
- Keep the operator manual unchanged because this is a focused weather-recovery and post-harvest damage reconciliation.

## 1.10.94

- Make work-activity creation idempotent for exact two-minute retries so repeated Save taps return the first record instead of creating duplicates.
- Reconcile the two verified Nunzio excavator-work retry copies while preserving the first saved row and an audit trail.
- Keep the operator manual unchanged because this is a focused Quick Entry retry correction.

## 1.10.93

- Treat text-only AI drafts as valid review sources so saving a reviewed work record no longer fails while trying to create a nonexistent file attachment.
- Show the original submitted text in Quick Entry and omit unusable View/Download controls when no source file exists.
- Keep one quiet Home Assistant notice when either soil probe is unavailable; reserve mobile alerts for a sustained two-probe outage and rate-limit them to once per day.
- Use each probe's report time with a 30-minute confirmation window so unchanged moisture values do not look like communication failures.
- Keep the operator manual unchanged because these are focused notification and Quick Entry reliability corrections.

## 1.10.92

- Archive the duplicate white vehicle identity that was incorrectly attributed to Giancarlo and preserve its historical sighting under David's temporary Peugeot rental.
- Build learned vehicle identities from plates or sufficiently specific appearance evidence instead of free-text labels, preventing spelling or tag variations from creating duplicate active vehicles.
- Locate visible plate regions in the untouched full-resolution camera frame and run a bounded enlarged-crop read, retaining characters only at sufficient confidence and never guessing obscured text.
- Learn compatible partial plate patterns across distinct frames of the same confirmed vehicle, promoting a complete plate only when the observed positions agree without conflicts.
- Keep the operator manual unchanged because this is a focused Security registry correction.

## 1.10.91

- Labels offline solar telemetry as a load-and-battery reconstruction instead of implying a direct Growatt measurement.
- Treats the complete power-balance fallback as the commissioned solar source while the malfunctioning Growatt link remains unavailable.
- Keeps the operator manual unchanged; this release only corrects live telemetry labeling and readiness.

## 1.10.90

- Force the Security ledger to bypass browser and ingress caches so Refresh always returns the selected day's current findings.
- Analyze all recurring presence cameras from the manual button, while unchanged frames remain deduplicated before AI use.
- Show visible refreshing, analyzing and completion feedback on mobile so a successful action cannot appear unresponsive.
- Leaves the full-version manual unchanged because this is an operational Security control correction.

## 1.10.89

- Route prospective Sebastiano Tank 39 readings only from his exact one-to-one chat on David's personal WhatsApp, preserving message and reported-sample timestamps separately and verifying each committed observation by readback.
- Add exact-source, deduplicated fermentation-reading writes for Wendy's Apple Messages and current David/Wendy chat or voice dictation without inventing missing temperatures or historical backfills.
- Validate the active wine-lot/container link before recording, require explicit evidence for a non-default tank or lot, and retain transaction audit and integration-event provenance.
- Leaves the full-version manual unchanged because this is a narrowly scoped operational intake correction.

## 1.10.88

- Keep vehicle presence checking active when no fresh camera event arrives by rotating bounded checks across cameras explicitly marked for recurring analysis.
- Add the available Front Gate Doorbell to the security pipeline and retain successful empty-frame checks so unchanged images are not repeatedly analyzed.
- Repair Giancarlo's silver Volkswagen Golf ownership link, register Nunzio's blue Fiat 160 truck, and retain David's recent white Peugeot 4000 wagon rental as inactive historical exclusion data.
- Confirm the currently observed parked Golf without inventing a missed entry time.
- Leaves the full-version manual unchanged because this is an operational presence-detection correction.

## 1.10.87

- Separate estate-grown and purchased fruit in harvest reconciliation while retaining recorded total kilograms and lot counts.
- Expose dated harvest lots, recorded wine-lot litres, tank/container destinations and litre operations in the 2026 MCP harvest report without converting vessel capacity or message snippets into harvest totals.
- Add a source-locked, deduplicated MCP write for prospective Sebastiano tank readings from WhatsApp Business System Account 1, preserving the platform message ID, timestamp and exact source text while defaulting only post-October-16 messages to Grenache T-39 / GRN-2026-02.
- Treat absent grid-import telemetry as unknown rather than zero, and estimate solar power from the live balance only when grid input is explicitly measured.
- Leaves the full-version manual unchanged because these are reporting-source and telemetry-integrity corrections.

## 1.10.86

- Show the registered contract protocol directly in each Atlas parcel detail, including parcel 83/78's Agenzia delle Entrate registration.
- Leaves the full-version manual unchanged because this is an operational parcel-detail correction.

## 1.10.85

- Register and retain the Agenzia delle Entrate receipt for the parcel 83/78 comodato as an official source document.
- Update parcel 83/78 with registration 002876, series 3X, protocol 26100609245919455-000001 and the verified 2 January 2026 through 31 December 2046 tenure dates.
- Keep parcel 83/78 map geometry pending because the registration receipt proves the legal parcel and tenure, not its boundary coordinates.
- Leaves the full-version manual unchanged because this is an operational official-record correction.

## 1.10.84

- Reconcile the Atlas with cadastral record T166480/2026: six official land parcels and two separate building units.
- Restore missing land parcel 83/78 from the official record while leaving its map geometry explicitly unverified.
- Exclude building units 83/94 and 83/95 from land-boundary framing, harvest parcel selection and Sentinel parcel coverage.
- Report verified map coverage as five of six official land boundaries until parcel 83/78 is traced from an authoritative map.
- Leaves the full-version manual unchanged because this is an operational cadastral-data correction.

## 1.10.83

- Prevent legacy estate-map SVG rules from resizing Leaflet's parcel layer and separating boundaries from their labels.
- Label all seven saved parcel boundaries and distinguish the three parcels that contain officially registered vineyard area.
- Keep the authoritative cadastral reference and saved operational drawings clearly separated.
- Leaves the full-version manual unchanged because this is an operational map-rendering correction.

## 1.10.82

- Expose 2027 Agronomy learning state for harvest timing and phenology, including when source-backed phenology history is still missing.
- Prevent current-2026 weather and treatment advice from appearing as a 2027 treatment prediction; future treatment learning remains armed until 2027 field evidence arrives.
- Expand the 2027 Enology outlook with per-variety historical yield evidence, learned L/kg, predicted full bottles, vessel requirements and explicit automatic-learning policy.
- Leaves the full-version manual unchanged because this is an operational forecasting and learning-state correction.

## 1.10.81

- Calculate every future variety from its own weighted, reconciled prior-vintage liters-per-kilogram result.
- Expose the historical kg, finished liters, observed L/kg and equivalent bottle evidence behind each predictive ratio.
- Convert predicted liters to full 750 ml bottles per variety before summing the vintage, preventing fractional leftovers from separate wines from creating an extra bottle.
- Leaves the full-version manual unchanged because this is an operational production-forecast correction.

## 1.10.80

- Show the owner-confirmed 2024 Mamma Fiamma Nerello/Grenache blend as its own historical production series instead of collapsing it into Nerello.
- Reconcile the stale 2024 vintage total to the later source-backed final white and Mamma Fiamma volumes, removing the false unallocated chart segment.
- Include historical fruit receipts and documented completed bottling runs in Production capability while keeping bottled output separate from current tank liquid.
- Record the confirmed 1,176-bottle LBB25 and 2,916-bottle LRB25 2025 finished-wine delivery without duplicating Register inventory.
- Leaves the full-version manual unchanged because these are operational data and production-display corrections.

## 1.10.79

- Require an automatic guest-inquiry signal in the email subject as well as nearby booking and experience language, preventing sales prospecting copy from entering Hospitality.

## 1.10.78

- Tighten automatic guest-inquiry matching so unrelated newsletters cannot qualify from distant, incidental words in their body and footer.
- Preserve exact configured subjects, Gmail labels, and clear nearby booking/tasting language as valid inquiry signals.

## 1.10.77

- Removes an obsolete Hospitality startup dependency on the People editor that prevented guest inquiries from rendering and left “Check Gmail now” unbound.
- Preserves the existing People module's native Hospitality access option and all inquiry, reply and reservation workflows.
- Leaves the full-version manual unchanged because this is an operational Hospitality startup correction.

## 1.10.76

- Refreshes each Fatture in Cloud product's sellable state when its price and stock are synchronized, so newly priced vintages appear in the Register without manual re-entry.
- Keeps current Fatture in Cloud bottle quantities and pending local-sale deductions intact.
- Leaves the full-version manual unchanged because this is an operational Register synchronization correction.

## 1.10.75

- Uses current Fatture in Cloud selling stock, reduced by pending local register sales, as the Finance current-inventory source instead of the December 2025 physical audit.
- Keeps historical physical inventory audits visible in their own list so current selling stock and periodic counts cannot be confused.
- Places labor balances across the full Finance review width so payroll due is immediately visible at desktop and tablet sizes.
- Treats Fatture in Cloud `reversed` installments as settled, preventing paid supplier invoices from reappearing as open payables after synchronization.
- Leaves the full-version manual unchanged because this is an operational Finance display correction.

## 1.10.74

- Adds an audited administrator workflow to inspect and void an incorrect labor-payment ledger entry, then recalculates the invoice balance from the remaining ledger.
- Leaves the full-version manual unchanged because this is an operational payroll repair.

## 1.10.73

- Reconciles labor payment status from the audited payment ledger so a zero-payment invoice cannot remain falsely marked paid and a deposit remains part-paid.
- Shows open labor balances directly beside open Fatture items in Finance instead of hiding payroll only inside the total payable figure.
- Labels inventory quantities and values as dated physical-count snapshots rather than live stock.
- Updates an existing same-day product count when a corrected inventory count is entered, instead of rejecting it as a duplicate and leaving the old number visible.
- Leaves the full-version manual unchanged because this is an operational finance correction.

## 1.10.72

- Allows an audited payroll correction to set or clear an invoice payment due date, including a remaining balance after a partial payment.
- Leaves the full-version manual unchanged because this is an operational payroll patch release.

## 1.10.71

- Retries a vehicle-review save once when Home Assistant's gateway briefly returns 502, 503, or 504.
- Makes confirmed vehicle reviews idempotent so a safe retry cannot double-count the observation.
- Automatically clears routine, unflagged, high-confidence observations of known vehicles while retaining reviews for new, ambiguous, unknown, or flagged findings.

## 1.10.70

- Tracks annual winemaking payments separately from the total service commitment and calculates the remaining balance.
- Includes uninvoiced winemaking balances in Finance open payables without duplicating the full vintage cost.
- Shows winemaking total, paid, and due amounts in both Bottling configuration and the Finance cellar-cost panel.

## 1.10.69

- Restores the missing communications startup binding so Gmail mailbox controls initialize reliably.
- Makes the message dialog self-binding and idempotent, keeping Close, Reply, Forward, and mailbox actions responsive even if another page initializer fails.
- Handles messages without an attachment list safely instead of interrupting the message viewer.

## 1.10.68

- Adds explicit harvest-plan reconciliation evidence to MCP overview and harvest-report responses so a completed proposal never disappears without an explanation.
- Flags a plan marked complete without an estate-harvest lot, and prevents consumers from treating that variety as either completed or still scheduled until it is reconciled.
- Adds a timestamp-aware harvest change validator so recurring briefs can send one short material correction without repeating a full Morning Brief.

## 1.10.67

- Reconciles the completed 2026 Grecanico and Grenache picking records against their obsolete provisional plans.
- Makes recorded estate harvest lots authoritative over forecast dates and quantities in MCP, calendar, briefing, and manager-assistant feeds.
- Automatically closes a working harvest forecast when an estate picking lot is recorded, preventing completed harvest warnings from returning.

## 1.10.66

- Uses the same reconciled per-variety grape-to-wine ratios for the future vintage, enology process, and vessel-capacity forecasts.

## 1.10.65
- Added an automatic next-vintage outlook for crop quantities and variety pick windows using recorded estate forecasts and prior harvest dates.
- Added prior-vintage phenology timing to the future agronomy calendar and per-variety grape-to-wine output and vessel-capacity forecasts to enology.
- Future forecasts are visibly separated from plans and actuals; purchased fruit is never carried forward unless explicitly planned or received.

## 1.10.64

- Draws a visible green marker for each observed solar point, including when only the current reading is available immediately after startup.

## 1.10.63

- Overlays today's observed solar-power evidence on the same timeline as the Solcast P50 estimate and P10-P90 forecast envelope.
- Labels power-balance evidence as reconstructed rather than measured while direct Growatt telemetry is unavailable, so operators can compare production evidence with the forecast without overstating certainty.
- Preserves the observation source and quality in new energy-learning records for audit and later calibration.

## 1.10.62

- Prevents long Fatture in Cloud signed-document URLs from rolling back the complete finance synchronization by expanding the source-document field and normalizing nested URL payloads.
- Retains valid authoritative links up to the defensive storage boundary and safely ignores malformed oversized values while preserving the external document identity.

## 1.10.61

- Reconciles the 2024 red wine as Mamma Fiamma, an owner-confirmed Nerello Mascalese and Grenache blend, instead of attributing all 1,558 kg of red fruit and 881 L of wine to Nerello alone.
- Preserves the combined historical quantities while leaving the component split unknown and excluding the blended vintage from both pure-variety predictive yield ratios.
- Updates the 2024 historical harvest, bottling evidence and audit trail and adds a regression guard against training a varietal profile from a named blend.

## 1.10.60

- Reconciles the variety-yield profile with the live harvest query's `grape_kg` field so received kilograms, predicted liters and observed current L/kg populate correctly in the installed dashboard.
- Adds a regression test using the live query shape and republishes the operator manual and preview pages with the corrected release metadata.

## 1.10.59

- Calculates grape-to-finished-wine yield independently for Grecanico, Grenache/Alicante and Nerello Mascalese instead of applying one estate-wide factor to every variety.
- Learns each predictive L/kg ratio from weighted, reconciled prior-vintage grape kilograms and finished-wine liters, while retaining an explicit estate fallback and optional enologist override.
- Shows received kilograms, measured current liters, observed L/kg, predicted L/kg and predicted liters together across Today, harvest planning, projections, production capability, TV data and bottling planning; purchased fruit is included in production ratios.
- Keeps current tank liquid and must-with-skins occupancy out of the learning set until a vintage is reconciled, preventing transfers or incomplete fermentation volumes from corrupting future planning.

## 1.10.58

- Lets the Today screen render from its fast core dashboard, task and alert data without waiting for the slower live Home Assistant weather inventory and forecast request; weather now fills in asynchronously as soon as it is ready.
- Caps browser read traffic at six concurrent requests so the large set of deferred workspaces cannot saturate the application thread pool and database connections during startup or refresh.
- Keeps versioned assets immutable and preserves all existing dashboard data, controls and background loading while improving interactive response under concurrent use.

## 1.10.57

- Keeps deterministic harvest projections and weather/GDD recalculation active year-round while deferring paid harvest AI until the final 60 days before a plausible harvest.
- Requires a current maturity sample or approved grape laboratory result before paid harvest review can run, so the completed 2026 vintage cannot spend against next year's distant harvest.
- Reuses the harvest AI result until decision evidence changes; routine weather-only refreshes no longer invalidate the paid-review cache, and the AI cost page explains that existing harvest-projection totals are historical usage.

## 1.10.56

- Prevents Gmail intake timeouts by refreshing the recent mailbox from lightweight headers and downloading complete MIME bodies or attachments only for messages that have not already been ingested.
- Limits new full-message downloads to eight per poll so a backlog drains over successive runs without blocking the scheduler, and applies a 30-second Gmail connection timeout.
- Preserves cached mailbox visibility, sender trust, hospitality routing, attachment intake, audit records and automatic retry behavior while eliminating repeated downloads of unchanged mail.

## 1.10.55

- Reconciles the complete operator manual with the current system across vineyard, cellar, laboratory, purchased fruit, hospitality, register, communications, social, weather, energy, dashboards, public publishing, deployment, security and recovery.
- Expands the live administrator documentation registry with the cellar-label gateway and current production, enology, weather, device, communications and approval routes.
- Generates the in-app manual preview from the installed PDF page count instead of a stale hard-coded total, and embeds the complete published release history from 1.6.0 through the current release.

## 1.10.54

- Keeps unchanged GW2000 readings, including the leaf-wetness sensor received
  through GW2000B, live by using Home Assistant's report timestamp rather than
  treating an unchanged value as stale after ten minutes.
- Uses the same report timestamp for the displayed weather-station freshness,
  while continuing to reject unavailable or genuinely stale telemetry.

## 1.10.53

- Advances the public website to the next planning vintage after Grecanico,
  Grenache and Nerello Mascalese all have recorded estate harvests.
- Shows recorded harvests as complete even when an older provisional plan was
  not manually closed, and keeps purchased fruit out of the completion gate.
- Keeps the public website heading synchronized with the vintage selected by
  the live vineyard feed.

## 1.10.50

- Hides empty, retired and out-of-service tanks from the Cellar graphics while
  preserving them in Tank Records, history and physical-capacity reporting.
- Updates the Cellar summary and vessel coloring to use only the occupied tanks
  shown on the graphics page.

## 1.10.49

- Uses the available WhatsApp sender/profile name when a direct chat only has
  an unresolved private device identifier.
- Backfills existing direct-message review cards and keeps confirmed manual
  contact renames authoritative, while leaving group names separate.
- Removes WhatsApp group identifiers from the individual contact list.

## 1.10.48

- Reconciles the three verified Enodoro electronic invoices when Fatture in Cloud stores them as non-detailed expenses with empty product rows.
- Uses live Fatture in Cloud detail rows whenever available and falls back only to verified supplier-invoice evidence tied to the exact invoice number.
- Converts invoice quantities expressed in kilograms to grams correctly before purchase-versus-use reconciliation.

## 1.10.47

- Reconciles the historical Grenache evidence card with Wendy's current note
  confirming 61 crates for the 1,078 kg purchased-fruit intake.

## 1.10.46

- Fixed the production-capability reference migration for MariaDB by using an
  explicit cross join and idempotent insert, allowing the add-on to recover
  cleanly after the earlier partial migration attempt.

## 1.10.45

- Fetches the detailed Fatture in Cloud record for Enodoro purchase invoices when the invoice-list response omits product rows.
- Reconciles the official Enodoro article codes into enology inventory and the purchase-versus-use ledger automatically.

## 1.10.44

- Adds an explicit MariaDB query boundary to the production-capacity scenario seed so migration 205 completes during startup.

## 1.10.43

- Adds an evidence-backed production-capability panel to Harvest and Cellar with actual fruit, measured liquid, full-bottle equivalents, real vessel occupancy and working space.
- Keeps the supplied DOC/IGT quantity scenarios visible but explicitly conditional, alternative and separate from live SIAN entitlement or guaranteed production.
- Reconciles Wendy's current chronology through 10 October, identifies purchased Grenache as physical Tank 39, adds the missing Nerello and Grenache fermentation readings, and preserves unresolved tank, volume and inoculation fields.
- Retains the owner-confirmed 1,078 kg purchased Grenache intake while exposing the 1.55 kg conflict between the notebook's gross/crate-tare arithmetic and stated net total.

## 1.10.42

- Recognizes Enodoro receipts from official article codes and invoice descriptions even when the Fatture in Cloud supplier payload omits or reformats the supplier identity.

## 1.10.41

- Uses an idempotent `INSERT IGNORE` seed for broad MariaDB compatibility during the Enodoro mapping migration.

## 1.10.40

- Makes the Enodoro supplier-mapping seed compatible with the estate MariaDB parser so the purchase reconciliation migration completes during startup.

## 1.10.39

- Reconciles Enodoro cellar-product invoices from Fatture in Cloud into an idempotent, article-code-matched enology purchase ledger.
- Shows purchased, quantified use, unquantified use and calculated balance without overstating inventory certainty.
- Adds copyable current-to-date/year-end recipes for every vintage batch using only recorded product additions in process order.

## 1.10.38

- Removes both estate breaker meters from generator input because they track inverter/output load while the generator is stopped.
- Shows generator input as `0 W` with a clear stopped/unmetered label until a verified generator-only meter is commissioned.
- Prevents false generator power from reducing the offline solar estimate, energy learning, and system status indicators.

## 1.10.37

- Corrects live generator input to use the dedicated generator-main-breaker meter.
- Stops labeling the unrelated Bluetti breaker load as generator power or subtracting it from estimated solar.

## 1.10.36

- Uses the continuous generator-adjusted Baiamonte solar estimate throughout the owner dashboard, live energy balance, solar summaries, operational learning, and WhatsApp power reports whenever direct Growatt telemetry is offline.
- Labels estimated solar clearly instead of showing “Growatt meter unavailable.”

## 1.10.35

- Retries brief Home Assistant Supervisor 502/503/504 hand-offs before reporting Google planning or GW2000 history as failed.
- Bounds each Gmail poll to the 50 most recent messages and one intake analysis so mailbox refreshes cannot monopolize the scheduler.
- Automatically retries one older Gmail intake that failed for a temporary overload, timeout, or rate limit; a successful retry retires the visible error while preserving its audit history.

## 1.10.34

- Classifies purchased fruit separately from estate harvest while including it in all production, cellar, vintage, and TV totals.
- Reports 4,838.38 kg estate-grown fruit, 1,078 kg purchased fruit, and 5,916.38 kg total fruit received, with 1,477.25 kg total Grenache received.
- Keeps vineyard plan completion and parcel yield based only on estate-grown fruit, while purchased Grenache remains a normal traceable cellar lot that can be worked, measured, and advanced through fermentation.
- Reconciles the 2026 vintage charts and TV projections to recorded fruit, adds source breakdowns throughout the UI, and prevents purchased intake dates from replacing estate harvest dates.
- Preserves 406 actual recorded crates in live and TV statistics; loose purchased fruit is not converted into fictitious crates, and only genuinely unpicked estate fruit uses the configured crate-size projection.

## 1.10.32

- Records the separate 1,078 kg purchased Grenache intake from the owner-supplied “Steph Yim’s 1200 plot” source wording, with exact harvest-to-lot-to-vessel traceability.
- Shows the nominal 1,000 L tank as completely full at 6°C in pre-fermentation cold hold without misrepresenting vessel occupancy as a measured liquid-wine yield.
- Records destemming plus tannin and sulfur additions with unknown products and doses left explicitly pending, and schedules the 6 October headspace, measurement, adjustment, and fermentation-start work.

## 1.10.31

- Treats a successful Instagram refresh as a healthy partial Meta update when Facebook post history is blocked by an account permission.
- Keeps the Facebook permission problem visible as a channel warning without incorrectly marking the entire estate integration as failed.

## 1.10.30

- Records successful OpenAI recovery events so earlier credit failures stop appearing as unresolved after API access returns.
- Keeps the Today system-status tooltip compact and directs administrators to the complete audited recovery list.
- Preserves failed intake and subsystem work for a real retry instead of silently discarding it.

## 1.10.29

- Distinguishes the correctly reset monthly AI usage counter from OpenAI provider credit and quota availability.
- Keeps the latest provider error and check time visible after a credit check instead of replacing them with a generic warning.
- Clarifies that the availability check verifies API access but cannot reset or add billing credits.

## 1.10.28

- Removes unused product recommendations and their alternatives from the working recipe as soon as their process gate has passed, while preserving actual additions in recipe history and full evaluations in the prediction audit.
- Adds compact, variety-aware recipe bases for Grecanico, Nerello Mascalese, and Grenache that sequence decisions without forcing a product from every category.
- Enriches the actionable catalog from current official manufacturer sources for EnartisFerm ES181, ZYMAFLORE F83, LALVIN ICV D254, EnartisPro TINTO, and NUTRIFERM ADVANCE, including timing, dose, preparation, variety/style fit, and safeguards against unnecessary use.

## 1.10.24

- Routes WhatsApp approval and rejection commands before AI intake analysis so a manager's decision can never become another approval request.
- Keeps intake approval codes valid for seven days while retaining the 24-hour safety limit for device and process controls.
- Limits approval reminders to two per manager per day, only from 08:00–19:00 Europe/Rome, and excludes generic marketing items and approval-command messages.
- Reuses an open pending approval for seven days instead of producing unnecessary duplicate action records.

## 1.10.23

- Records 10.5 kg Naturalia crystalMUSTGRAPE added to the Nerello during the 30 September evening pump-over.
- Recalculates any remaining alcohol-consistency recommendation from this applied quantity and requires a post-homogenization potential-alcohol result before another correction.
- Keeps yeast nutrition as a separate APA/YAN and fermentation-trajectory decision; the sugar addition does not automatically recommend nutrient.

## 1.10.22

- Reconciles Wendy's current 2026 harvest chronology into exact-lot Grecanico, Grenache, and Nerello records, including corrected readings, rackings, press completion, punch-downs, pump-overs, and harvest labor.
- Updates the active Grecanico and Nerello tank profiles from the latest confirmed Babo and temperature readings so cellar cards, pipelines, WhatsApp history, and digital tags share the same current values.
- Preserves blank and qualitative readings without inventing measurements, retains the confirmed 60 g CLARIL AF and 30 g/hL NUTRIFERM corrections, and records the demijohn sulfur note without inferring its missing unit or product.

## 1.10.21

- Routes Italian L-malic-acid and reducing-sugar laboratory labels into the canonical recipe and chart metrics without a false unmapped warning.
- Replaces the long next-test feed with compact per-lot summaries, expandable reasons, and a dynamic copy-ready laboratory request.
- Adds a dedicated Products used workspace with actual quantities, rates, dates, process positions, product lots, and copy-to-clipboard output.
- Positions a fermentation alcohol correction after completed cellar work when the recommendation is calculated from a later laboratory result.

## 1.10.20

- Retains an enologist-selected repeat nutrient product while clearing its stale quantity until the post-addition APA/YAN result and current fermentation trajectory are available.

## 1.10.19

- Suppresses the alcohol-target panel and all forward catalog decisions after an owner explicitly closes a lot as aging with no further intervention; applied-product history and evidence remain visible.
- Separates alcohol-consistency sugar calculations from yeast-nutrient dosing: sugar changes the demand context but never creates an automatic nutrient addition.
- Summarizes nutrient already used and requires a current APA/YAN plus Babo/density trajectory before recommending more when the latest APA predates a recorded nutrient addition.
- Applies the saved potential-alcohol target to the nutrition context and enforces the one-third sugar-depletion timing guard for routine nitrogen additions.

## 1.10.18

- Links the approved 30 September Nerello Mosto/Vino report to the active lot and uses total projected alcohol—not remaining potential alcohol—as the current recipe basis.
- Shows developed alcohol, remaining potential, residual sugar, and a visible correction explaining which earlier baseline the new fermentation report supersedes.
- Auto-classifies future fermentation-progress panels and auto-links them only when the vintage/variety identifies one unique physical wine lot.
- Restores the Nerello harvest-to-cellar trace so registered source-block context reaches the recipe while unrecorded altitude and soil remain explicitly missing.
- Closes the Grecanico tail lot in a three-demijohn vineyard aging group, releases the old tank, and suppresses future interventions while preserving its applied-product history.

## 1.10.17

- Corrects potential-alcohol adjustment math by suppressing additions when the measured-to-target difference is within the 0.10% operational tolerance.
- Hides rescue nutrients such as NUTRIFERM NO STOP unless a measured fermentation trajectory indicates a sluggish or stuck fermentation.
- Populates recipes with current tank readings, exact-lot laboratory evidence, vessel and volume data, plus variety-level vineyard context when an exact harvest trace is unavailable.
- Adds a concise current-evidence panel to each recipe so the measurements driving recommendations are visible before any product decision.

## 1.10.16

- Adds editable potential-alcohol targets to active wine lots and uses the saved target in alcohol-consistency calculations.
- Adds a current enology decision table for recipe-critical tank and laboratory readings.
- Records the confirmed 400 g NUTRIFERM ADVANCE addition to the Nerello lot without inventing a product rate or stock balance.

## 1.10.15

- Fixes the TV snapshot rotation so scheduled maintenance obtains a genuine Home Assistant/Eufy image instead of renewing the timestamp of its own cached frame.
- Classifies scheduled display-cache responses truthfully, preventing an unchanged picture from being recorded as a fresh capture.
- Reloads the active TV camera page every five minutes while preserving sequential, snapshot-only access with no automatic live streams.

## 1.10.14

- Selects NUTRIFERM AROM PLUS for the next Nerello nutrition round while leaving its quantity dynamic until the next APA/YAN result.
- Adds a direct “Use this product for this step” action to recipe alternatives and supersedes any earlier planned choice for that decision.
- Reconciles the photographed 1 kg AROM PLUS pack and 480 g prior use to 520 g calculated remaining.

## 1.10.13

- Makes recipe sequencing lot-aware: a pending fermentation-nutrition decision now follows fermentation-support products already applied to that lot.
- Places the Nerello recommendation that appeared as Step 4 after the completed TINTO and COLOR PLUS process steps.
- Leaves the normal nutrition-first sequence unchanged for lots without a completed fermentation-support addition.

## 1.10.12

- Fully deletes the erroneous 46 g EnartisPro TINTO event instead of retaining it as cancelled.
- Keeps the correct Nerello additions at 483 g EnartisPro TINTO and 46 g EnartisZym COLOR PLUS.
- Reconciles TINTO inventory and its release audit summary to 517 g calculated remaining.

## 1.10.11

- Corrects the Nerello EnartisPro TINTO total to 483 g from the photographed 16.1 hL × 30 g/hL calculation.
- Cancels the erroneous extra 46 g TINTO event; the 46 g calculation belongs only to EnartisZym COLOR PLUS.
- Restores calculated EnartisPro TINTO stock to 517 g while retaining 204 g EnartisZym COLOR PLUS.

## 1.10.10

- Corrects both 46 g evening pump-over additions—EnartisPro TINTO and EnartisZym COLOR PLUS—from the primary Grecanico white lot to the Nerello lot.
- Removes the incorrect white-wine references and keeps both products in the Nerello fermentation recipe and operation history.
- Preserves the already-correct inventory arithmetic: 471 g EnartisPro TINTO and 204 g EnartisZym COLOR PLUS calculated remaining.

## 1.10.9

- Identifies the pump-over enzyme precisely as EnartisZym COLOR PLUS, lot 250258701, from the owner clarification and Enodoro delivery record.
- Reconciles the supplied 250 g pack with the 46 g application to show 204 g calculated remaining and retires the unresolved enzyme placeholder.
- Repairs the Grecanico product-note migration so the add-on starts cleanly after applying the record.

## 1.10.8

- Records 46 g EnartisZym in the primary Grecanico white during the 27 September evening pump-over.
- Positions the applied enzyme at its actual active-fermentation pump-over stage in the recipe.
- Preserves the obscured EnartisZym variant, package size, product lot and remaining stock as unknown instead of inferring them.

## 1.10.7

- Records 483 g EnartisPro TINTO in the Nerello fermentation from the photographed 16.1 hL × 30 g/hL calculation.
- Records 46 g EnartisPro TINTO in the primary Grecanico white during the evening pump-over and preserves the actual use without changing manufacturer suitability guidance.
- Places pump-over/fermentation polysaccharide additions in fermentation support rather than at the end of the recipe, and updates the photographed 1 kg package to 471 g calculated remaining.

## 1.10.6

- Labels partial Meta refreshes explicitly, including which channel updated and which still needs attention.
- Prevents the Social audit summary from saying all sources are current while any configured channel remains stale.

## 1.10.5

- Refreshes Facebook and Instagram independently so a permission failure on one channel cannot freeze the other channel's posts and audience snapshot.
- Reads Facebook Page-authored content from the least-privilege `published_posts` edge instead of the broader user-content feed.
- Stores per-channel refresh health alongside the cache so a fresh Instagram result cannot make stale Facebook content appear live.

## 1.10.4

- Distinguishes a successful live Meta refresh from cached social data, exposes the actual refresh failure, and makes scheduled refreshes fail visibly instead of silently accepting stale posts.
- Uses the newest accepted official Instagram relationship import for follower and following totals when the Meta snapshot is older or stale.
- Reloads the complete Social view after an import so counts, comparisons, source health and post status update together.

## 1.10.3

- Adds a direct Skip this step action to active guided-recipe cards without an approval gate.
- Removes skipped recommendations from the active recipe and keeps them collapsed in a reversible Skipped recipe steps section.
- Records skip and restore decisions as auditable lot events so recipe recalculation preserves the enologist's choice.

## 1.10.2

- Reconciles the duplicated Grecanico crystalMUSTGRAPE history into one authoritative 10 kg addition, retaining the fuller 17 September record and removing the later duplicate.
- Rejects exact same-day applied-addition duplicates by product, quantity, unit and product lot unless the operator explicitly identifies a genuinely separate repeat dose.

## 1.10.1

- Prevents any exact product already recorded as applied from appearing again as a separate current or future catalog suggestion.
- Removes the duplicate NUTRIFERM AROM PLUS card while preserving the authoritative applied nutrient event in the recipe timeline.

## 1.10.0

- Treats primary yeast inoculation as a completed one-time recipe gate once an applied yeast event exists.
- Keeps the actual yeast application in the recipe timeline while removing duplicate current, alternative and future yeast suggestions for that lot.

## 1.9.99

- Shows yeast rehydration-water temperature, mixing/rest directions and pre-inoculation acclimatization prominently in every guided recipe yeast step, including already-used products.
- Separates the fermentation-tank target from the much warmer yeast hydration-water instruction and requires water, slurry and must temperature checks.
- Uses exact product-protocol temperatures when available and refuses to substitute a generic temperature when the current product sheet has not supplied one.

## 1.9.98

- Corrects the Grenache inoculation record: EnartisFerm D20 was prepared with 5 L water and two spoonfuls of table sugar for yeast support; NUTRIFERM AROM PLUS was not used in this lot.
- Removes the erroneous Grenache nutrient event and recipe/history entry without changing AROM PLUS records for any other wine lot.

## 1.9.97

- Confirms EnartisFerm D20, EnartisTan ROUGE and NUTRIFERM AROM PLUS as products used in the 2026 Grenache.
- Reconciles D20 with Wendy's existing 180-quantity yeast record without inventing its missing unit, and preserves the unreported tannin and nutrient quantities as pending.
- Places all three products in the Grenache cellar history and guided recipe while leaving product lots, exact application times and remaining inventory explicit.

## 1.9.96

- Stores the crystalMUSTGRAPE cellar event using the event table's supported `other` type while retaining its catalog treatment classification and recipe role.

## 1.9.95

- Stores the BLANCO application in the cellar event table's supported `other` type while retaining its catalog classification as a fermentation-stage yeast derivative.

## 1.9.94

- Confirms the photographed CLARIL AF, EnartisFerm ES181, crystalMUSTGRAPE, NUTRIFERM AROM PLUS and EnartisPro BLANCO as products used in the 2026 Grecanico white wine.
- Retains the known 500 g yeast, 10 kg enrichment and tank-specific CLARIL quantities while leaving unreported nutrient and BLANCO quantities explicit.
- Places beginning-fermentation yeast derivatives with yeast support instead of late aging products.

## 1.9.93

- Corrects the Grecanico cellar history: the fruit went directly to the soft press without destemming, followed by must fining, first racking and alcoholic fermentation.

## 1.9.92

- Places the recorded Grecanico CLARIL AF additions in the post-soft-press, pre-first-racking must stage instead of generic late-stage fining.
- Records the cellar sequence: direct soft press without destemming, must fining, first racking, then alcoholic fermentation.

## 1.9.91

- Shows evidence-supported future products in the main guided recipe until their process gate passes.
- Removes passed, unused recommendations from the visible recipe while preserving every recorded product that was actually applied.

## 1.9.90

- Preserves recipe step order `0`, keeping recorded pre-step additions ahead of the numbered winemaking stages.

## 1.9.89

- Adds a dynamic temperature plan to every guided recipe using wine color, process stage, style target and the latest tank reading, with per-step temperature guidance and twice-daily active-fermentation checks.
- Learns the median comparable estate application rate for the same product and wine color, then constrains the suggested amount to the verified manufacturer minimum and maximum.
- Shows the selected rate, manufacturer range and learning evidence count together so the operational quantity remains transparent and auditable.

## 1.9.88

- Keeps an explicitly recorded pre-step-one cellar addition ahead of the numbered recipe sequence instead of reclassifying it by the product's default role.
- Shows the Nerello EnartisTan Rouge addition as `Pre-step 1` while leaving standard tannin recommendations unchanged for other lots.

## 1.9.87

- Keeps a completed harvest's legitimate zero remaining quantity instead of treating it as missing and doubling the recorded crop in downside, working and upside scenarios.
- Adds a completed-vintage regression check so all scenarios reconcile to the actual harvested kilograms and crates when no fruit remains.

## 1.9.86

- Repairs the official LAFFORT preservation-range URL after the manufacturer renamed it to `preservatives`, allowing all 18 product ranges to refresh instead of leaving the catalog sync partial.

## 1.9.85

- Turns the scheduled Nerello APA/YAN retest into a visible provisional first-third nutrition step before two progress readings exist, while waiting for APA, potential alcohol and Babo/density progress before calculating a correction.
- Keeps the already-applied 480 g NUTRIFERM AROM PLUS event authoritative and prevents the provisional plan from implying that the original addition should be repeated.

## 1.9.84

- Audits the live enology recipe engine so operational counts reflect one concise decision per cellar purpose rather than every comparable manufacturer protocol.
- Keeps already-applied products in their correct recipe position without immediately resurfacing duplicate, unsupported bench-trial placeholders.
- Defers MLF and filterability products until the appropriate post-fermentation stage and stops treating red must fermenting on skins as a white-must NTU control case.
- Updates the winemaking overview to count actionable recipe steps and required recipe inputs while preserving the full catalog behind each product-comparison dropdown.

## 1.9.83

- Uses a fixed-ID idempotent insert for the Nerello APA/YAN request, eliminating MariaDB ambiguity from the joined insert path.

## 1.9.82

- Qualifies the existing APA request status fields in the MariaDB upsert so the immediate Nerello test request installs atomically.

## 1.9.81

- Confirms 480 g NUTRIFERM AROM PLUS was applied to the approximately 1,600 L Nerello must at 30 g/hL and records the observed addition rate in the guided recipe.
- Reconciles approximately 520 g remaining nutrient stock and schedules an immediate APA/YAN test whose result will refresh the nutrition adjustment without repeating the original dose.

## 1.9.80

- Records the active Nerello tank at approximately 1,600 L of must, allowing the system to show the observed Q GRACE rate as 31.25 g/hL while leaving the unknown vessel identity explicit.
- Fixes MariaDB compatibility for the new photo/receipt-backed inventory upserts so the add-on starts and applies the Enartis records cleanly.

## 1.9.79

- Resolves the photographed/receipted Nerello yeast as EnartisFerm Q GRACE, links its official 20–40 g/hL product guidance, and replaces the temporary unresolved yeast identity.
- Reconciles the Q GRACE receipt quantity (three 500 g packs / 1.500 kg), today’s 500 g addition, lot L530283, and the remaining two packs / 1.000 kg balance.

## 1.9.78

- Records the 26 September Nerello inoculation with 500 g EnartisFerm yeast and NUTRIFERM AROM PLUS nutrient, preserving the exact strain, nutrient quantity, product lots and exact time as pending instead of guessing.
- Adds the photographed Enartis delivery to the cellar catalog, including projection-ready NUTRIFERM AROM PLUS label dosing, EnartisPro TINTO stock, COLOR PLUS delivery evidence, and unresolved covered yeast/enzyme variants.
- Moves the live Nerello lot into fermentation and keeps the used products in their correct recipe stage.

## 1.9.77

- Expose the complete harvest scale chain in the operational API and harvest screen, including lot code, gross weight, crate tare, net fruit, crate-average weight and reconciliation status.
- Make the completed Nerello harvest visibly reconcile 2,389 kg gross to 2,139.6 kg net instead of showing only the final weight.

## 1.9.76

- Reconcile the completed 25 September Nerello Mascalese harvest as 172 crates, 2,389 kg gross, 249.4 kg crate tare and 2,139.6 kg net fruit, replacing the pre-harvest estimate with actual evidence.
- Start the separate Nerello cellar lot and record destemming, the photographed EnartisTan Rouge addition, and the overnight 15 °C hold without inventing the unreported tannin quantity, product lot, vessel or must volume.
- Keep confirmed applied products in the guided recipe even when their quantity is still missing, clearly labeling the traceability gap instead of presenting a projected dose as the amount used.

## 1.9.75

- Collapse a disconnected Eufy companion into one bridge-level notice instead of creating individual and grouped hardware alerts for every retained camera entity.
- Resolve stale per-camera and area alerts while bridge availability is untrusted, then resume normal 15-minute hardware-fault detection after the bridge reconnects.

## 1.9.74

- Show the observed whole-tank g/hL rate beside every applied gram- or kilogram-based winemaking addition while keeping that actual cellar rate distinct from the manufacturer's general product range.
- Record the confirmed pre-racking CLARIL AF additions as 60 g in the 275 L small Grecanico lot and 233.41 g in the 1,069.8 L primary Grecanico lot, both at the same observed 21.82 g/hL rate.

## 1.9.73

- Confirm the Nerello Mascalese harvest for the morning of September 25, 2026 and preserve the time window in the audited harvest plan.
- Keep provisional harvest estimates recalculating from current weather, laboratory and prior-vintage evidence; only confirmed, held or active schedules remain fixed.
- Prevent expired unscheduled estimates from appearing as past dates on Today, and distinguish Scheduled from Estimated and Recalculating states.

## 1.9.72

- Remove the legacy per-section recipe cap so no evidence-supported fining, tannin, nutrition or acid-balance decision can be omitted; the recipe remains concise by selecting only one primary product per decision.

## 1.9.71

- Correct the release 1.9.70 tannin-protocol migration to join product classification through the enology catalog, allowing startup and the complete lab-driven recipe migration to finish.

## 1.9.70

- Automatically use reviewed lab reports when the variety and primary/small/final or tank identity unambiguously match a wine lot, while keeping ambiguous variety-only reports as visible link candidates.
- Keep the complete lab-supported batch plan across process stages so white clarification, red tannin, nutrition and tartaric-acid decisions cannot silently disappear when their immediate timing window changes.
- Add focused phenolic tests for red tannin decisions and tartaric-acid testing for acid-balance and stability decisions; every new reviewed report now recalculates the recipe and its suggested additions.

## 1.9.69

- Redesign the managed kiosk home view around the kitchen display with a prominent clock, date, live estate weather, and direct overhead and sink light controls.
- Surface read-only security, gate-motion, refrigerator, and dishwasher status without exposing accidental tap actions.
- Keep the compatibility kiosk dashboard aligned with the same home-screen layout.

## 1.9.68

- Replace the scattered product list with a four-stage guided batch recipe that always includes inoculation and yeast-support planning without forcing an unnecessary additive.
- Save a fresh-and-aromatic to structured-and-age-worthy style target per real lot or pre-harvest variety plan and use it to rank the primary product while leaving laboratory and product-sheet quantity calculations unchanged.
- Keep one evidence-supported primary recommendation per decision, preserve used products in their correct process position, and place other manufacturers behind a focused alternative comparison.

## 1.9.67

- Turn reviewed pre-harvest grape chemistry into a live quantity plan using the current damage-adjusted production forecast and configured grape-to-wine yield.
- Propose a non-reserving vessel allocation from current working tank capacity and recalculate additive quantities from the projected batch volume until received measurements replace it.
- Suppress the misleading density-trajectory prompt before fermentation begins and label every forecast quantity and vessel as projected.

## 1.9.66

- Limit phone-width weather graphs to five time-axis ticks so labels remain visually separated.

## 1.9.65

- Use compact time-axis labels in weather graphs so dates remain readable on phone-width screens while exact timestamps stay in the measured summary.

## 1.9.64

- Keep graph loading and no-data placeholders hidden once a weather series has loaded, including on the mobile dark theme.

## 1.9.63

- Make every measurable GW2000 weather card open a mobile-friendly graph backed only by stored observations.
- Add 24-hour, 48-hour, and 7-day ranges with latest reading, measured range, timestamp, units, and explicit no-data handling.

## 1.9.62

- Reject Ecowitt weather and soil states older than ten minutes so a communication lapse cannot be recorded as a current vineyard observation.
- Add explicit soil-probe communication health to the managed Vineyard Overview dashboard.
- Notify once when soil-probe communication fails and once when it recovers, without recreating dismissed alerts while the fault remains unchanged.

## 1.9.61

- Add the live GW2000B leaf-wetness reading, its recorder history, and its battery voltage to the managed Vineyard Overview and iPad weather dashboards.
- Add a dedicated 48-hour leaf-wetness history chart for canopy and disease-pressure review.

## 1.9.60

- Keep GW2000 leaf-wetness auto-discovery from mistaking the companion battery-voltage entity for the wetness percentage when the sensor is received through a second gateway.

## 1.9.59

- Normalize the local Tuya generator series from kW to W in the live Electricity chart so generator input and estate load share one readable scale.
- Finish the native Home Assistant Energy cleanup with concise device names and valid fan and pressure-pump energy meters.

## 1.9.58

- Classify a router's per-port online-detection setting as switching telemetry so a disabled secondary-port probe cannot contradict the healthy Internet-link sensor or create a false critical router outage.

## 1.9.57

- Stop optional or unavailable network telemetry and unused router LAN ports from appearing as critical WAN outages; show missing data as an amber coverage state while preserving real disconnects as red.
- Make the live integrity audit discover the running add-on address automatically and use the current year instead of fixed deployment values.
- Correct the estate energy source mapping so the local Tuya Bluetti entity represents the physical generator breaker, while the separately named Generator Main Breaker remains identified as the inverter circuit.
- Add a clearer live-electricity dashboard with separate solar, generator, inverter, estate-load and battery-flow readings.

## 1.9.56

- Normalize the operational grape total to three decimal places so the API, Today screen and projection charts expose the same exact value without a binary floating-point artifact.

## 1.9.55

- Make recorded harvest the authoritative floor for current-vintage projections, preserving actual crate counts and applying scenario ranges only to fruit that remains unpicked.
- Use the configured planning crate size for projected fruit instead of a hard-coded 15 kg divisor, while clearly separating projected crates from received crates.
- Add a live Today view of harvested kilograms and crates, remaining varietal quantity, measured cellar liters, picked-fruit wine equivalents and the working finished-wine outlook.
- Reconcile current-year scenario, variety, allocation and multi-year charts to the same recorded-plus-remaining operational basis.

## 1.9.54

- Turn every ingested laboratory report into automatic decision support with normalized measurements, current-vintage movement, prior-vintage context, harvest implications, missing evidence and the next checks.
- Interpret APA/YAN by red- or white-fermentation context while keeping nutrient additions, harvest confirmation and cellar actions under explicit human or enologist control.
- Show the summary on the latest-report panel and inside each laboratory sample, while retaining the original report values and audit trail as authoritative evidence.

## 1.9.52

- Recommend a supported yeast strain without waiting for repeated YAN/APA testing; one valid YAN/APA result is sufficient for the nutrition decision and rate refinement.
- Keep missing chemistry as visible yeast-plan guidance instead of blocking the strain recommendation.

## 1.9.51

- Keep laboratory-supported pre-harvest recipe steps visible when received fruit weight or must volume is the only missing quantity input.

## 1.9.50

- Build a visible, non-persistent pre-harvest winemaking process from the latest reviewed grape chemistry when the variety has not yet entered a physical cellar lot.
- Carry YAN/APA, potential alcohol and the complete maturity panel into the recipe plan while keeping exact quantities and addition recording pending until received fruit weight or must volume exists.

## 1.9.49

- Retry the Vineyard North fixed-view watch five minutes after a transient RTSP/P2P failure instead of suppressing recovery for the normal one-hour capture interval.
- Add a targeted visual-watch refresh for operational recovery without rerunning the full camera-awareness pipeline.

## 1.9.48

- Let an operator start a batch-specific laboratory request directly from the necessary-tests list; a scheduled or sampled YAN/APA test immediately opens a provisional yeast and nutrition plan, then resolves the exact dose when the result arrives.
- Restrict the working recipe to products supported by current-vintage measurements, grape fit, fermentation trajectory, exact-lot laboratory evidence, or an active laboratory plan instead of filling product categories.

## 1.9.47

- Make BF/BT tank-name normalization idempotent so repeated imports, service restarts and power cycles never duplicate the primary- or small-tank qualifier.

## 1.9.46

- Identify the laboratory's Grecanico BT series as the primary tank and BF series as the small tank, while retaining both original codes and keeping the physical sample series separate.

## 1.9.45

- Normalize Italian and English laboratory matrix wording into the canonical sample type, while preserving BF/BT and process qualifiers as distinct physical sample variants.
- Keep every laboratory's original sample label unchanged in the audit field while presenting consistent variety-first English labels in selectors, comparisons and projection pipelines.

## 1.9.44

- Restore every estate utility dashboard to the Tuya Local switch and metering entities so critical circuits no longer depend on cloud entity IDs.
- Accept a plain WhatsApp `Approve` or `Reject` when exactly one manager approval is pending; ambiguous replies remain read-only and ask for the six-digit code.
- Make WhatsApp laboratory approval ingest the complete report, retain every sample and result, and queue the harvest projection refresh instead of only changing the inbox status.
- Send bounded WhatsApp reminders for review-ready and overdue intake items to configured managers, with actionable codes, a three-item pass limit, and a twelve-hour cooldown.

## 1.9.43

- Show Battery 3 as a prepared Modbus address 3 slot before installation, alongside the two active Felicity packs.
- Automatically include the third pack in live bank status and reserve calculations after the battery monitor activates it.
- Use the monitor's live nominal bank capacity so energy forecasts increase from 10.24 kWh to 15.36 kWh without manual reconfiguration.

## 1.9.42

- Keep every recorded product addition in the full lot recipe after its stage has passed, positioned in process order and labeled with its actual quantity, application time, product lot and recorder alongside the current recommended steps.

## 1.9.41

- Replace manufacturer-sized enology recipes with a short, ordered cellar plan that selects one exact product per purpose and keeps every applicable cross-manufacturer option in a step-level comparison dropdown, regardless of cellar stock.

## 1.9.40

- Keep Admin and other read-only operational pages available during a transient Home Assistant Supervisor 502 by returning the last state snapshot, or an empty degraded snapshot before the first successful read, instead of raising a page-wide 500.

## 1.9.39

- Move the Bluetti main-breaker and kitchen pressure-water controls to their healthy Tuya cloud entities; redundant failing Tuya Local entries are retired from Home Assistant with registry backups retained.

## 1.9.38

- Show the crystalMUSTGRAPE alcohol-consistency calculation directly in the winemaking recipe and prediction views, including current-to-target projection, prior additions, post-addition retest guidance and a non-blocking compliance warning.

## 1.9.37

- Follow the audited Eufy rename for the fixed vineyard analysis fallback: `camera.vineyard_north_2` is Vineyard North, while `camera.vineyard_north` is now Main Parking.

## 1.9.36

- Keep the last accepted cistern reading when the Home Assistant state feed times out, with a specific recoverable alert instead of a failed processing job.
- Route the overview hot-water control to the working cloud Tuya entity and prepare retirement of the broken duplicate Tuya Local entry.
- Cache the large read-only Enology dashboard briefly, invalidating it immediately after every enology write.
- Add a transparent alcohol-consistency calculation for split lots using the documented crystalMUSTGRAPE conversion, verified volume, current potential alcohol, target, prior additions and an explicit compliance warning.
- Correct the live lab duplicate-code audit so blank sample codes are not reported as duplicates.
- Persist the confirmed 2026 vintage on five first-year must samples without auto-approving their scientific results.

## 1.9.35

- Renamed the last winemaking “blocked gates” summary to plain-language missing inputs so technical measurements are not mistaken for approval steps.

## 1.9.34

- Removed the last approval-gate wording from the Winemaking workspace and made its direct operator workflow explicit.
- Reframed the product library as lot-data-driven recommendations while retaining visible technical inputs and traceability.

## 1.9.33

- Make authenticated enology operators authoritative for process stages, additions and active lot profiles without a second role-based approval gate.
- Add purpose-specific working-dose recommendations, whole-batch quantities, dose rationale and one-click prefilled planning across prediction and manufacturer-recipe views.
- Keep safety-critical input checks for missing volume, unsupported units, product lots and required bench trials while presenting them as actionable missing data rather than approval queues.
- Correct Nutriferm Special to its official 30–40 g/hL inoculation use, include its approximate YAN contribution, and keep the distinct stuck-fermentation starter use out of whole-tank arithmetic.
- Add recommended next actions throughout the winemaking workflow and route Brettanomyces evidence into the post-fermentation laboratory pipeline.

## 1.9.31

- Recalibrate automatic cistern vision for the repositioned centered camera view and retire the old diagonal corner-view geometry from prompts and operator guidance.
- Use the owner-confirmed approximate 80% new-view reference as the first physical anchor for subsequent camera comparisons.

## 1.9.29

- Start a new cistern calibration epoch after the internal camera was repositioned, preventing old-view estimates from being treated as current water evidence.
- Plot only physically calibrated, confidence-qualified water readings on a true time axis; retain legacy estimates for audit without drawing false fills or drawdowns.
- Show the last accepted reading separately from the latest pipeline attempt and expose why a camera frame was not accepted.
- Restrict the water equipment list to hydraulic measurements and controls instead of camera settings and unrelated battery-flow entities.

## 1.9.26

- Add seven current Enartis products and convert twenty additional LAFFORT products into unit-safe, purpose-specific projection candidates using official manufacturer sheets.
- Expand recipe coverage across white and red yeasts, clarification enzymes, measured nutrition, MLF support, fining, tannins, mannoprotein programs and post-fermentation microbial control.
- Keep the new quantities enologist-controlled with exact-lot laboratory gates, stage checks, bench trials, contact-time checks and separate dose bases for fruit, must and finished wine.
- Recognize Brettanomyces laboratory results for the corresponding evidence-gated post-fermentation decision pipeline.

## 1.9.25

- Recover older Instagram images from the current public embed document when Meta's Graph response still contains an expired CDN signature, then persist the working image in Baiamonte's local media cache.

## 1.9.24

- Serve Instagram post thumbnails through an authenticated Baiamonte media endpoint instead of Instagram's retired permalink `/media/` shortcut.
- Persist successfully fetched Meta images locally so older posts remain visible after temporary CDN URLs expire, with a safe branded fallback when Meta cannot refresh an image.

## 1.9.23

- Balance the desktop and tablet Admin submenu into two intentional seven-column groups, keeping communication tools together and starting security/system tools on a clean second row instead of leaving TV orphaned.
- Preserve a single evenly justified Admin row on wide desktop displays and the existing two-column mobile menu.

## 1.9.22

- Prevent company, cellar-manager and grape-history writing from clipping on short cellar tablets by reserving taller detail cards, allowing contact lines to wrap and giving longer legal text a wider column.

## 1.9.21

- Separate the cellar container illustration and large percentage into reserved tablet-layout columns, with additional side clearance so values such as 42.3% no longer overlap the vessel or clip against its card.

## 1.9.20

- Render the essential cellar tank label directly in the initial page so older tablets still show level, liters, capacity, wine, vintage, stage and readings when their JavaScript enhancement or service-worker refresh fails.
- Keep the existing live charts and detailed legal label enhancement when the tablet browser is healthy, with a new display cache version for immediate rollout.

## 1.9.19

- Keep an explicitly assigned pre-press wine lot visible on cellar labels and dashboards when its eventual liquid volume is not measured yet, instead of suppressing its lot and laboratory context.

## 1.9.18

- Add a lightweight two-second live revision watch to every cellar tablet, refreshing the full label immediately when web, WhatsApp or manual temperature/Babo readings change while retaining a 30-second recovery refresh.
- Avoid repeated full-payload queries and screen repainting when nothing changed, with a slower hidden-tab cadence and offline-safe fallback.
- Merge trusted current SG, Brix and pH values into the matching trend point so the upper charts and lower readings agree, and link the exact 2026 Grenache lot to M-01 without misrepresenting pre-press occupancy as juice volume.

## 1.9.17

- Tie the cellar-label service-worker cache directly to the served asset release so installed tablets cannot keep the old four-reading shell after an update.
- Refresh both physical labels to show Babo alongside temperature, density, Brix and pH, and replace the generic Mustalone tank symbol with a wide open-top food-grade fermentation-vat silhouette.

## 1.9.16

- Preserve the retired `T-03` setup placeholder under an explicit archive identity, then assign `T-03` to the owner-confirmed physical Tank 3 without changing its lot, history or permanent digital-label URL.

## 1.9.15

- Reconcile the large 2026 white vessel to its physical `T-03` / Tank 3 identity and standardize all three current-vintage digital-tag names without changing their stable database ids or label URLs.
- Force cellar tablets onto the current five-reading label layout so temperature, Babo, density, Brix and pH refresh together from the latest trusted values.

## 1.9.14

- Fill safe digital-tag vintage and wine-stage defaults from the assigned vessel record when legacy lots lack a linked season or exact legal-profile phase.

## 1.9.13

- Remove the obsolete blend-plan fallback that interrupted kiosk rendering and identify the current program as separate varietal vinification.

## 1.9.12

- Restore live kiosk rendering on older display browsers, report bounded client render errors to the add-on log, and keep automatic release reloads working after deployment.
- Feed digital tags from the latest non-null cellar observations, including temperature, Babo, density, Brix and pH, instead of showing blank manual-profile fields.
- Standardize digital-tag titles as `code · name` and add dedicated open-top Mustalone artwork on the physical tank display.

## 1.9.11

- Make the kiosk connectivity probe return success, publish the running release in its data payload, and reload the page automatically when deployed assets change.
- Limit camera outage alerts to the actively configured kiosk and cistern cameras so retained retired aliases remain auditable without creating false operational warnings.

## 1.9.10

- Render newly fetched kiosk data immediately while the Today page is paused instead of buffering it indefinitely until page rotation resumes.
- Use the same preferred human harvest-plan selection on the kiosk as the operational dashboard, preventing an obsolete forecast date from replacing the owner-approved Nerello working date.

## 1.9.9

- Accept Home Assistant's root `HEAD /` availability probe so Supervisor reports the running add-on as healthy instead of marking successful API service as an error.

## 1.9.8

- Normalize laboratory measurements into canonical enology units, enforce plausible ranges, and prevent incompatible or ambiguous results from unlocking additive quantities or stage gates.
- Automatically map new laboratory analyte names and units with AI, retain the original reported result, reuse validated mappings on later reports, and keep uncertain mappings visible but operationally quarantined.
- Preserve and graph every numeric laboratory result, route a broader professional wine-analysis registry, show unmapped analytes explicitly, and correctly share multi-lot laboratory identity in charts.
- Align persisted and detailed cellar stages—including malo, pressing, settling and stabilization—with next-test and product-decision pipelines, remove duplicate near-dry test recommendations, and strengthen must and post-fermentation evidence gates.
- Preserve prior tank chemistry during partial web or WhatsApp updates, display the latest non-null value for each field, and anchor Babo progress to the first accepted reading instead of a later maximum.
- Enforce product protocol process stages, bulk-load lot evidence, deduplicate unchanged prediction snapshots, and render heavy laboratory and vintage charts only when their workspace is open.

## 1.9.7

- Show every laboratory test necessary for the current wine-lot decision rather than applying an arbitrary numeric limit; continue suppressing irrelevant, premature and freshly completed tests.

## 1.9.6

- Show manual temperature, Babo and reading time directly on Cellar and Enology tank cards, preserve Babo in web-entered history, and expose calculated Babo progress alongside exact-lot potential alcohol, YAN/APA and turbidity.
- Resolve shared must reports through the laboratory sample-to-lot link table so primary and final-press fractions receive their authoritative laboratory evidence and dependent additive predictions.
- Route NTU/turbidity, catechins, Brix and the complete recognized enology analyte set into their relevant testing stages and unit-safe current-vintage and year-over-year charts, with source-report drilldown from chart points.
- Add a dynamic premium-wine laboratory panel capped at three decision-relevant next tests per lot; stage, fermentation progress, wine color and exact-lot result freshness control what appears and when.

## 1.9.5

- Replace the generic quantity-waiting additive cards with an enologist-controlled, lot-specific full batch recipe using recorded cellar products, current volume, exact-lot labs and fermentation stage.
- Use dated Babo readings as fermentation-progress evidence when density is unavailable, recommending first-third nutrition only in its active window and keeping NUTRIFERM NO STOP conditional on a supported sluggish or stuck trajectory.
- Correct EnartisZym RS(P) timing to post-press juice settling, retain official whole-batch dose ranges and directions, and distinguish recommended, planned, applied, upcoming, passed and not-indicated states without repetitive review-required labels.
- Add recipe and alternative-manufacturer dropdowns for direct product-plan comparison, link technical sheets inside the recipe, and refresh the active winemaking recipe automatically as new labs or tank readings arrive.

## 1.9.4

- Show available YAN/APA values inside the selected wine-lot view instead of reducing unlinked variety-matched reports to `link_required`.
- Add audited many-to-many laboratory-sample links so one representative must sample can support multiple separated wine fractions; link the Sept. 11 Grecanico must APA result (124 mg/L) to both the primary and final-press lots per owner confirmation.
- Add exact-lot linking controls for reviewed must and wine reports while keeping nutrient dosing blocked until that explicit relationship exists.

## 1.9.3

- Make the grape dashboard’s displayed plan date and status use the same preferred, owner-protected harvest plan as its recommendation, eliminating an obsolete minimum scheduler date from the Nerello row.

## 1.9.2

- Corrected harvest-date fusion so sparse, low-confidence historical lab comparisons stabilize rather than overpower the weather/GDD model, and protected the owner’s September 23 Nerello Mascalese working plan.
- Added automatic canonical ingestion for complete laboratory reports received from trusted email senders and authorized WhatsApp intake, retaining the original source and audit trail while routing ambiguity to review.
- Removed Fatture in Cloud purchases and zero-value evidence from labor queues, merged duplicate 2026 harvest crews, and added the source-backed Giancarlo labor/service reconciliation without inventing rates or payment status.
- Removed the obsolete Today-page crate-production card and made the harvest list prefer the approved operational recommendation.

## 1.9.1

- Add dedicated Mustalone artwork to cellar tank cards and tank management, using the real vessel name so M-01 renders as its squat, open-top food-grade fermenter while retaining its existing database classification.
- Preserve liquid-level and fermentation-stage animation inside the Mustalone silhouette, including the recorded 90% occupancy view before pressing.

## 1.9.0

- Replace the active Grenache/Nerello crate-mixing workflow with independent Grecanico, Grenache and Nerello Mascalese production planning across harvest, projections, TV, imports and WhatsApp.
- Reconcile the 2026 cellar to the three real lots: primary Grecanico, Grecanico tail fraction and Grenache; merge explicit stage progress, remove two obsolete planning lots and exclude their seven pre-harvest test readings from kinetics.
- Record the 500 L Mustalone at approximately 90% occupancy (about 450 L including skins), with pressing planned for 16 September and pressed-juice quantity explicitly pending measurement.
- Split the large Winemaking workspace into Process Workflow, Testing & Charts, Additions & Recipes, and Product Catalog sub-views while keeping the selected wine lot in context.
- Preserve historical blend-era migrations as audit evidence while removing current endpoints, forms, calculators, navigation and live planning dependencies.

## 1.8.9

- Route Manager and Reporter WhatsApp text notes and voice-note transcripts through the deterministic tank command path before freeform AI, so natural tank updates are audited, saved, and pushed into enology predictions.
- Accept natural English and Italian requests for tank lists and recent Babo/temperature history, including common transcriptions such as `T 44`, `T dash 44`, and `T trattino 44`.
- Resolve physical labels such as “tank 3” against the live tank registry while preferring exact system codes such as T-44; ambiguous labels are rejected rather than guessed.
- Keep writes safe by requiring an explicit tank reference and a labeled Babo, temperature, or volume value; casual tank discussion is never stored as a reading.

## 1.8.8

- Import Wendy's complete 2026 Grecanico and Grenache harvest/cellar note as durable source evidence, including photographed gross weights, explicit crate tare, reconciled net weights, crew windows, transport, press, racking, yeast-preparation and sampling instructions.
- Add the dated Grecanico and Grenache Babo/temperature series and punch-down events to the exact wine lots, preserving date-only or approximate-time evidence labels instead of inventing precision.
- Record the owner-confirmed 15 September readings: small white Tank #44 at Babo 2.2 and 26°C; big white Tank #3/T-06 at Babo 12.2 and 18°C.
- Schedule separate catechin and NTU evidence requests for Tank #3 and Tank #44, retain ambiguous quantities verbatim, and do not mark unconfirmed preparation or racking instructions as completed.

## 1.8.7

- Add 20 official-source decision products and 21 purpose-specific protocols from Lallemand Oenology, Perdomini-IOC, Oenobrands and Enartis; retain the complete synchronized LAFFORT catalog already in the system.
- Add laboratory-gated decisions for malolactic inoculation, must clarification, lees aging, traditional-method tirage and pre-bottling sensory/stability trials.
- Extend manufacturer recipe comparison to wine bacteria and stabilizers while keeping exact rate, sachet coverage, trial results, local-rule review and enologist approval as explicit blockers.
- Store official product and technical-sheet links and avoid treating prestige or marketing claims as evidence of lot suitability.
- Let Manager and Reporter WhatsApp users save Babo and temperature with a compact message such as `T-06 16.9 18.4`, bypass a stale generic form, and receive the three latest readings immediately after each save; `LAST T-06` retrieves recent history directly.

## 1.8.6

- Add the purchased ENARTIS and ENODORO cellar products, visible inventory evidence, official technical-sheet links, verified preparation directions and product-specific laboratory/bench-trial gates.
- Add full-batch recipe views for every catalog manufacturer plus a clearly qualified best-evidence-fit comparison based on current lot evidence and recorded cellar stock, never automatic product approval.
- Recalculate yeast, enzyme, nutrient, tannin, fining and acidification quantities from the current verified liquid volume or fruit weight while blocking decisions that lack exact-lot laboratory evidence, a required bench trial, legal review or enologist approval.
- Add authenticated Manager and Reporter WhatsApp commands to list tanks, record exact-code Babo, temperature and volume readings, and retrieve the last 1–14 days of timestamped Babo and temperature history.
- Keep Babo distinct from Brix in storage and display, add Babo to current-lot and year-over-year fermentation charts, audit every WhatsApp reading and immediately refresh the enology additive, testing and manufacturer-recipe prediction pipeline.
- Record the current Tank 3, 300 L white tank and 500 L Mustalone assignments and volumes without inferring an unmeasured liquid volume for the Grenache before pressing.

## 1.8.5

- Finish camera-name standardization across the secondary Home Assistant dashboard views, including concise mobile camera cards.

## 1.8.4

- Restore the live Admin Security dashboard while adding camera-pipeline reconciliation to its response.

## 1.8.3

- Reconcile the Eufy dashboard against the complete Home Assistant camera inventory so migrated or unavailable devices stay visible instead of silently disappearing.
- Standardize current Eufy operational names across Camera Center, Network, Security, TV and staff camera selectors, including Back Driveway Mid, Backyard and Fox Alley.
- Add explicit camera-configuration audit status, event-evidence coverage, security-pipeline reconciliation and numeric low-battery detection.

## 1.8.2

- Keep overnight-readiness sensors ahead of detailed cell telemetry in the bounded live energy inventory so the gauge remains populated with both battery packs connected.

## 1.8.1

- Add a prominent overnight-readiness gauge driven by native Home Assistant battery and solar-clock forecasting.
- Show the exact stored-energy target, forecast night demand, remaining kWh shortfall, and average net charging power needed by sunset or sunrise.
- Keep the forecast conservative with a protected 30% reserve and a 15% load uncertainty margin.

## 1.8.0

- Replaced the unreadable raw energy entity inventory with five clear power-flow cards.
- Added total estate load calculation from live solar, generator, grid, and signed battery power when the main load meter is unavailable.
- Load values now identify whether they are measured or calculated and include a confidence label.

## 1.7.99

- Keep bank and per-pack summary readings ahead of detailed cell rows so both batteries remain complete within the bounded live inventory.

## 1.7.98

- Prioritize every direct Felicity BMS entity in the bounded energy inventory so Battery 1 and Battery 2 always render completely.

## 1.7.97

- Show the connected Felicity bank as live instead of commissioning or provisioning.
- Rename the remaining checklist to system readiness and keep separate inverter/load gaps distinct from battery status.

## 1.7.96

- Make the direct read-only Felicity RS485 bank the preferred battery source for power status and reserve learning.
- Add live bank, per-battery, balance, temperature and cell-spread status to the Solar & Power workspace.
- Remove retired Bluetti devices from the estate energy inventory.

## 1.7.95

- Repair one-click approval for mixed grape-and-wine laboratory reports whose grape campaign is written as a split year such as `2025/26`, while preserving explicit wine vintages and the original report evidence.
- Keep approval errors visible inside the report review panel instead of showing only a transient notification.
- Add a dedicated Enology YAN/APA dashboard with current and five-vintage charts, latest sample evidence, laboratory provenance, lot-profile values, working targets and safe decision boundaries.

## 1.7.94

- Restore Social feed thumbnails by using Instagram's stable public post-image route instead of expired cached CDN URLs.
- Reuse matching Instagram media for Facebook cross-post cards so shared posts remain visual on iPhone and desktop views.
- Make large Instagram relationship imports substantially faster with three parallel ingress-safe upload streams, automatic retry, accurate progress, and a separate processing step.
- Batch relationship database writes so final import processing does not stall after the upload reaches 100%.

## 1.7.93

- Finish the Social-page startup repair by deferring official-document filter callbacks until their feature script is available.

## 1.7.92

- Separate the current Instagram account totals from named-export coverage in Social auditing, recording the owner-confirmed September 6 profile totals of 313 followers and 1,055 following.
- Keep the last complete 308-follower export as the named audit basis and fix a startup reference error that could leave Social data blank after a page refresh.

## 1.7.91

- Validate named Instagram relationship exports against the latest Meta account totals and reject date-limited archives before they create false unfollower events.
- Quarantine the incomplete September 6 import, retain it for audit, restore the August 29 valid comparison, and explain that Accounts Center must use JSON with the All time date range.

## 1.7.90

- Make large Instagram follower exports import reliably through Home Assistant by uploading them in authenticated 512 KB pieces and assembling them safely inside the add-on.
- Show live import progress, enforce the existing 512 MB archive limit, reject interrupted or out-of-order uploads, and remove incomplete temporary files automatically.

## 1.7.89

- Replace raw ADS-B/AIS/weather iframe 502 JSON with a branded reconnecting map state during transient traffic-service interruptions.
- Retry the affected map automatically every 15 seconds, retain a manual retry control, and leave the rest of the TV display operational while the receiver returns.

## 1.7.88

- Restore a usable vineyard Atlas on phones by fitting all saved land into view and compacting the layer control, legend, toolbar, and attribution without removing map information.
- Treat saved parcel boundaries as mapped parcel evidence and derive map centers from their geometry, eliminating the misleading zero-locations status when authoritative outlines are present.
- Keep the official cadastral overlay optional and preserve the saved Baiamonte parcel geometry when the external Agenzia delle Entrate service is unavailable.

## 1.7.87

- Expand the authoritative GW2000 contract to include station-native feels-like temperature, dew point, VPD, rain intensity, both wind directions, daily maximum gust, leaf wetness, soil temperature, and weather-sensor power health with explicit unit normalization.
- Persist the expanded live readings and recorder history, expose them on the application and TV weather views, and make the future GW2000 leaf-wetness channel self-discovering without inventing a reading before it is installed.
- Route appropriate expanded weather evidence into disease pressure, treatment learning, spray-window outcomes, harvest context, operational alerts, visual monitoring, assistant context, public/MCP feeds, and automated sensor-quality checks while preserving GW2000 as the authoritative observed source.
- Divide the Agronomy forecast scenario and vintage-total charts into source-backed Grecanico, Grenache and Nerello Mascalese contributions while retaining the authoritative total above every bar.
- Add exact, mobile-scrollable composition tables below both charts and label any unreconciled portion explicitly instead of implying unsupported variety precision.
- Carry recorded historical wine volume into the variety history used by liters and bottle-equivalent comparisons, while keeping the current vintage as one projected bar rather than duplicating it as actual history.

## 1.7.86

- Move all 14 mapped Netatmo lights and outlets on the overview, iPad, and display dashboards to their local HomeKit entities, including Palmento and Fox Den, while keeping the Netatmo app out of the left sidebar.

## 1.7.85

- Rebuilt harvest-date synthesis so the current approved grape report is the primary maturity signal, while historical weather/GDD and exact prior harvest dates provide a transparent stabilizing reference.
- Compare current chemistry with only one nearest like-for-like sample per prior vintage, preventing repeated reports from one year from dominating the result.
- Stop counting potential alcohol as independent evidence when Babo is present, restrict timing to one coherent current report date, and expose current values, historical values, deltas, matched markers and missing calibration.
- Restore variety-linked historical lab samples to the matcher and keep confidence low when a reported malic-acid result lacks comparable historical evidence.
- Fuse the laboratory and historical/weather dates once, then prohibit the narrative AI layer from applying the same laboratory evidence as a second hidden adjustment.

## 1.7.84

- Made approved pre-harvest grape laboratory reports move provisional harvest dates through a deterministic, auditable chemistry model instead of relying only on narrative AI adjustment.
- Normalized Babo, potential alcohol, pH, total acidity and malic-acid aliases before comparing current samples with same-variety historical samples paired to exact harvest dates.
- Required at least two matching markers, exposed the selected historical comparisons, and bounded laboratory movement to seven days while preserving human approval of the actual pick.

## 1.7.83

- Add an inline missing-attachment recovery workflow to laboratory email review: attach the original PDF or report image, retain its relationship to the email, analyze it immediately, and reopen it for whole-report approval.
- Clearly distinguish a genuinely attachment-free forwarded email from a parser failure while continuing to prohibit authoritative laboratory records based only on email text.

## 1.7.82

- Replace sample-by-sample form entry with one report-level approval that saves every recognized sample and measured result from the retained original PDF or report image.
- Route grape laboratory evidence to Agronomy before harvest and must/wine evidence to Enology after harvest; only approved current-vintage grape tests may move harvest forecasts.
- Recalculate harvest projections immediately after a complete grape report is approved, preserve idempotent duplicate protection, and archive the redundant forwarded-email body after its attached report is accepted.
- Show a precise attachment-required message when a forward contains only its email body, and expose related Gmail items so a forwarded PDF can be opened and approved from the same review.

## 1.7.81

- Keep every saved parcel boundary intact while making the drawn geometry reliably visible above satellite and cadastral layers with a map-initialized SVG layer, stronger high-contrast outlines, registered-parcel labels, and a clear map legend.
- Refit the Atlas only when a stale saved view does not contain the complete mapped estate, then redraw nested Leaflet layers after hidden-workspace, resize, and orientation transitions.

## 1.7.80

- Normalize legacy cadastral sheet and parcel identifiers imported with a `.0` suffix, then populate and verify the official 9,144 m² parcel breakdown in the live atlas.
- Keep atlas reconciliation tolerant of legacy numeric formatting while retaining the official `83/76`, `83/77`, and `83/93` legal references.

## 1.7.79

- Centralize the complete 9,144 m² authoritative vineyard register, incomplete 5,461 m² reference extract, and approximately 3,000 m² pending planting in a source-backed official-facts pipeline.
- Feed the reconciled official facts into the atlas, individual parcel records, dashboards, TV data, reference API, treatment planning, prediction context, AI context, MCP tools, and data-quality monitoring.
- Use purpose-specific area semantics: 0.9144 ha for current productive calculations, approximately 1.2144 ha for the planted treatment footprint and for projected productive calculations from 2027.
- Add SQL reporting views and parcel-level reconciliation flags so a later document update cannot silently create conflicting area values.

## 1.7.78

- Add an administrator-only official-document registry with retained original PDFs, search, inline viewing, downloads, dated facts, and future upload intake.
- Keep the old Italian system's complete 9,144 m² record as the authoritative current vineyard surface and retain the new system's 5,461 m² output as incomplete, reference-only evidence until Italy corrects it.
- Separate the documented 0.9144 ha current productive surface from approximately 0.3000 ha of pending new planting, expected to become productive in 2027.
- Link cadastral parcels to their official evidence in the vineyard atlas and expose a transparent planted/registered/productive reconciliation panel.

## 1.7.77

- Repair the estate power dashboards to use the current Tuya entity IDs for the camera, LTE, lighting, and outlet circuits instead of stale Tuya Local duplicates.
- Use the live Bluetti phase-power meter in place of the retired aggregate-power entity.
- Apply the corrected circuit mappings consistently across the overview, admin, wall-display, iPad, and legacy dashboard sources.

## 1.7.76

- Correct the Admin Network JavaScript and stylesheet URLs so the dedicated module actually loads through Home Assistant ingress.

## 1.7.75

- Load Admin Network telemetry whenever the view is restored, opened directly, or selected, instead of leaving its panels stuck at `Checking…` until a second click.
- Replace the oversized mobile clock and HomeBase alarm panel on the estate overview with compact Rome-time and alarm-mode cards while retaining all three arming controls.

## 1.7.74

- Restore BBQ Front and Top Vineyard Path to still-image camera cards; neither dashboard now starts
  a background livestream, and new Eufy event thumbnails can populate the persistent snapshot cache.

## 1.7.73

- Render BBQ Front and Top Vineyard Path as live camera cards because their shared Solar Wall Light Cam model streams normally but does not expose dashboard still snapshots.

## 1.7.72

- Fix the saved TV camera migration startup path by importing its regular-expression dependency.

## 1.7.71

- Replace the retired Gate Doorbell camera and companion entities throughout managed dashboards, TV rotation, event imagery, detection controls, and person-presence inputs with the active Front Gate Doorbell.
- Keep the separate Inside Front Gate camera available under its accurate name and migrate saved TV camera lists without duplicating the new entity suffix.

## 1.7.70

- Make Solar Room HomeBase Professional the primary estate-security status across the overview, admin, wall-display, and iPad dashboards.
- Keep the legacy S380 visible as an in-service migration dependency and label its connected sensor accurately as an active P2P session rather than general HomeBase health.
- Clarify the camera-health inventory so current cameras and retained legacy unavailable entities are counted separately.

## 1.7.69

- Corrected T-04 Grenache to its true 2025 vintage and added source-backed documentary bottling records for DDT 14/2026: 2,916 red LRB25 bottles and 1,176 white LBB25 bottles.
- Active cellar tanks now retain and display their actual vintage even when it differs from the currently selected year.
- Documentary bottling records distinguish delivery dates from bottling dates and do not invent source volume or current finished-wine inventory.

## 1.7.68

- Added an auditable live-cellar reset operation that safely marks unassigned test tanks empty, clears stale display values, preserves historical readings, and refuses to erase a tank with a positive linked wine lot.

## 1.7.67

- Keep PLAATO demo telemetry off manual vessels and legal labels so simulated readings cannot appear as live cellar evidence.
- Switch current-vintage per-bottle calculations to completed bottling output when recorded cellar volume reaches zero, even if empty lot rows remain.
- Stop aging, bottled and closed wines from showing false active-fermentation stall warnings while retaining their historical readings.
- Audit grape-to-wine yield, 750 ml equivalents, packaging totals, per-bottle economics, laboratory normalization and vintage evidence gates.

## 1.7.66

- Add a reliable Clear action for every completed intake review while retaining the source, audit trail, and linked vineyard records.
- Open already-ingested laboratory alerts directly in the laboratory record instead of the generic intake form.
- Replace fragile embedded PDF frames with a server-rendered first-page preview and make original attachments open inline.
- Remove acknowledged alerts immediately without an expensive full-dashboard reload.

## 1.7.65

- Normalize Italian lab sample types such as `UVA`, `mosto`, and `vino` into API-ready grape, must, and wine records during intake analysis.
- Fix the linked-report detail lookup so reviewed laboratory PDFs open from the lab record and downstream charts.

## 1.7.64

- Fixed Gmail intake for Apple Mail forwards whose PDF is an inline file nested under a multipart alternative body.
- Trust the estate mailbox, David's forwarding address, and active staff email addresses recorded in the people directory while continuing to quarantine unknown senders.

## 1.7.63

- Makes the product search global when text is entered and maps common Italian cellar terms such as `Enzime`/`Enzima` and `Lieviti`/`Lievito` to the canonical enzyme and yeast classes.

## 1.7.62

- Fixes the root cold-start defect by including the enology process and LAFFORT catalog in the optimized Today-page deferred loader; opening Winemaking after startup now has catalog data without requiring Refresh.

## 1.7.61

- Extends bounded background catalog recovery across the first 25 seconds of a cold Home Assistant ingress load, covering the observed period of browser connection saturation without requiring a manual refresh.

## 1.7.60

- Schedules enology recovery before the general dashboard renderer, isolating catalog recovery from unrelated section-rendering failures.

## 1.7.59

- Adds deferred background recovery for the large enology payload after the initial dashboard has rendered, so catalog data recovers automatically even when Home Assistant ingress drops both immediate attempts under startup load.

## 1.7.58

- Automatically retries the enology process request after the main parallel dashboard load, preventing transient ingress failures from leaving the LAFFORT catalog in a permanent-looking pending state.
- Replaces the ambiguous static catalog placeholder with accurate loading and recoverable error messages.

## 1.7.57

- Restores the Entrance, Vineyard and Etna camera pages on Cog/WPE television kiosks; low-power displays now use the existing sequential scheduled-image cache instead of hiding camera content.
- Keeps camera requests serialized and refresh-limited so the restored TV pages do not create parallel Eufy streams or add unnecessary load to Home Assistant.

## 1.7.56

- Adds vintage-over-vintage fermentation overlays for specific gravity, soluble solids, temperature and pH, aligned in 12-hour buckets from each lot's first recorded fermentation observation.
- Adds vintage-over-vintage chemistry overlays with comparable variety/block filtering for pH, total acidity, Babo, potential alcohol, potassium, YAN/APA and every supported cellar analyte.
- Expands canonical cellar laboratory coverage to actual alcohol, residual sugar, volatile acidity, malic and lactic acids, free and total sulfur dioxide, turbidity and dissolved oxygen while preserving every reported unit.
- Expands the post-fermentation testing pipeline with dryness, volatile-acidity, malolactic and sulfur-dioxide evidence expected for professional enologist review.

## 1.7.55

- Adds a source-verified additive protocol library that preserves purpose-specific dosage ranges, timing, preparation, prerequisites, contact time and incompatibilities instead of collapsing a product to one ambiguous dose.
- Adds an additive decision pipeline for each wine lot with due, forecast, blocked and applied states, projected quantity ranges, density-gate timing and explicit missing-evidence reasons.
- Adds YAN/APA, potential alcohol, turbidity, fruit condition, laccase, anthocyanin/tannin ratio, inoculation time and planned filtration evidence to the enology profile.
- Persists auditable prediction snapshots every 30 minutes while keeping product selection, exact rate, legal review and application under enologist approval.

## 1.7.54

- Adds a source-backed enology product database that refreshes every official LAFFORT winemaking range and keeps official product, product-sheet and safety-sheet links.
- Adds product-class and text filters, a full directory, selected-lot review candidates and unit-safe volume projections when a verified technical-sheet dose is available.
- Ranks candidate yeasts, enzymes, nutrients, tannins and other cellar products from wine color, variety, target style, process stage and YAN evidence without turning suggestions into automatic instructions.
- Keeps every planned or applied product subject to the current technical sheet, applicable rules, recorded product lot and enologist approval.

## 1.7.53

- Repairs the administrator People OpenStreetMap so its map library loads on demand instead of depending on another map having been opened first.
- Uses the Home Assistant Person entity as the authoritative current location, with its selected device tracker shown transparently and other phone trackers used only as fallback.
- Shows current positions without 24-hour trails or zone-driven zoom, and includes Carmela and Nunzio in the administrator tracking map.

## 1.7.52

- Adds a dedicated Enology → Winemaking page with lot-scoped process control from fruit reception through must analysis, inoculation, fermentation, pressing, post-fermentation stability and aging.
- Adds enologist-controlled stage status and audit history, with completion and skipped-stage decisions restricted to authorized enology roles.
- Adds lot-volume projections for source-backed yeast and enzyme rates, while refusing nutrient and tannin quantities until YAN evidence and exact product rules are available.
- Brings must chemistry, unit-safe fermentation charts, additive approvals, product-lot traceability and density-based completion projections into the same active-lot workspace.

## 1.7.51

- Route the Cameras breaker and power meter dashboard cards through Tuya Local.

## 1.7.50

- Added a traceable enology process model from the September 2 agronomist meeting, including proposed yeast, enzyme, nutrient and tannin stages with mandatory enologist approval.
- Added fermentation trend forecasts from dated density evidence, stalled-fermentation review flags, YAN evidence gates and volume-based proposed-quantity disclosures.
- Added a stage-aware laboratory testing pipeline and scheduled the September 3 request for separate representative grape samples: pH, total acidity, Babo, potassium and potential alcohol calculated from Babo.
- Added an estate-calibrated Babo-to-potential-alcohol model that learns only from paired reviewed laboratory values and refuses to invent a fallback factor.
- Added enologist views for unit-safe maturity chemistry overlays, lot-by-lot fermentation kinetics and a traceable additive ledger, with canonical bilingual analyte names and calculated values labeled separately from measurements.

## 1.7.49

- Removes the retired main daily-consumption entity that still rendered as Entity not found after the Tuya Local migration.
- Uses verified local main voltage and breaker-protection entities in its place across the estate, kiosk, display and administrator dashboards.

## 1.7.48

- Migrates the estate distribution, kiosk, display, iPad and administrator dashboards from retired cloud Tuya entity IDs to verified Tuya Local entities.
- Adds safe local utility monitoring and confirmed hold-to-toggle controls for the legacy Bluetti breaker, hot water and kitchen pressure-water circuits.
- Leaves the offline camera circuit visibly unavailable until its device returns to the Baiamonte LAN instead of assigning an unverified entity ID.

## 1.7.47

- Defines the red-wine planning yield explicitly as litres of estimated finished wine per kilogram of grapes, with the current factor, formula, inverse, source and 67–70% typical range exposed in projection data.
- Labels calculated wine and bottle outputs as estimates throughout Harvest, Vintage, TV and Bottling views and states that recorded cellar or bottling volume replaces them.
- Separates production yield from physical wine mass conversion; litres of wine are converted to kilograms only when a measured density is supplied.

## 1.7.46

- Adds labeled, color-matched harvest-date lines to the multi-vintage Laboratory trend, using recorded first-pick dates and a dashed current forecast only when no actual pick exists.
- Makes source-backed points in the exploratory, trajectory and like-for-like endpoint charts open the retained original laboratory report, with saved sample detail as the fallback for older evidence.
- Preserves each point's source report metadata through Laboratory comparison and vintage-projection APIs without changing measured values or existing averages.

## 1.7.45

- Keeps the Main Parking/Vineyard North visual-watch pipeline operational when its optional local RTSP address is offline by falling back to a genuinely fresh Home Assistant camera frame.
- Rejects cached or saved camera images as current visual evidence and reports which protected capture path supplied each successful health probe.

## 1.7.44

- Adds a signed Twilio WhatsApp Business Calling gateway with a bilingual Tenuta Baiamonte company reception IVR, personalized Manager and Reporter menus, live estate answers, call-status auditing and a safe public-caller reception boundary.
- Keeps Meta Business messaging separate from Twilio voice calling and exposes a credential-free calling readiness panel in Admin Messaging.
- Adds protected configuration for the Twilio account, API key, TwiML Voice Application, WhatsApp sender and exact public HTTPS webhook while leaving voice disabled until every external link is complete.
- Extends the same signed, personalized IVR to Twilio PSTN telephone numbers and authenticated SIP/VoIP domains, with independent channel switches, line counts, source-aware auditing and read-only resource verification.
- Adds protected PSTN/SIP forwarding and administrator-confirmed outbound PSTN or SIP calls from a fixed verified Baiamonte caller ID; destinations and credentials are never returned to the browser.
- Reorganizes Admin → IVR into channel readiness, call routing, outbound calling, forwarding, WhatsApp follow-up and personalized contact controls without adding a polling loop.

## 1.7.43

- Recognizes Meta WhatsApp call-permission replies as quiet system-control events, preserving the consent audit without sending them to the IVR, AI assistant or human-review queue.

## 1.7.42

- Parses Meta WhatsApp interactive buttons and list replies as their visible IVR choices instead of sending them to unsupported-message/AI fallback handling.
- Accepts menu emoji plus label combinations such as “📍 Today” and “🦊 Foxes this month” through deterministic local routing.

## 1.7.41

- Identifies owner-assisted cistern reference readings distinctly throughout the dashboard and TV feed.

## 1.7.40

- Recalibrates cistern vision around the owner-confirmed full ledge immediately below the access door and fixed corner perspective.
- Explicitly excludes damp masonry, drying bands and historical tide marks from current water-surface detection.
- Adds administrator owner-assisted level calibration plus guarded “Mark current frame as full” and “Mark current frame as empty” controls on Operations → Water.
- Publishes calibrated level evidence to Home Assistant and feeds it into shadow learning and future litre-capacity calibration.

## 1.7.39

- Aligns the fixed cistern camera calibration with the owner-marked full reference: the top inner wall ledge appears diagonal from lower-left to upper-center because of perspective, and the model must measure physical fill height rather than dark image area.

## 1.7.38

- Allows the first owner-landmark-calibrated cistern reading to replace a substantially different legacy estimate; the large-change safeguard now compares only like-for-like calibrated readings.

## 1.7.37

- Recalibrates the fixed cistern view to the owner-confirmed physical references: full is immediately below the upper access door and empty is the visible floor/base; glare, shadows and wet-wall boundaries can no longer be treated as the waterline.
- Retires the misleading 88% legacy reading from operational use, keeps it as audit history, starts a clean door-calibrated v2 shadow model, and replaces the unsupported WebRTC card with Home Assistant's built-in live camera card.
- Defines every Nunzio water delivery as 5,000 L, migrates existing delivery records, shows the quantity in contractor/admin workflows, and uses confirmed two-camera plus calibrated before/after level evidence to learn the cistern's real usable capacity.
- Adds a conservative liters-available projection with uncertainty range and a durable Home Assistant liters sensor; no liter quantity is invented before a physically calibrated delivery delta exists.

## 1.7.36

- Makes every visible WhatsApp IVR menu emoji behave exactly like its numbered option for Manager, Reporter and Guest profiles, including emoji variation-selector forms sent by iPhone and Android keyboards.
- Repairs Wendy's emoji-only fox shortcut so `🦊` immediately returns the friendly monthly fox update and latest confirmed image instead of entering the general intake flow.
- Keeps emoji-enhanced text responses while preserving natural spoken descriptions for voice replies.

## 1.7.35

- Reorganizes Admin Security around a compact decision queue, daily movement ledger and reviewed known-vehicle registry, while moving camera-pipeline configuration into a clearly separated expandable control.
- Improves Email with a cached unread-first overview, accurate unread counts, a prominent new-mail action and a collapsed compose area so routine triage is faster and less cluttered.
- Verifies the live WhatsApp Cloud API, personalized IVR and voice-entry paths while preserving the current local-first routing, fox update and routine-conversation filtering.

## 1.7.34

- Repairs managed Home Assistant dashboards after recent integration changes by removing retired entity references, replacing placeholders with live navigation, and clearly separating Solcast estimates from future Growatt actual production.
- Makes gate-camera health use the working camera entity and removes obsolete RF Bridge, lightning-distance and Uptime Kuma references so Lovelace no longer creates configuration-error cards for those retired targets.
- Reduces TV and local-service load by refreshing traffic overlays once per minute, caching short-lived responses with a bounded stale fallback, and sending only the AIS connection and local-vessel fields used by the display.

## 1.7.33

- Adds a dedicated Admin Security workspace with a daily camera-backed vehicle entry, exit, parking and passing ledger, retained-frame review, flags, categories, staff links and conservative plate transcription.
- Adds a confirmed known-car database and statistics card; administrator tags and corrections become bounded candidates for later sightings while attendance, access decisions and payroll remain separately reviewed.
- Adds configurable entry, parking, doorbell and perimeter camera sources with direction calibration and an explicit always-analyze override for a primary battery parking camera; Eufy events and wired cameras feed the same efficient pipeline.
- Allows an optional deliberately recorded plate on a person's configured vehicle profile and keeps all security evidence administrator-only with the established encrypted retention policy.

## 1.7.32

- Adds a guarded Admin AI switch for local camera intelligence: shadow collection and weekly validation are enabled now, while a primary-mode request remains queued until every evidence gate passes.
- Requires a 30-day forward shadow period, four weekly scorecards, at least 25 paired decisions, at least 90% agreement and no more than 5% local failures before local camera AI can become authoritative.
- Records Eufy on-device vehicle detections beside the established vision result without retaining another image, runs the due scorecard from the camera process, and preserves the established camera service as automatic fallback.

## 1.7.31

- Adds a private, personalized contractor dashboard with Nunzio's confirmed and reported water deliveries, fixed-price jobs, payment status, estate priorities, weather, and existing time clock.
- Allows contractors to add work-plan items and separately report a water delivery from the same dashboard while preserving administrator approval and payment controls.
- Reconciles a contractor-reported delivery with camera-route and cistern-rise evidence into one canonical delivery, preventing duplicate records and duplicate payment jobs whether the report or automatic evidence arrives first.
- Adds clear emojis between every WhatsApp IVR menu number and description, including the fox update at option 12.

## 1.7.30

- Adds an event-driven West Etna fox watch using Eufy animal or motion evidence plus bounded nighttime stills, with conservative fox-versus-dog/cat classification and silent handling of uncertain wildlife.
- Retains deduplicated encrypted fox frames, records activity and grape-risk context, exposes monthly sightings and the latest confirmed image in Camera Center, and adds review-gated fox-watch metrics to Admin AI.
- Sends Wendy a friendly fox photo only for credible sightings and only inside Meta's open conversation window, with a six-hour anti-noise cooldown.
- Adds a cute monthly Fox update to the WhatsApp Manager IVR, including the latest confirmed picture when available.
- Confirms a water delivery from two distinct delivery-camera observations plus a measured cistern rise, then creates a fixed-price water-delivery job for Nunzio in the existing labor/services queue on verification hold without executing payment.

## 1.7.29

- Standardizes operational camera labels across the Eufy dashboard, TV payloads, Admin/People selectors, WhatsApp Manager and AI workflows without changing durable Home Assistant entity IDs.
- Establishes Main Parking, Rear Gate, Rear Gate 360, Rear Entrance Path 360 and Cistern 360 as canonical estate-facing names while retaining the original Home Assistant friendly name for diagnostics.

## 1.7.24

- Calibrates the fixed Main Parking view for its real working distance: a unique configured color and body-style combination can match without unsupported badge-level make/model detail.
- Makes an administrator confirmation of an uncertain vehicle match promote that reviewed observation into high-confidence presence evidence for location history and timesheet reconciliation.

## 1.7.23

- Opens encrypted retained vehicle evidence inside a protected in-app viewer so Home Assistant ingress no longer loses the administrator session when displaying a frame.
- Adds an administrator-only fresh parking-frame analysis action to each worker vehicle profile and records every manual run in the audit trail.
- Allows an explicit administrator scan outside the normal work schedule while keeping scheduled captures bounded to the configured work window.

## 1.7.22

- Makes Admin/People and the scheduled vehicle analyzer share the same canonical worker-vehicle defaults, so Giancarlo's silver Volkswagen Golf remains an active candidate before a profile has been manually re-saved.
- Preserves saved vehicle edits and explicit tracking opt-outs while repairing partially persisted profiles for Giancarlo, Carmela, and Luca at analysis time.
- Classifies the legacy `camera.vineyard_north` entity by its current Main Parking role so sightings, location history, and review evidence use the correct estate zone.

## 1.7.21

- Adds an encrypted, content-addressed worker-camera evidence archive that preserves the original reviewed frame—including incidentally visible faces and plates—without duplicating one image for every worker candidate.
- Keeps biometric recognition, face templates and plate OCR out of attendance and payroll decisions; retained images are administrator-only human-review evidence and vehicle observations remain advisory.
- Audits every evidence view, stores files outside MariaDB with AES-256-GCM protection, uses no browser cache, and applies bounded 90-day retention, 180 days after review, or an explicit administrator legal hold.
- Links Eufy vehicle/motion frames and scheduled parking frames to vehicle-learning observations while retaining metadata after an expired image is removed.

## 1.7.20

- Expands worker-vehicle learning from one parking frame to a load-spread list of Eufy or wired Home Assistant cameras, with automatic estate zones and reviewed arrival/departure transitions.
- Makes vehicle evidence primary for attendance support, records the matched one of a worker's configured vehicles, and adds review-gated accuracy by camera to Admin → People and Admin → AI.
- Uses Eufy's on-device familiar-person label only as secondary corroboration when it maps unambiguously to one configured person; unlabeled person detections never create an identity.
- Retains timestamps, zones, source, confidence, model and review outcomes without retaining camera images, face templates, driver identity or license plates.
- Adds current last-seen zone, recent evidence review, multi-camera configuration, daily timesheet comparison and unknown Eufy-label auditing for future camera expansion.

## 1.7.19

- Staggers scheduled Home Assistant and cloud-backed integration work so camera traffic, MQTT keepalives, mail, planning and external sources do not all compete on the same event-loop turn.
- Applies bounded exponential backoff after a scheduled source failure while retaining the configured normal cadence after recovery.
- Preserves persisted process timestamps across add-on restarts, preventing a deployment from creating an immediate all-source refresh burst.

## 1.7.18

- Adds a dedicated Admin Network operations console covering Starlink/WAN, routing, managed switching, Wi-Fi, tunnels, LTE/radio, connected devices, cameras, internal services and public website publishing.
- Discovers presentation-safe Home Assistant network and camera entities automatically, while excluding credentials and private attributes from the API.
- Shows status lights, the monitored network path, real utilization and link-quality meters, searchable infrastructure, camera connectivity, endpoint freshness, recent incidents and explicit instrumentation gaps on desktop, tablets and phones.
- Reuses the shared 30-second Home Assistant snapshot so the expanded monitoring view does not multiply state-inventory requests or estimate metrics that are unavailable.

## 1.7.17

- Restricts the Solar workspace and reserve learner to identified estate-energy equipment, preventing phones, tablets, watches, and solar-camera batteries from being mistaken for the off-grid battery bank during commissioning.

## 1.7.16

- Added dedicated Operations Water and Solar workspaces with responsive system inventories, history, forecasts, AI/learning panels, commissioning states, and expansion space.
- Added five-minute estate energy evidence capture plus a guarded overnight-demand and battery-reserve learning foundation for the Growatt/Felicity installation.
- Kept automatic power control locked during commissioning: missing telemetry is never treated as zero and no load can be switched until its entity and authority are explicitly approved.

## 1.7.15

- Uses active rear/front gate and doorbell motion, vehicle, or ring events with an available event image as low-cost triggers for worker-vehicle screening.
- Checks whether a car is actually visible before comparing it with configured worker vehicles; motion alone never creates worker-presence evidence.
- Records only positive worker-vehicle matches from event views, because a gate image cannot prove another worker is absent, and retains no event image or license-plate data.
- Deduplicates screened event frames by fingerprint so an unchanged active motion event does not repeatedly consume visual-analysis resources.

## 1.7.14

- Corrects the MariaDB-compatible closing structure of the 1.7.13 worker-vehicle profile seed so migration 130 completes and the application starts normally after update.

## 1.7.13

- Adds editable vehicle profiles and optional normal schedules to each Admin → People record, including Giancarlo's silver Volkswagen Golf, Carmela's blue Fiat Punto, and Luca's white Renault Kangoo or older red Fiat Panda.
- Uses one fresh Main Parking frame at a bounded cadence to check every configured worker vehicle together, retaining only timestamped status, confidence, review state and a frame fingerprint rather than images or license plates.
- Keeps Giancarlo's Monday–Saturday 07:00–14:00 schedule as expected-time context while treating Carmela and Luca as observation-only workers with no inferred lateness or missing hours.
- Adds durable daily first/last-seen history and a reviewable comparison with recorded timesheets without identifying the driver or altering payroll automatically.
- Feeds capped vehicle evidence into the existing timesheet-presence workflow when stronger Home Assistant person, GPS or named camera evidence is unavailable.

## 1.7.12

- Reorganizes Admin → Social around a compact audit overview while retaining every publishing, account-history and relationship tool; detailed follower lists now live in a collapsed panel at the bottom.
- Adds automatic six-hour collection of supported Facebook and Instagram account insights, post engagement, publishing health, source freshness, 30-day movement and 90-day audience trends.
- Makes optional Meta insight collection resilient to individual retired or unavailable metrics so one rejected metric cannot stop the rest of the audit refresh.
- Extends official Instagram relationship comparisons with mutual counts, follow-back and reciprocity rates, new followers, recent unfollowers, import coverage and direct public-profile review links.
- Adds responsive social-audit layouts for phones, tablets and desktop displays while retaining the policy-safe official-export workflow for named relationships.

## 1.7.11

- Improved the TV AIS display with consistent SVG vessel badges and country-code labels that render reliably on embedded TV browsers.
- Suppressed the duplicate triangle fallback markers whenever the live embedded AIS map is already displaying its detailed ship shapes.

## 1.7.10

- Reconciles the PTZ dashboard with the live Eufy capability inventory, retaining Fox Den and adding the omitted South Vineyard 360 controls.
- Starts a bounded P2P session before PTZ, preset, or calibration commands and keeps P2P start/stop explicit on the dedicated control pages.
- Removes automatic live playback from camera-wall overview cards so merely opening a dashboard does not wake cameras or create background stream workers.
- Adds Driveway Entrance, Main Entrance, and Top East Vineyard so every currently enabled Eufy camera is reachable from the camera wall.

## 1.7.9

- Keeps successfully handled WhatsApp IVR menu choices, live snapshots, settings, calculations, field-entry steps, manager controls and assistant answers out of Human Review.
- Retains every source message and a new audited archived disposition rather than deleting conversation evidence.
- Preserves genuine submissions, human handoffs, unknown senders, failed routes and intervention-required messages in the review workflow.
- Routes assigned voice notes through the same disposition and avoids launching a competing generic intake analysis for the original audio.

## 1.7.8

- Accepts complete official Meta exports up to 512 MB, fixing rejection of media-heavy archives such as the 148 MB Tenuta Baiamonte export.
- Streams the uploaded archive to a temporary file instead of holding it in application memory, then reads only the small follower and following JSON members.
- Ignores bundled account photos and videos, retains the existing relationship-data decompression limits, and always removes the temporary archive after processing.

## 1.7.7

- Adds a safe 10-day Instagram relationship-export cadence without scraping Meta or automating account credentials.
- Shows the current export state and next due date in Admin → Social, with direct access to the official Meta Accounts Center export workflow.
- Creates one informational reminder when the official export is due and resolves it automatically after a valid ZIP or JSON import.
- Automatically imports, compares and retains every supplied official export while the supported Meta API continues collecting aggregate audience totals every six hours.

## 1.7.6

- Adds durable Facebook and Instagram audience snapshots to MariaDB, scheduled every six hours, with retained account metrics and verified forward-only net gain/loss events.
- Adds 30-day audience gains, losses, net change, current account totals, recent change history, and account-source status to Admin → Social.
- Adds a policy-safe Instagram relationship importer for official Meta ZIP or JSON exports, including people who do not follow back, people the estate does not follow back, and exact recent unfollowers after a second import.
- Keeps all imported relationship snapshots and source metadata for historical comparison without scraping Instagram, automating follow actions, or falsely attributing aggregate count changes to individuals.
- Extracts the administrator-only social API and audience browser UI into focused backend and frontend modules to preserve the established application module boundaries.

## 1.7.5

- Reorganizes the second page of every tank legal label around the fermentation decisions that matter first: calculated phase, guidance, completion-review readiness, confidence, current density and target, activity and pace, temperature range, progress, stability, remaining time, and projected finish window.
- Replaces the generic density panel with a combined measured density and fermentation-activity curve, an FG target, and a clearly distinguished projected finish segment while keeping a dedicated temperature-control graph.
- Adds the newest exact-lot laboratory confirmation to the tank display with sugar, alcohol, pH, malic acid, lactic acid, source, review state, and interpretation; name-only matches are deliberately excluded from public tank labels.
- Retains estimated alcohol, peak activity, reading freshness, sensor battery and Wi-Fi, and vintage history as secondary context rather than removing existing information.
- Adds responsive tablet and phone layouts for the richer fermentation page and advances the tank-label asset version so installed displays replace their cached copy.

## 1.7.4

- Expands each PLAATO V2 tank into a wine-specific fermentation digital twin with density, temperature, and fermentation activity aligned on one active-batch timeline while retaining the original detailed graphs and telemetry access.
- Replaces the old seven-day sensor request with the active batch window, bounded at 90 days; the full returned series drives calculations while a labeled, evenly sampled curve protects Home Assistant, phones, and tablets from oversized rendering work.
- Preserves PLAATO's activity measurement when supplied by the API and otherwise labels the rolling density-slope calculation explicitly, instead of presenting derived activity as a direct sensor value.
- Adds wine fermentation phase and pace, peak activity, apparent-stability duration, projected target time and range, automatic sensor milestones, and a guarded completion-review gate.
- Tailors process guidance to alcoholic wine fermentation, cap-management context, reference density/laboratory checks, and pressing or racking readiness; malolactic completion remains exclusively laboratory-confirmed.
- Extends the raw telemetry table with activity and source provenance, and keeps device health, batch metadata, cellar observations, vintage history, and enologist authority visible in the same process panel.
- Integrates received must and wine laboratory reports into the matching tank's sensor timeline by exact wine-lot link, exact lot/tank code, or a clearly labeled normalized wine/vintage inference; only reviewed exact matches become authoritative.
- Reconciles like-unit laboratory density and alcohol results with the nearest sensor reading and calculated estimate while retaining pH, sugar, malic acid, lactic acid, flags, source reports, review status, and decision actions in the same wine-batch view.

## 1.7.3

- Gives the LAN TV process an independent, lightweight INGV webcam-pointer refresh at the configured Etna cadence, so the Etna photo stays current even while the slower full official-source job is queued.

## 1.7.2

- Reloads the shared Etna status file when the scheduler writes a newer snapshot, keeping the separate LAN TV process synchronized without requiring an add-on or television restart.

## 1.7.1

- Repairs the Etna TV camera feed so every successful INGV source check advances a bounded image token, preventing kiosk browser caches from holding an older photo when the upstream timestamp or path is unchanged.
- Preserves the last verified Etna image and token when INGV is unavailable instead of presenting a failed fetch as current data.
- Supervises the recurring integration scheduler and restarts it after an unexpected loop-level fault, preventing Etna and other scheduled sources from becoming silently stale while the web application remains online.

## 1.7.0

- Makes the Operations Today page usable from a compact first data phase while the larger Agronomy, Enology, laboratory, history, map, and finance workspaces hydrate in the background.
- Lazy-loads the external map library only when the Estate Atlas is opened and gives versioned JavaScript and CSS immutable browser caching for faster repeat visits.
- Fixes the public-feed health checkpoint to use the database's local clock consistently, preventing a healthy publisher from being shown as overdue because of a UTC/local-time mismatch.
- Audits live integrations, scheduled processes, database and payment integrity, storage, runtime resource use, API latency, payload size, compression, JavaScript syntax, dependencies, and the complete automated test suite.
- Updates and rebuilds the owner manual for the 1.7.0 performance and reliability baseline.

## 1.6.98

- Fixes the iPhone tank-label page flow so the header, legal card, and footer stack vertically at full width instead of collapsing into narrow side-by-side columns.
- Advances the tank-label asset version so installed iPhones immediately receive the corrected responsive stylesheet.

## 1.6.97

- Adds a dedicated iPhone and small-phone tank-label layout with safe-area padding, readable wrapped headings, full-width legal fields, two-column compact readings, and natural vertical page scrolling.
- Makes the Tank Sensor process panel phone-native with a compact persistent header and independently scrollable KPI, chart, process-health, and vintage-history content.
- Preserves the fixed, no-scroll landscape-tablet label while using pointer and viewport detection to support both portrait and landscape phones.

## 1.6.96

- Reorganizes the bilingual WhatsApp IVR into compact Manager, Reporter, and Guest menus aligned with the current Operations, Agronomy, Vintage, Enology, Tank Sensor, Olives, Estate Systems, Hospitality, team, finance, and record-entry data sets.
- Adds live composite summaries with role and administrator boundaries, including contact-safe public hospitality responses and administrator-only team and finance data.
- Analyzes approved incoming WhatsApp photos and up to six chronological representative video frames as review-gated visual evidence, preserving the original attachment and requiring human review when video decoding or visual certainty is insufficient.
- Bounds WhatsApp responses below the channel message ceiling while preserving complete data rows wherever possible.

## 1.6.95

- Keeps the complete Tank Sensor health reading on the cellar legal-label screen while moving it into the primary readings strip, preventing the bottom row from being clipped on landscape tablets.
- Preserves battery, Wi-Fi, batch, and sensor status details without enabling scrolling on the main legal-label screen.

## 1.6.94

- Turns the green tank-label status light into a Tank Sensor process control: one tap opens live monitoring for ten seconds, a second tap pins it, and the close control dismisses it.
- Adds Tank Sensor gravity and temperature graphs, activity, estimated alcohol, progress, finish outlook, device health, source-backed vintage and grape history, and the complete linked cellar process to Enology and tank panels.
- Keeps the operator interface vendor-neutral under the Tank Sensor name, enables realistic moving data with the default local demo key, and fits the legal-label main screen without scrolling or bottom clipping while retaining internal scrolling in the detailed panel.

## 1.6.93

- Opens a complete fermentation and process panel from every Cellar or Enology tank, with PLAATO temperature and gravity graphs, raw seven-day samples, device health, batch metadata and linked cellar observations.
- Adds transparent forward calculations for fermentation phase, progress to the configured final-gravity target, recent activity, estimated alcohol, remaining time and projected finish, with visible confidence and enologist-review guardrails.
- Adds the local-only `demo` PLAATO key, enabled by default for this release, which generates realistic moving telemetry for active tanks without contacting PLAATO Cloud; entering a real API key restores mapped live-cloud operation.

## 1.6.92

- Adds first-class, read-only PLAATO V2 Pro automatic tank monitoring through the official PLAATO API, including temperature, specific gravity, Plato, derived gravity-drop rate, batch progress, ABV, attenuation, battery, Wi-Fi, firmware, freshness and seven-day trends.
- Adds a protected PLAATO API key and explicit tank mapping in Home Assistant App Configuration, plus a PLAATO automatic mode in Enology while retaining manual and generic Home Assistant sensor modes.
- Surfaces PLAATO evidence and device health on enology tank cards and tank labels without treating batch volume as a live tank-level reading or fabricating pH data.
- Resumes scheduled integration cadence from durable history after an add-on restart, preventing a simultaneous camera, mail, weather, planning and full-refresh burst during Home Assistant recovery.

## 1.6.86

- Uses enabled local RTSP feeds from either S380 HomeBase 3 or HomeBase Professional for Kitchen and Vineyard North camera cards, matching the current-frame path already used by Front Yard and Main Parking.
- Retains the verified cached-cover fallback for cameras without an enabled RTSP capability, avoiding P2P wake-ups and estate-wide stream bursts.

## 1.6.85

- Replaces the stale, foggy Eufy bridge stills for Front Yard and Main Parking with current live frames while the camera page is open.
- Keeps every other camera on the existing low-load cached path so the clarity repair does not create an estate-wide stream burst.

## 1.6.84

- Adds a low-load, hourly fixed-view Vineyard North evidence pipeline with daylight-quality screening, forward-only scene and canopy-color trends, conservative AI interpretation, and persistent review-gated alerts.
- Correlates suitable visual observations with current weather, recent vineyard work, scouting and treatments without turning camera imagery into disease diagnoses or automatic treatment recommendations.
- Adds the latest fixed-view image, quality, visibility, activity, change, and inspection context to the authenticated Today dashboard and LAN TV, plus learning coverage in Admin AI.

## 1.6.83

- Uses the RTSP demuxer's supported socket timeout, verifies Vineyard North frame delivery, and distinguishes a credential-safe authentication rejection from transport or frame timeouts.

## 1.6.82

- Negotiates bounded TCP and UDP RTSP transport for the Eufy fixed-view sources, retaining the low-load local capture path while supporting camera servers that reject interleaved TCP media.

## 1.6.81

- Adds an administrator-only, credential-safe health probe for both protected RTSP sources so camera reachability and current-frame capture can be verified independently from AI analysis.
- Bounds RTSP acquisition and reports only sanitized failures, preventing one camera connection from consuming the full scheduled-process window or exposing a protected stream address.

## 1.6.80

- Uses the cistern camera's protected, always-on local RTSP stream for illuminated AI readings, falls back to the new Eufy bridge's generated still, preserves the permanent stream, and wakes P2P only when both current-frame sources are unavailable.
- Adds a protected Vineyard North RTSP source slot for future fixed-view visual recognition without exposing credentials or allowing distant camera observations to become automatic disease diagnoses.
- Records whether each accepted cistern reading came from the generated bridge image or live camera so future learning and camera diagnostics remain auditable.

## 1.6.79

- Repairs every native Home Assistant camera card to use the supported `camera_image` field, eliminating the camera-page configuration errors while retaining cached, on-demand imagery.
- Removes four retired Eufy camera aliases, replaces the retired IP cistern camera with the current Eufy cistern entity, and keeps the complete current camera set visible across overview, wall and health views.
- Updates the default TV camera rotation from the retired driveway alias to the current Front Yard camera.
- Migrates the cistern capture and AI pipeline from the retired IP entity to `camera.cisterna` while preserving custom camera selections, historical estimates, conservative alerts and the side-by-side shadow-learning release gate.
- Uses the Eufy bridge's stable device relationship to illuminate the internal cistern, waits for exposure, wakes its on-demand stream before capture, restores the previous light/stream state, and reports the actual recorded level range so repeated readings cannot masquerade as learned accuracy.

## 1.6.78

- Camera dashboards now render the integration's current app-style camera frame instead of forcing the lower-resolution Eufy event-thumbnail entity. This improves clarity and freshness while retaining cached, non-live cards so phones, tablets, TVs, battery cameras, and Home Assistant remain efficient.
- Camera refresh controls now target the current bridge snapshot index rather than a single legacy camera entity.

## 1.6.77

- Aligns Admin Control with the camera scheduler's current `camera-awareness` event name so a successful Eufy run immediately clears the red process card instead of leaving a stale legacy 502 visible.
- Retains `camera-snapshot-cache` as a recovery-only alias for historical failures while ensuring it cannot override current camera health.

## 1.6.76

- Updates Camera Center for Baiamonte eufy Bridge 1.6.15 and the 9.6.4 Home Assistant integration while preserving stable device-key joins and existing entity IDs.
- Adds the bridge's recognized-person, unrecognized-person, dog, dog-behavior, sound and crying classifications to estate awareness without exposing identities, raw recognition payloads or unrestricted audio.
- Carries privacy-safe snapshot source and bridge schema, authentication and freshness diagnostics into the camera API so administrators can verify that the new bridge contract is active.
- Keeps all camera and PTZ controls capability-gated; fixed cameras cannot receive movement commands and sleeping battery cameras remain healthy rather than falsely offline.

## 1.6.75

- Switched the Home Assistant weather radar to the keyless OpenStreetMap basemap, removing the CARTO `API KEY REQUIRED` watermark while retaining RainViewer animation, controls and attribution.
- Home Assistant state reads now retain the last complete snapshot across brief Supervisor/Core 502 hand-offs, preventing the Eufy awareness scheduler from staying failed after a transient Home Assistant reload.

- Prevents WhatsApp video, audio, HEIC/SVG and unknown binary attachments from being sent to the OpenAI Responses API as unsupported document `file_data`.
- Preserves unsupported media in the intake record, supplies safe attachment metadata to the analysis, forbids inference about unseen content and requires human review.
- Retains direct visual analysis for supported images and document analysis for supported PDF, office, spreadsheet, text and structured-data files.
- Adds MIME and extension regression coverage, including a mislabeled video fallback, so one unsupported attachment cannot create a persistent system error.

## 1.6.74

- Rebuilds Camera Navigation as a phone-readable responsive section instead of squeezing five controls into one fixed row.
- Gives Refresh and HomeBase half-width vertical tiles and retains PTZ, Health and Wall as evenly balanced navigation controls.
- Shortens the mobile labels to `Refresh`, `HomeBase`, `PTZ`, `Health` and `Wall` while preserving every action and destination.

## 1.6.73

- Makes Eufy live-view shutdown backward-compatible with browser and Home Assistant Companion pages left open during an upgrade: legacy stop requests are acknowledged without forwarding a duplicate command to the bridge.
- Adds an end-to-end regression proving the live stream generator remains the only Eufy cleanup owner for both current and cached clients.

## 1.6.72

- Completes the post-install Eufy audit across the bridge, Home Assistant integration, Camera Center, cached imagery, events, alerts, PTZ capability gating and system load.
- Removes the duplicate live-stream stop request when an operator closes an on-demand camera view; the server stream generator remains the single cleanup owner, preventing harmless but noisy `LivestreamNotRunningError` entries.
- Adds regression coverage that preserves one-stop live-stream cleanup while retaining server-side protection for interrupted browser and Companion sessions.

## 1.6.71

- Adds a durable Eufy estate-awareness pipeline that records on-device motion, person, vehicle, pet and doorbell events plus genuine camera outages and low-battery transitions without storing raw recognition data.
- Distinguishes healthy sleeping battery cameras from unavailable cameras, delays outage alerts for fifteen minutes, and correlates multiple failures in one estate area with shared power, network and station guidance.
- Joins cameras to renamed battery, Wi-Fi, image, detection and control entities through the integration's privacy-safe device key instead of fragile entity-ID assumptions.
- Restores cached Eufy event evidence after restarts, repairs Mega catalog-health reporting, and adds a scrollable event review timeline with acknowledgement history.
- Adds low-load on-demand live camera viewing that starts only when requested and stops when the view closes, while retaining slow cached refreshes on TV and overview pages.
- Adds administrator-only PTZ preset save/delete and verified doorbell canned-response controls; alarms, locks, microphones and unrestricted audio remain excluded from ordinary operations.
- Feeds camera health into the existing alert, Today, TV and WhatsApp flows, and adds recent authorized camera activity to the Manager IVR response.

## 1.6.70

- Adds an Operations Camera Center with a complete Eufy estate overview, area and attention filters, online, activity, battery and PTZ summaries, cached event imagery, and a privacy-safe on-device finding.
- Adds capability-gated PTZ, 360 movement, presets, calibration, snapshot refresh, camera, light, motion detection, motion tracking, night-vision and recording controls; unsupported commands are rejected server-side and alarms, locks, microphones and speakers remain excluded.
- Keeps camera load bounded by using Eufy's cached event evidence in the camera grid and requesting a current snapshot only when one camera is opened.
- Enriches the TV camera walls with PTZ, battery and active Eufy detection details without increasing their existing fifteen-minute image refresh cadence.
- Integrates the Eufy 9.2.0 camera capability contract so controls come from advertised model support rather than names or assumptions.

## 1.6.69

- Extends the complete treatment workflow to olives with olive fruit fly and olive peacock spot pressure screening, olive-specific growth stages, current and historical simulation, and crop-filtered pressure history.
- Adds olive trap, fruit-damage and leaf-symptom observations plus automatic and explicit paired pre/post-treatment scouting so verified outcomes feed treatment effectiveness learning.
- Separates olive and vineyard weather precedents, effectiveness, product duration, spray-window profiles and FRAC rotation sequences so learned grape behavior cannot drive an olive recommendation.
- Keeps weather-only olive signals at monitoring status and requires matching field evidence, a current reviewed Italian olive use, verified formulation, inventory, PHI, sprayer, area and Agronomist approval before presenting a product program.
- Uses the olive harvest forecast for PHI screening, requires the true olive treatment area instead of inheriting vineyard hectares, and calculates carrier batches from the selected sprayer rather than assuming two fills.
- Adds regression coverage for olive pressure, field evidence, prediction isolation, scouting vocabulary, dashboard wiring and simulator availability.

## 1.6.68

- Restores normal mobile workspace filtering so the expanded navigation shows only the pages belonging to the selected Operations, Agronomy, Enology, Hospitality, Register, or Admin workspace.
- Keeps all workspace choices visible and retains the persistent Menu/Close behavior, allowing a workspace and one of its pages to be selected from a single opening.
- Adds regression coverage for every workspace-specific mobile page row and prevents the generic open-menu layout from overriding those filters.

## 1.6.67

- Keeps the mobile two-level navigation open while a user selects a workspace and then a page, allowing both choices from one menu opening.
- Closes the mobile navigation only through its Menu/Close control and preserves the current page label after closing.
- Confirms the embedded application and Home Assistant Companion header surfaces both use the exact `#303030` charcoal.
- Adds regression coverage for the persistent mobile navigation state.

## 1.6.66

- Reduces Entrance and Vineyard television camera reloads from every page rotation to independent 15-minute refresh windows while preserving immediate first-page loading and safe handoff after slow cameras.
- Reloads the Etna camera only when its official source update marker changes instead of attaching a new timestamp during every display-data update.
- Matches the application header to Home Assistant Companion's `#303030` charcoal so the embedded mobile interface reads as one continuous application surface.
- Adds regression coverage for camera refresh cadence, camera-page handoff, stable Etna imagery, and the shared Home Assistant header color.

## 1.6.65

- Prevents scheduled television data updates from rebuilding the visible Today page and producing a refresh flash when the display rotation returns there.
- Continues fetching fresh estate data on schedule, applies a pending update as soon as the display advances, and keeps initial loading and manual refresh immediate.
- Adds regression coverage for stable Today rendering and the revised live-refresh contract.

## 1.6.64

- Consolidates overlapping browser status timers into one visibility-aware 30-second poll while retaining minute-level release checks and live Admin monitoring.
- Reuses one Home Assistant state inventory for 30 seconds across operations, worker and display consumers instead of repeating the same Supervisor request for nearby page loads.
- Reuses the complete television aggregation for 90 seconds so staggered displays share expensive database, weather and planning work while still rebuilding before the next normal 120-second refresh.
- Suspends nonessential admin uptime and TV overflow animation work while the page is hidden, reducing browser and embedded-display load without removing information or controls.
- Adds dedicated efficiency regression coverage and retains the bounded database pool, serialized integration scheduler, camera cache and failure backoff.

## 1.6.63

- Expands the large-screen Today weather card with GW2000 condition and update time, gust, pressure, solar radiation, UV, soil moisture, dew point, VPD, and the observed 24-hour temperature range.
- Adds a compact three-day forecast with useful recent-weather fallbacks when Home Assistant forecast data is unavailable.
- Adds live planning, hospitality, task, and treatment-weather context to the Today work and decision cards so large televisions remain informative without removing existing operational data.
- Rebalances the Today grid for wide and narrower television aspect ratios and adds compatibility regression coverage for the enriched display.

## 1.6.62

- Locks the Baiamonte header and section navigation into a fixed application shell while allowing the operational canvas beneath them to scroll independently on touch and desktop devices.
- Reworks iPhone navigation into a compact closed state with the current page, a complete three-column workspace selector, and readable two-column page buttons when opened.
- Removes clipped desktop-style mobile tabs, preserves every workspace and page, and adds proportional sizing for narrower iPhones without changing worker, tank, or television layouts.
- Keeps the frontend core within its modularization size budget and adds regression coverage for the fixed shell, touch scrolling, responsive workspace navigation, and mobile menu state.

## 1.6.61

- Restores native vertical touch scrolling across Android, iOS, coarse-touch browsers, the worker portal, and Home Assistant embedded WebViews after the Android viewport optimization.
- Keeps page height and overflow owned by the browser while retaining dynamic viewport sizing, safe-area spacing, responsive layouts, and touch-sized controls.
- Replaces the header's opaque logo tile with the transparent Baiamonte artwork and matches the app header to the surrounding charcoal Home Assistant and browser chrome.
- Adds regression coverage for touch panning, worker-page scrolling, embedded WebViews, transparent header branding, and the shared app-chrome color.

## 1.6.60

- Optimizes the main dashboard, worker portal, cellar tablets, and tank displays for Android browsers, Fully Kiosk, and the Home Assistant Companion app without removing operational data.
- Adds keyboard-aware dynamic viewport sizing, safe-area handling, coarse-touch targets, portrait and landscape tablet layouts, native maskable Android icons, and cache-busted tank-display assets.
- Replaces the Today card's decorative rings with a lightweight live weather illustration that follows Baiamonte conditions and Europe/Rome day or night, including sun or moon, vineyard ridges, vine rows, clouds, rain, fog, snow, and storms.
- Preserves readable high-contrast text, reduced-motion support, and the existing live weather evidence while avoiding a large background-image download on field devices.

## 1.6.59

- Repairs the projections and alert-settings routes after modularization by restoring their explicit dependencies and adding executable regression coverage.
- Improves responsive dashboard hierarchy and navigation without removing visible data, including restoring vintage detail that had been hidden on narrow screens.
- Optimizes iPhone, iPad, Safari, and Apple home-screen behavior with safe-area support, accessible touch targets, stable dynamic-height dialogs, and a native 180-pixel touch icon.
- Preserves full-height television layouts and verifies the dashboard at phone, tablet, desktop, and television viewport sizes without horizontal overflow.

## 1.6.58

- Extracts the AI administration, durable-learning rebuild, assistant question, and review-gated suggestion routes into a focused intelligence router without changing their public contracts.
- Preserves administrator and write authorization, request normalization, provider checks, cost and profile validation, suggestion intake, and human-review safeguards.
- Adds executable intelligence route, authorization, normalization, and validation contracts while reducing direct route ownership in `app/main.py` from 75 to 68.

## 1.6.57

- Strengthens the modular backend with executable FastAPI route and authorization contracts for worker, payroll, cellar, dashboard, intake, attachment, and public boundaries.
- Centralizes attachment sanitizing, hashing, persistence, and rollback cleanup so failed database writes cannot leave orphaned worker or operational files.
- Makes payroll presence transport-neutral and translates domain validation errors only at the HTTP boundary.
- Moves worker review calculation, approval locking, payment-state initialization, and auditing into the payroll service while preserving the existing API contract.
- Adds architecture guards against route duplication, missing authorization, transport coupling in services, storage duplication, and domain routes moving back into the composition root.

## 1.6.56

- Completes the next behavior-preserving backend modularization sequence by extracting the worker portal, payroll administration, cellar and tank operations, dashboard and historical aggregation, alerts and intake, attachments, public feeds, and static-page routes from the application composition root.
- Preserves every pre-extraction route contract, authorization boundary, response path, and operational workflow with no duplicate registered routes.
- Separates payroll presence and summary assembly into focused services so worker entry and administrator review share authoritative calculations without importing the application root.
- Reduces `app/main.py` by more than 2,100 lines and documents the remaining intelligence-service extraction boundary.
- Expands assembled-source and architecture regression coverage across the extracted domains while retaining the full application test suite.

## 1.6.55

- Completes the behavior-preserving communications modularization by extracting the official Meta WhatsApp aggregate, outbound operations, sender selection, groups, contact book, and assistant administration from the application composition root.
- Moves the signed Meta webhook and stateful personalized WhatsApp assistant into dedicated modules while preserving verification, signature checks, sender isolation, quarantine, media intake, voice routing, manager confirmations, auditing, and human-review guardrails.
- Centralizes normalized Meta contact and assistant state so inbound, outbound, people, and IVR workflows share one durable source without importing the application root.
- Preserves all 38 communications routes and their authorization boundaries with no duplicate routes, and reduces `app/main.py` by more than 1,000 lines.
- Adds focused Meta route, webhook-ownership, and architecture boundary tests while retaining the complete Gmail and linked-system WhatsApp test coverage.

## 1.6.54

- Extracts the complete linked-system WhatsApp control plane into a dedicated communications router and shared account-status service.
- Preserves all account, contact, catalog, history, membership, backup, sending, auditing, scope enforcement, deduplication, and authenticated inbound-bridge contracts.
- Keeps the official Meta WhatsApp sender and the cached communications aggregate intact while reducing the application composition root by another 365 lines.
- Adds route-uniqueness, admin-protection, private-token, account-scope, and send-guard boundary tests.

## 1.6.53

- Continues the behavior-preserving backend modularization by moving all eight Gmail mailbox routes into a dedicated communications router.
- Preserves existing paths, read/write permissions, cached mailbox behavior, message actions and auditing, downloads, attachments, send limits, and error contracts.
- Adds route-boundary and behavior tests and records the safe communications sequence: system WhatsApp control, Meta outbound operations, intake/webhooks, then assistant orchestration.

## 1.6.52

- Begins the behavior-preserving backend modularization by extracting Admin Control process health, runtime, connections, storage, setup warnings, and recovery status from the application composition root.
- Keeps the existing protected Admin Control aggregate contract intact and adds a protected runtime sub-endpoint for independently loadable operational status.
- Adds pure process-health classification and route-boundary contract tests, plus a documented sequence for extracting people, labor, communications, and intelligence safely.

## 1.6.51

- Adds dedicated Agronomy Admin and Enology Admin pages and moves each area's configuration into one authoritative location while preserving all operational tools and evidence.
- Reorders Agronomy and Enology navigation around daily workflow, with clear links from operational pages to the corresponding administrative settings.
- Uses damage-adjusted production and blend-yield projections for current-vintage bottle equivalents and profit/loss per bottle until authoritative completed bottling data is available.
- Labels projected and actual bottle bases explicitly and switches automatically to completed-run or historical bottled totals when those records become authoritative.

## 1.6.50

- Expands every television page's primary content grid to consume the full space between the fixed header and navigation across standard 1080p and shorter 1366-by-768 display viewports.
- Preserves every existing television card while eliminating unused lower-screen bands on Vintage, Work Plan, cameras, traffic, Enology, Weather, Etna, and Communications pages.
- Adds live estate context to the Vintage and Work Plan pages with current weather, next harvest, disease pressure, treatment outlook, cistern and solar resources, and estate readiness.
- Lets the Vintage history chart grow with the available panel height while retaining the full production outlook table.

## 1.6.49

- Refreshes the complete visible Facebook and Instagram post sets before Meta's temporary media links age out, replacing expired links instead of retaining them indefinitely.
- Keeps stale social media available during a failed Meta refresh without falsely marking the failed attempt as a fresh cache.
- Shows actual per-person IVR usage on Admin -> People cards and adds a saved-form count only when a structured submission was completed.
- Moves the Register's Manual charge form below the product catalog so normal product selection remains primary.
- Constrains Register Admin fields to their responsive cards so long values and placeholders no longer overflow into neighboring panels.

## 1.6.48

- Adds a durable local cistern level model that runs in shadow beside the existing Camera AI estimate without taking control prematurely.
- Backfills every eligible historical cistern observation with strict chronological walk-forward predictions that never use future readings.
- Creates each new live prediction before the next Camera AI result exists, then scores it only when that later result is accepted.
- Reports all-data, historical-backfill and new-live mean error, agreement within five percentage points, maximum error and last-value baseline evidence.
- Keeps Camera AI authoritative until the shadow model has sufficient historical cases, prospective live cases, distinct levels, observed changes and live changes, as well as the required error and agreement scores.
- Treats low-confidence evidence, duplicates and large refill or regime-change jumps as explicit data-quality evidence rather than silently improving the score.
- Shows Camera AI and learned-shadow levels side by side in Today, the cistern detail view, WhatsApp and Admin -> AI.
- Backfills automatically after migration on the first startup and continues learning after every newly accepted camera result.

## 1.6.47

- Sends both readable text and matching audio for Manager choices 1 through 7, 10 and 11: Today, Weather, Work, Disease, Harvest, Cellar/Labs, Cistern, Power and Etna/traffic.
- Keeps Cameras and Team Presence in their appropriate existing formats instead of adding unnecessary duplicate audio.
- Personalizes these high-value live summaries with the person's saved first name, language and individual voice.
- Adds natural topic-specific introductions while preserving the deterministic live evidence and human-readable date, time and weather formatting.
- Retains text delivery if voice synthesis is temporarily unavailable.

## 1.6.46

- Makes the Admin WhatsApp address book authoritative for assistant access, so a saved Reception, Reporter or Manager no longer remains blocked by the legacy environment allowlist.
- Keeps unknown and AI-disabled contacts quarantined while allowing explicitly assigned people such as Wendy to use their saved role immediately.
- Recognizes the approved invitation replies `START` and `INIZIA` as deterministic local menu commands instead of sending them through the AI fallback.
- Adds a per-person keep-alive/reopen action to Admin -> People, automatically using the existing approved no-variable Baiamonte invitation template.
- Shows whether the 24-hour conversation is open and explains that the person must reply to renew it; an outbound template alone is never presented as extending Meta's conversation window.

## 1.6.45

- Recognizes `+` as the global WhatsApp menu command even when no guided form is active, preventing it from falling through to the general assistant.
- Moves every numbered Manager and Reporter information choice onto deterministic live database and Home Assistant snapshots, so ordinary IVR navigation continues working when the AI service is unavailable.
- Adds direct Today/urgent-alerts, Cellar/Labs and Cameras responses and routes Reception weather and harvest choices through verified public snapshots.
- Makes the `*` Back, `+` Menu and `=` Cancel controls consistent across Manager, Reporter, guided-form, invalid-choice and fallback messages.
- Routes common spoken topics such as weather, work, disease, harvest, cellar, cameras and power locally, with natural high-quality summaries; AI remains available for genuinely open-ended interpretation instead of being required for basic facts.
- Adds a database-backed public estate-and-wines response and deterministic media-submission guidance for Reception.
- Adds conservative durable IVR learning: each worker can explicitly choose SAME to reuse the last successfully saved location for that form, while route coverage and AI fallthrough are measured for the Admin monitor without retaining message content.
- Adds a private IVR profile to every Admin -> People card with linked access, language and reply configuration, 30-day routing and completion statistics, and automatic per-person workflow learning from successfully saved forms.
- Lets administrators set the repeated-history threshold for learned locations; the worker must still explicitly confirm SAME, and disabled or retired locations are never silently selected.
- Personalizes each linked person's IVR independently: the menu highlights that person's most-used permitted local choices, while saved-location learning remains isolated by sender and form type.
- Consolidates all person-specific IVR controls in Admin -> People -> Person, including number, access, language, reply medium, individual voice, personalized shortcuts, automatic learning, learned-location confidence and optional AI fallback.
- Defaults replies to the incoming medium so text receives text and voice receives voice; sending both formats requires an explicit per-person selection.
- Normalizes legacy contacts that previously received both formats to Match mode until an administrator or the user explicitly chooses Both again.

## 1.6.44

- Formats WhatsApp dates, times, forecasts and operational responses in natural language instead of exposing database timestamps, machine condition codes or internal timezone names.
- Repairs guided-form Back navigation so the first question returns to record selection and later questions move back exactly one step without retaining the replaced answer.
- Adds a first-class Entire estate choice for scouting, treatment reports and completed vineyard work; whole-estate scouting is stored with authoritative estate scope rather than a misleading block assignment.
- Shortens vineyard choices to field-friendly variety, vine-age and block-code labels and explicitly supports spoken or typed numbered answers.
- Adds fast field controls: `*` Back, `+` Menu and `=` Cancel, while retaining the existing word commands for text and voice use.

## 1.6.43

- Makes the Admin Ministry-catalog process use its recorded integration identity so successful manual and scheduled runs finish as healthy instead of remaining at "Not run yet."
- Runs power continuity monitoring independently from slow integration work so a long Ministry import cannot create a false heartbeat gap.
- Suppresses add-on, Core and host restart gaps as power-outage alerts, clears unconfirmed prior conditions at startup, and retains the restart gap only in the audit trail.
- Changes recovery wording to state that utility loss is unconfirmed unless direct power evidence is available.

## 1.6.42

- Uses small transactional Ministry-catalog write batches so the full official JSON audit record imports within the live Home Assistant MariaDB per-query timeout.
- Reports zero rather than an unknown count before the first successful official-catalog synchronization.

## 1.6.41

- Adds the official Italian Ministry plant-protection product catalog as a weekly, manually refreshable regulatory source.
- Overlays exact registration and reviewable name matches on Baiamonte products; trusted revoked, suspended or expired products are blocked from projected treatments.
- Allows an Agronomist to add a product outside the estate's historical use pattern only after recording its current crop, target, dose limits, PHI, REI and authorized label source.
- Marks products without completed Baiamonte applications as low-confidence first-use candidates and requires Agronomist approval plus paired pre/post-treatment scouting.
- Adds an Agronomy treatment panel for official catalog search, local overlay review, product adoption and crop-use authorization without treating national registration as a label direction.

## 1.6.40

- Expands the owner system manual with the complete authoritative release history from 1.6.0 through 1.6.40.
- Generates the release appendix directly from the project changelog so maintenance fixes and smaller workflow changes are retained in the durable operator record.
- Rebuilds the downloadable PDF and all 36 in-window preview pages with synchronized release metadata and navigation.

## 1.6.39

- Updates the full owner manual through the current Agronomy, Enology, Laboratory, Admin AI, Gmail-cache and guided WhatsApp workflows.
- Documents the weather-first disease model, Agronomist review, paired scouting, learning gates, one-pass two-batch treatment process and young-vine TerraPlus boundary.
- Rebuilds the downloadable PDF and every in-window manual preview page with current release metadata.

## 1.6.38

- Starts the dashboard only after every Agronomy and Enology feature renderer is registered, eliminating intermittent cold-load failures.
- Preserves the active Agronomy or Enology workspace immediately while changing vintages instead of temporarily resetting navigation to Operations.
- Normalizes authoritative laboratory aliases and vintage suffixes during source auditing and corrects four source-confirmed historical sample types.
- Constrains laboratory endpoint and AI-assisted projections to physically possible nonnegative values while retaining the measured adjustment as evidence.
- Guards the embedded weather-map observer against an unavailable document root during iframe startup.

## 1.6.37

- Corrects the worker portal task queue to use the current planned/in-progress statuses and normal priority, restoring assigned work visibility.
- Makes guided WhatsApp issue priorities compatible with the Operations schema and adds the missing lot/tank reference to cellar-operation submissions.
- Expires abandoned WhatsApp forms and calculators after 24 hours, and makes MENU reliably close either workflow before returning to the main profile menu.
- Updates FastAPI, Starlette, the multipart parser and MCP runtime to secure compatible releases after dependency auditing; the resulting environment reports no known vulnerabilities.

## 1.6.36

- Replaces the partial WhatsApp intake menu with complete bilingual guided workflows for Agronomy/Field, Operations and Enology/Cellar records.
- Adds saveable field scouting, phenology, planned treatment reports, completed work, labor hours, issues/tasks, equipment service, fruit maturity, fermentation checks and cellar operations.
- Makes WhatsApp voice notes first-class form answers; complicated reports can be spoken once, reviewed as a transcript summary and explicitly saved into the Operations review queue.
- Adds consistent BACK, CANCEL, MENU, RECORD/REGISTRA and final SAVE recovery paths so active sessions do not strand workers or silently create records.
- Keeps treatment field reports planned and unapproved until the Agronomist completes the legal, safety, weather and product review.
- Adds Admin WhatsApp IVR health, active/stalled session counts, 24-hour completions, voice readiness, workflow coverage and worker command guidance.

## 1.6.35

- Adds durable disease-onset forecasts that project when weather-driven pressure may cross the actionable threshold, with walk-forward validation and explicit confidence.
- Learns treatment effectiveness, observed duration and retreatment cadence from paired pre/post scouting by disease, mixture, dose, block and weather without treating reconstructed pressure as proof of causation.
- Adds chronological active-ingredient and FRAC-group rotation review, blocking repeated groups for Agronomist review when the current product records support the comparison.
- Adds young-vine TerraPlus learning from mapped applications, growth scouting, soil and tissue evidence while retaining the documented-need and Agronomist-approval gates.
- Adds adaptive sensor, duplicate-observation and unreliable-label detection to operational data quality and Admin → AI.
- Adds bounded block-specific disease calibration from parcel/map context, canopy/training system, elevation/aspect, variety and localized scouting.
- Adds outcome-conditioned spray-window learning from wind, temperature, carrier coverage and rain in the first 48 hours after application; legal label and Agronomist limits remain authoritative.
- Rebuilds all connected learning manifests after treatment, scouting and Agronomist review, exposes them in Admin → AI, and provides an administrator rebuild endpoint.

## 1.6.34

- Adds a durable disease-pressure calibration model trained only from explicit Agronomist decisions and comparable field scouting while retaining the weather/phenology rules score as an auditable baseline.
- Applies bounded, small-sample-shrunk disease adjustments to current pressure, Treatments, alerts, WhatsApp and AI consumers; sparse feedback can never move a score by more than 20 points.
- Adds corrected risk scores to the Agronomist review workflow and automatically rebuilds disease learning after reviews, scouting, startup and scheduled pressure refreshes.
- Adds leave-one-case-out calibration error, training-label provenance, season coverage and validation gates to Admin → AI; validation requires at least eight labels across two seasons and performance no worse than the rules baseline.

## 1.6.33

- Adds an audited Agronomist review workflow to current disease-pressure assessments; rejected findings stop driving treatment predictions, while materially changed scores return to pending review.
- Adds treatment-linked before/after scouting with strict block, date-window and disease-marker checks, plus conservative automatic pairing only when one treatment match is unambiguous.
- Rebuilds treatment outcome learning and Admin → AI evidence metrics immediately after paired scouting, while retaining weather as context rather than proof of effectiveness.
- Adds a Treatments follow-up panel for missing baselines, due or overdue post-treatment checks, completed pairs and observed outcomes.
- Caches Gmail folders and message summaries in MariaDB during scheduled intake so Email opens from local data; explicit receive and refresh controls still perform live Gmail checks.

## 1.6.32

- Adds a dedicated **Admin → AI** console containing OpenAI service and credit status, effort and speed controls, budget and projected cost, feature usage, model pricing, and durable-learning health.
- Monitors Laboratory, Agronomist treatment, Harvest, and disease-pressure intelligence with explicit model versions, evidence coverage, data freshness, validation methods, accuracy or error metrics, readiness thresholds, and review-gate warnings.
- Distinguishes measured held-out accuracy from deterministic rules: disease pressure reports Agronomist review coverage without claiming outcome-trained accuracy, and an unavailable model cannot hide the other learning processes.
- Keeps Operations Control focused on system operations and limits the Audit Trail viewport to the latest six visible activities while retaining the latest 100 entries in a scrollable list.

## 1.6.31

- Keeps the durable Laboratory model in an explicit learning-active, low-accuracy state when historical walk-forward direction accuracy is below 60%, even when case and vintage coverage thresholds are met.
- Runs both Laboratory and Treatment durable-learning backfills during application startup so newly installed migrations and historical evidence are reflected immediately in their current pipelines.

## 1.6.30

- Adds durable vineyard-treatment learning with pre-treatment weather, leaf wetness, solar, phenology, scouting, objectives and treatment cadence; 14-day post-treatment evidence windows are cut off before the next application.
- Separates weather-reconstructed pressure from field-observed effectiveness, versions the treatment model and feature schema, calibrates similarity from the 2023–2026 GW2000 history, and keeps the model provisional until adequate seasons and comparable scouting outcomes exist.
- Normalizes historical laboratory identities while retaining every original report label; Nerello, Narello and Nerello/Narello Macalase resolve to the canonical Nerello Mascalese series, alongside documented Grecanico and Grenache aliases.
- Adds durable laboratory cutoff cases, leakage-safe historical walk-forward outcomes, versioned model manifests, per-analyte-and-unit error metrics, and automatic rebuilding at startup and after every new, corrected or reviewed laboratory result.
- Exposes transparent Laboratory and Treatment learning status in their current pipelines and APIs without converting predictions into automatic agronomy, cellar, harvest or enology approvals.

## 1.6.29

- Passes the latest GW2000 disease-pressure snapshot into current treatment simulations so weather-pattern similarity is calculated rather than left unavailable.
- Learns the authoritative product/date/water program from every structured completed treatment, including safety-restricted Treatment 5, while continuing to prohibit historical safety evidence from authorizing a current prescription.

## 1.6.28

- Narrows TERRAPLUS SOLUB NPK 8-7-6 to the small, young vines only and labels its procurement card accordingly.
- Removes TERRAPLUS from general mature-vine, olive and whole-estate nutrition baselines; it remains unavailable unless mapped young vines have a documented need and an Agronomist-directed root-zone or fertigation plan.

## 1.6.27

- Corrects TERRAPLUS SOLUB NPK 8-7-6 from broadcast land/soil fertilizer to vineyard root nutrition for fertigation or localized root-zone application.
- Separates land/soil fertilizer procurement from vine root-nutrition procurement so TERRAPLUS appears with vine nutrition without being mislabeled as a foliar canopy spray.

## 1.6.26

- Rebuilds vineyard treatment simulation around the Agronomist's complete Treatments 2–5 rather than selecting isolated products, while retaining current label, necessity, exact-mixture, weather, PHI/REI, PPE, inventory and Agronomist approval gates.
- Calculates every weather-matched historical program for the current Baiamonte process: one vineyard pass using 400 L total carrier prepared as two identical 200 L batches.
- Makes GW2000 weather the explicit treatment rationale by comparing temperature, humidity, 72-hour and seven-day rain, soil moisture and other available markers with the weather preceding completed treatments.
- Adds continuous, leakage-safe learning: each confirmed completed vineyard treatment stores only the seven days of weather available before application, reconstructed disease pressure, the full recipe and a stable program signature.
- Uses the learned weather match in both live next-treatment review predictions and the simulator, with transparent similarity, model-version, training-case and leave-one-treatment-out validation evidence.
- Keeps restricted historical treatments as behavioral learning evidence only; they never become current reusable prescriptions without fresh safety and authorization review.

## 1.6.25

- Rebuilds the Agronomy treatment simulator around the Baiamonte field process: one complete vineyard pass using 400 L total carrier prepared as two identical 200 L batches.
- Leads with a readable full-treatment recipe showing each necessary product, the amount in each 200 L batch, the whole-treatment amount, inventory readiness, and the current evidence supporting its inclusion.
- Prevents inventory and prior use alone from promoting support, adjuvant, or nutrition products; those products require documented current stress or another explicit evidence-supported need.
- Screens independently significant same-date disease pressure for additional necessary control while retaining exact-mixture compatibility, label, weather, safety, and Agronomist approval gates.
- Adds Laboratory variety-standard cards that show recorded approved analyte markers by variety, sample type, stage, and unit, while clearly leaving missing standards unconfigured.

## 1.6.24

- Removes the red Live cellar records readiness banner from the Cellar page; real tank alerts remain visible, while the informational Demo-mode banner is retained only when Demo mode is active.
- Preserves user-selected values systemwide when live refreshes rebuild a select box's options, including the Laboratory Sample and Measurement selectors, without restoring values that are no longer valid choices.

## 1.6.23

- Preserves the former shared Live/Sandbox choice on the first upgrade to independent US and Italian PayPal selectors, even when Home Assistant pre-populates the new fields with schema defaults.
- Records the one-time migration in persistent add-on data so later operator changes to either account remain independent and are never overwritten on restart.

## 1.6.22

- Adds independent Live/Sandbox selectors for the US and Italian PayPal Business accounts in protected Home Assistant configuration.
- Uses the selected environment for each account's OAuth token, order creation, capture, checkout label, and status light, preventing one account's mode from changing the other.
- Keeps the former shared PayPal environment as a migration fallback for existing installations.
- Makes guest-inquiry deletion persistent by retaining an invisible tombstone linked to the Gmail intake item, so dashboard refreshes and later Gmail checks cannot recreate a deleted inquiry.
- Keeps Labels & dedicated displays selected after saving a tablet assignment instead of returning to the Cellar overview.
- Adds live Online/Offline heartbeat lights to each manually registered cellar tablet, including Tablet 1 and Tablet 2.
- Keeps Laboratory sample and measurement selectors useful when the selected vintage has no numeric report by clearly showing the latest available vintage, while refusing to imply that historical evidence is a current-year measurement or projection.

## 1.6.21

- Exports the protected US and Italian PayPal client IDs, client secrets, and environment from Home Assistant app options into the Register API process.
- Restores the already-configured US PayPal Business account in checkout while preserving the existing EUR-to-US-account fallback when no Italian account is configured.
- Preserves the explicitly selected PayPal environment from protected Home Assistant options; the Baiamonte installation is configured for live PayPal after deployment.
- Adds persistent US and Italian PayPal Business status lights to the sale page, showing Active/Offline and LIVE/SANDBOX before checkout.
- Compacts the oversized Register header pill to a short FIC, PayPal-account, and environment summary; the detailed sync timestamp remains in Integration status.
- Moves Register category buttons to a dedicated wrapping row so Wine, Oil, Hospitality, and later categories are never clipped by the search field or Manual item button.

## 1.6.20

- Routes clear guest tasting, visit, tour, dinner, and reservation inquiries into Hospitality even when the Gmail label or configured subject phrase is missing; the messages remain review-only until explicitly converted.
- Rechecks previously downloaded Gmail message bodies so the existing “Inquiry about Classic Tasting at the Estate” request can enter Guest inquiries.
- Restores saved Atlas parcel and block shapes with an SVG overlay that remains correctly sized when Agronomy is opened after page startup.
- Separates saved boundary counts from parcel center locations so Atlas no longer reports point-only records as verified boundaries.
- Keeps the active workspace, page, and subpage selected when changing years instead of returning the navigation to Operations.
- Suppresses cellar monitor alerts for tanks whose recorded volume is zero; readings remain visible, and guard checks resume automatically when a positive volume is recorded.
- Makes every Finance summary metric clickable and keyboard accessible, opening the selected year’s supporting invoices, monthly result calculation, cash accounts, or individual approved labor and payment records.

## 1.6.19

- Added transparent AI-assisted Laboratory projections: exact prior-vintage evidence is preferred, with a low-confidence 14-day current measured trajectory only when at least two dated readings exist; every refresh and new lab arrival recalculates the outlook.
- Added newest-report AI-assisted finding cards to Laboratory and Vineyard fertilization, with source/review limitations and no automatic cellar, harvest, product, rate, or application decision.
- Restricted Fertilizer procurement to explicitly classified land/soil products; foliar vine-treatment fertilizers remain in Treatments and Crop nutrition.
- Added a dedicated Email tab beside Messaging in Administration, containing mailbox folders, reading/actions, attachments, received/sent history, connection controls, intake refresh, and compose.
- Splits the oversized Laboratory series menu into Sample and Measurement selectors.
- Keeps samples with comparable prior-vintage evidence first while retaining clearly labeled current-only samples.
- Limits the measurement menu to the selected sample, sample type, and stage so unlike records cannot be chosen accidentally.
- Makes “Mark Enologist approved” save immediately and clears the sample’s source-review flag so approved reports stop appearing red.

## 1.6.18

- Opens Laboratory on a series that actually has comparable prior-vintage evidence instead of defaulting to a current-only measurement.
- Groups the selector into measurements with comparable history and measurements that have only a current reading, so unavailable projections are explicit.
- Replaces the misleading mixed-sample annual-average chart with like-for-like vintage endpoints for the selected wine, sample type, stage, analyte, and unit.
- Replaces the process-wide mixed table with the final measured endpoint for that same sample definition in each available vintage.
- Refreshes report history, decision status, trends, comparisons, and projections immediately after a laboratory result is corrected, then reopens the detail with the saved value.

## 1.6.17

- Consolidates safe laboratory label variants such as Grecanico 25/2025, Bianco–Grecanico, Granache/Grenache, and Nerello/Nerello Mascalese for vintage comparison.
- Keeps unrelated wines, sample types, process stages, analytes, and units separate so projections do not combine unlike measurements.
- Adds sample type and process stage to the Laboratory selector, removing visually duplicated choices and making grape, must, and wine series explicit.
- Adds Giancarlo's source-backed December 2024–November 2025 monthly labor to reconciliation: 988 known hours plus one 15-day attendance record whose hours remain explicitly unknown.
- Applies the owner-confirmed €10/hour rate to known historical hours, records all prior labor as paid with ledger entries for the 11 known-value months, and preserves November 2025 as paid with its unknown hours and amount explicit.
- Prevents mirrored source rows from double-counting labor totals and excludes paid historical attendance with an unknown amount from the zero-value invoice warning.

## 1.6.16

- Keeps the active Enology, Laboratory, Bottling, Fertilization, or Nutrition page selected while changing vintages.
- Orders vintage-specific refreshes after the shared year state changes and ignores stale responses from rapid year switching.
- Repairs the Laboratory outlook endpoint under Home Assistant ingress so recorded vintage measurements and projections load instead of an empty fallback.
- Reloads analyte comparisons on every vintage change and exposes the existing source-backed 2023–2025 bottle-equivalent backfill in Bottling.

## 1.6.15

- Defers direct-route activation until the signed-in workspace permissions are available, restoring Laboratory and Messaging links.
- Safely binds the later-loaded laboratory outlook renderer so opening Labs cannot interrupt the page.
- Preserves the Tank Details workspace-save repair and verified Etna status from the previous patches.

## 1.6.14

- Completes the workspace startup repair by safely binding the later-loaded cellar-history renderer.
- Restores the remaining Agronomy, Etna, Laboratory, and Messaging initialization path exposed during live 1.6.13 verification.

## 1.6.13

- Repairs Admin Messaging when Review has already loaded the shared communications data.
- Rebuilds the Messaging panel placement and restores its Contacts, Meta Business, and System-account tab state whenever the page opens.
- Prevents the later-loaded analytics bundle from stopping dashboard startup before Agronomy/Etna, Laboratory navigation, and Messaging are initialized.
- Keeps Tank Details and other Agronomy saves in the current workspace and page instead of returning to Today.
- Keeps direct navigation and cached communications responsive without requiring a full dashboard reload.
- Adds regression coverage for Messaging page activation and stale-panel recovery.
- Leaves the full-version manual unchanged because this is an operational patch release.

## 1.6.12

- Isolates Messaging, Social, and TV browser startup so an error in one page cannot prevent the other pages from loading.
- Adds an independent page-loader fallback for direct navigation and restored sessions.
- Keeps hospitality Gmail inquiry refreshes active while restoring access to the shared Messaging interface.
- Adds regression coverage for page startup isolation and hospitality inquiry synchronization.
- Leaves the full-version manual unchanged because this is an operational patch release.

## 1.6.11

- Aligns the Admin Docs card with the installed owner’s manual release 1.6.4 instead of the obsolete 1.5.0 label.
- Updates regression coverage so the displayed manual release cannot silently drift again.
- Leaves the full-version manual unchanged because this is an operational patch release.

## 1.6.10

- Routes Gmail messages tagged with the configured Hospitality label into Guest Inquiries, including nested labels and messages that were downloaded before the label was applied.
- Retains subject-based hospitality routing as a fallback and exposes configurable inbound labels and subjects in Hospitality Admin.
- Adds a manual Gmail refresh action and regression coverage for label normalization, re-routing, and source metadata.
- Leaves the full-version manual unchanged because this is an operational patch release.

## 1.6.9

- Records harvest picks from multiple vineyard blocks while preserving every legal parcel in the grape-to-tank traceability chain.
- Treats the entered crate weight as net kilograms per crate, calculates the field total, and supports a later authoritative winery weight without erasing the original field measurement.
- Keeps the complete harvest form visible on phones and separates harvest routes from the main application module for easier maintenance.
- Restores laboratory outlooks when switching years by using each report's authoritative vintage and keeps current-vintage projections separate from historical comparisons.
- Resolves Today greetings through the linked Home Assistant person or worker identity while excluding tablet, kiosk, iPad, and service accounts.
- Adds product images to register items and a fast editable manual-charge item while preserving local ledger and inventory behavior.
- Adds regression coverage for harvest weighing and multiple blocks, parcel traceability, laboratory year selection, register behavior, and greeting privacy.
- Leaves the full-version manual unchanged because this is an operational patch release.

## 1.6.7

- Prevents overlapping System Documentation refreshes from leaving the control stuck on “Loading…”.
- Adds a Rome-time greeting on Today and includes a first name only when Home Assistant supplies a natural full human name.
- Shows continuously updated application uptime in Admin Control.
- Adds live Up/Down heartbeat badges for active tank-label tablets based on their latest check-in.
- Adds regression coverage for greeting privacy, documentation refresh recovery, uptime, and label-device status.
- Leaves the full-version manual unchanged because this is an operational reliability patch release.

## 1.6.6

- Keeps every TV card and both sides of split layouts visible on narrower or overscanned displays.
- Replaces unsupported relational CSS selectors with explicit compatibility classes for older Samsung and embedded TV browsers.
- Loads vessel rendering before the main TV bundle and reduces continuous chart and overflow work for smoother long-running displays.
- Adds regression coverage for TV layout preservation, legacy-browser CSS, helper order, and refresh throttling.
- Leaves the full-version manual unchanged because this is a TV reliability patch release.

## 1.6.5

- Reuses healthy MariaDB connections through a bounded, thread-safe pool instead of reconnecting for every small dashboard query.
- Compresses large API and TV-display responses for substantially lower tablet and kiosk network transfer.
- Preserves the existing short-lived TV payload cache while making cold refreshes and concurrent displays more efficient.
- Leaves the full-version manual unchanged because this is a performance patch release.

## 1.6.4

- Adds a complete hospitality partner directory with referral attribution, configurable commission rules, due and approval states, partial payments, payment history, and auditable corrections.
- Connects partner liabilities to the Finance payable total and provides a dedicated partner payment queue and annual summary.
- Expands the System Manual to 24 portrait pages with intelligence-pipeline descriptions, decision trees, evidence gates, partner workflows, and current operational guidance.
- Rebuilds the downloadable PDF and in-window page previews for the updated manual.

## 1.6.3

- Adds Home Assistant-managed network receipt printing through a configured `notify`, `script`, or `shell_command` service.
- Lets administrators select browser printing or the Home Assistant IP-printer path and optionally provide a target printer entity.
- Preserves the existing browser receipt as an automatic fallback when the Home Assistant printer service is unavailable.
- Keeps receipt print counts and audit history consistent for both printer paths.
- Leaves the full-version manual unchanged for this patch release.

## 1.6.2

- Adds an explicit touch-friendly cash-received confirmation with amount due, cash tendered, and change retained in the audit trail.
- Allows administrators to correct payment metadata or void a local payment while preserving its audit history and automatically restoring unposted inventory.
- Protects captured online PayPal payments from local deletion and directs refunds through PayPal before ledger reconciliation.
- Replaces register payment browser prompts with purpose-built tablet dialogs, clarifies the operator-confirmed PayPal phone workflow, and keeps online PayPal API verification separate.
- Refreshes the ECB EUR/USD reference rate once daily while keeping the checkout rate editable and preserving the applied rate on every sale.
- Compacts register item cards and administration controls, and standardizes register buttons for clearer touch targets and states.
- Leaves the full-version manual unchanged for this patch release.

## 1.6.1

- Corrects Giancarlo Pafumi's paid €20 gas reimbursement from the erroneous future date 27 August 2026 to the source-supported date 27 July 2026.
- Repairs the archived July timesheet source alongside the labor ledger and records both before/after values in the audit log without changing the amount or paid status.
- Corrects the archived source title from Mattia to Giancarlo and leaves the full-version manual unchanged.

## 1.6.0

- Adds a tablet-oriented Register workspace with Sale, Inventory, Ledger, and Admin pages plus dedicated Register and Cashier access.
- Mirrors sellable Fatture in Cloud products and prices read-only, includes local Hospitality packages, and supports authorized manual items, editable prices, and discounts.
- Keeps EUR as the authoritative reporting and VAT base while allowing EUR or USD collection at the saved checkout conversion rate.
- Supports both Italian and US PayPal Business credentials, shows the active account at checkout, and preserves the selected account on each transaction.
- Adds an English/Italian checkout switch that controls PayPal locale and the printed receipt language.
- Supports hosted PayPal/card checkout and operator-confirmed PayPal Tap to Pay on an NFC phone without storing raw card data or claiming browser-side POS verification.
- Preserves EUR base values, collected currency and amount, conversion rate, PayPal account, language, and payment reference in receipts and monthly CSV exports.
- Keeps register sales posting to Fatture in Cloud disabled until a separately approved reconciliation release.
- Updates and visually verifies the portrait, scrollable System Manual for the full 1.6 release.

## 1.5.30

- Resolves the seven completed-treatment safety review cases as restricted historical records after exhausting the existing application sheets, product evidence, inventory reconciliation, and owner confirmations.
- Preserves every unknown contemporaneous check and explicitly prohibits these records from being reused as prescriptions; no PHI, approval, calibration, PPE, weather, or compatibility evidence is invented.
- Separates closed historical restrictions from the active safety-information queue while keeping the limitations visible on each treatment card and in administrator data quality.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.29

- Completes a full application, database, pipeline, endpoint, and live-system integrity audit.
- Prevents current inventory balances from creating or reopening shortages in historical treatment years and closes the erroneous 2025 shortage.
- Corrects the fermentation-vessel planning issue that was mislabeled as sprayer equipment.
- Reconciles paid labor timestamps with the authoritative payment ledger so paid invoices and the payroll audit agree.
- Splits chart and historical rendering into a dedicated analytics asset, restoring the browser bundle safety margin without changing the interface.
- Rebinds release tests to the domain modules that now own laboratory, prediction, cellar, and historical behavior.
- Leaves genuine source-review items visible: missing laboratory review, treatment safety evidence, and the known future-dated labor record are not guessed or silently cleared.

## 1.5.28

- Makes Total payable the combined current-year liability: open Fatture supplier balances plus approved outstanding payroll, with both parts shown on the card.
- Adds Net open position as current-year receivables less current-year supplier and payroll payables.

## 1.5.27

- Keeps the prominent totals aligned with the selected finance year because older mirrored invoices do not all contain authoritative historical settlement states.

## 1.5.26

- Adds prominent total receivable and total payable cards to the top of Finance.
- Calculates both cards from genuinely open Fatture in Cloud invoices for the selected finance year.

## 1.5.25

- Applies the EUR 12 default specifically to finished wine bottles, recalculates their total stock value, and preserves the existing unit value of bottled olive oil.

## 1.5.24

- Adds editable finished-bottle stock value with an owner-set EUR 12 per-bottle default and recalculated inventory value.
- Merges approved labor cost, recorded labor payments, and labor due into the main Finance statistics.
- Separates mirrored sales invoices, purchase invoices, and DDT into distinct accounting-document lists.

## 1.5.23

- Treats automatically settled Nexi card-processing fees as paid expenses rather than supplier balances awaiting a separate payment.
- Keeps the fees in the selected-year Fatture expense totals and chart while leaving Gambino Sonia EUR 302.48 as the sole current FIC payable.

## 1.5.22

- Makes Fatture in Cloud payment installments authoritative for exact remaining supplier and customer balances, including partially paid invoices.
- Limits receivables, payables, and accounting lists to the selected year and prevents paid documents from reappearing as open.
- Reconciles the owner-confirmed Giancarlo payment history through July 31 so Payroll outstanding reflects only the EUR 440 current payable.
- Adds a dedicated monthly `Spese da Fatture in Cloud` expense chart using selected-year purchase invoices.

## 1.5.21

- Split stable tank details from changing cellar readings with no duplicated visible fields.
- Tank details now edit code, name, capacity, vessel type, material, location, reading mode, and permanent notes.
- Capacity validation prevents reducing a tank below its currently recorded wine volume; tank-code conflicts are reported clearly.

## 1.5.20

- Added ledger-derived paid-this-year and total-due amounts to every Payroll worker card.
- Payment totals preserve partial payments: paid follows payment dates and due is the remaining approved balance for current-year work.

## 1.5.19

- Added selected-year, prior-years, and combined VAT positions to Finance using the mirrored Fatture in Cloud document ledger.
- Added a year-by-year VAT audit trail while keeping unrecorded settlements and external credits visibly outside the calculation.

## 1.5.18

- Corrects the six live January-June `HISTORICAL-GIANCARLO` monthly attendance rows to the owner-confirmed EUR 10/hour rate; the 962 imported hours now total EUR 9,620 before separate expenses.
- Gives each Act now title two compact lines on the TV Work plan so operational text is not prematurely cut off.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.17

- Prevents stale Home Assistant Person or phone-tracker states from asserting that a person is on site in the administrator directory and detail card.
- Selects the freshest linked phone tracker, rejects invalid `0,0` coordinates and reports presence as uncertain until fresh evidence arrives.
- Adds all-in cost and profit/loss per 750 ml bottle to Finance for the selected vintage: Fatture purchases plus labor and any unbilled winemaking, compared with Fatture sales/receivables and divided by that vintage's bottle equivalents.
- Corrects Giancarlo's imported attendance to the owner-confirmed EUR 10/hour rate and uses the same rate by default for future monthly attendance entries.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.16

- Repairs Admin Control, People and Payroll loading when a Home Assistant person has no source attributes instead of failing the complete administrator payload.
- Deduplicates mirrored Fatture financial documents and assigns the two most recent distinct Sonia invoices to the 2025 winemaking actual.
- Retains the compact two-column winemaking and packaging layout introduced in 1.5.15.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.15

- Reconciles all invoices from the vintage's matching winemaker, so Sonia's two invoices combine into the complete 2025 actual instead of showing only the latest document.
- Lists each matched invoice and amount as evidence while preserving Sebastiano's separate 2026 pre-invoice plan.
- Reflows winemaking and packaging inputs into compact two-column cards that stay inside the narrow cost panel, and counts document-backed delivery records in the price summary.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.14

- Attributes winemaking invoices to the matching vintage plan and provider rather than the invoice calendar year, keeping Sonia with vintage 2025 and Sebastiano as the 2026 planned winemaker.
- Rebuilds the annual winemaking card as a compact, responsive layout with explicit vintage, provider, planned cost, actual invoice evidence and attachment controls.
- Removes unrelated messages from the laboratory source audit while retaining explicit lab reports and the merged two-sample January 2026 draft for review.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.13

- Repairs incoming laboratory Review controls and splits legacy merged AI drafts into one approval per physical sample or named wine, with the original source visible throughout review.
- Treats Italian `Annata` as the authoritative wine vintage and maps explicit sample/wine headings to their matching grape variety instead of substituting the report-date year.
- Audits the 26 owner-supplied CI.MA.LAB reports as 58 distinct physical samples, showing missing samples, incomplete result sets, wrong vintages, merged drafts and possible duplicates without guessing blank Annata values.
- Adds annual winemaking-service planning and invoice reconciliation, corrects packaging supplier classification, and carries bottling/cellar planning into Finance.
- Repairs lazy loading for Admin Control, People and Payroll, and turns live treatment-stock shortages into tracked issues that resolve from inventory or can be deferred for the rest of the season.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.12

- Keeps each incoming laboratory report visible beside the AI draft, with inline image/PDF viewing, explicit download, and source reanalysis that separates multiple wines or samples.
- Prevents duplicate report files and duplicate laboratory measurement sets from creating duplicate records; multi-sample reports remain in review until every distinct sample has been handled.
- Makes incoming-review dialogs easier to close with a large sticky close control, bounded scrolling, backdrop closing, and mobile-safe actions.
- Keeps verified Atlas boundaries attached to the Leaflet map while moving or resizing, simplifies Treatment recipe presentation, hides Home Assistant local-only service accounts, rejects stale device locations as presence, and condenses TV administration.
- Splits laboratory routes, intake review, and system-documentation rendering into focused modules to keep the core application within its maintainability limits.
- Leaves the manual unchanged because this is a patch release rather than a full-version release.

## 1.5.11

- Routes uploaded vineyard soil reports through AI extraction with explicit annual pH, organic matter, nitrogen, phosphorus, potassium and EC fields.
- Lets the Fertilization outlook use extracted values immediately as visibly pending Agronomist review while preserving the original laboratory report and never inventing missing values or fertilizer rates.
- Leaves the manual unchanged because this is a patch release rather than the next full manual release.

## 1.5.10

- Reconciles NOVATEC invoice 429 exclusively from live Fatture in Cloud and removes the temporary duplicate fallback receipt.
- Preserves the owner-confirmed whole-vineyard application of all 500 kg on March 5, 2026, so the authoritative receipt and field use net inventory to zero.
- Leaves the manual unchanged because this is a patch release rather than the next full manual release.

## 1.5.8

- Repairs the Nutrition workspace product lookup so grape and olive baselines load their roles, review conditions, authorization state and stock from the correct treatment reference tables.
- Reasserts that Treatment 5 has confirmed product totals but still requires its unknown operator, exact scope and safety details to be resolved.
- Leaves the manual unchanged for this patch release; manual and PDF regeneration remain reserved for full releases.

## 1.5.7

- Adds a dedicated Nutrition tab under Agronomy with separate grape and olive annual baselines, stage objectives, evidence gates, conditional product review, stock visibility, and a direct handoff into Treatments for any application.
- Shows prior harvest seasons as picked and complete instead of leaving historical varieties or nutrition phases looking active.
- Prevents weather-derived disease pressure alone from promoting GEL DI SILICE, REPENTE, RESOLVE, FRONTIERE or another support product into a calculated program; documented stress, visible symptoms or historical replay evidence is required.
- Audits every completed product rate against comparable current database directions and visibly blocks out-of-range evidence, including GEL DI SILICE at 450 ml/100 L versus the recorded 100–300 ml/100 L range.
- Marks Treatment 5's 400 L and six calculated totals as confirmed-use evidence while retaining its unknown operator, scope, label, calibration, PHI and exact-mixture safety gates.

## 1.5.6

- Records the estate-wide hailstorm occurrence authoritatively as the evening of June 26, 2026, while preserving June 27 and later dates as field-report dates.
- Restores Treatment 5 as completed on June 27 with the owner-confirmed 400 L standard vineyard volume, six applied products, exact per-100-L rates, calculated totals, and inventory use.
- Keeps the unknown application time, operator, treated scope, weather, PHI/REI, PPE and mixture-approval evidence visibly pending instead of guessing them.

## 1.5.5

- Attributes support-product explanations to the independently supported concurrent disease when the selected target itself has no verified product.

## 1.5.4

- Connects same-date weather-driven disease pressure, scenario severity, growth stage, seasonal timing, and prior field evidence to one multi-target treatment program.
- Adds a separate disease-control pass only when another disease has its own moderate-or-higher pressure signal and the date and phenology are suitable.
- Continues with a clearly labeled concurrent-disease program when the selected target has no verified product, instead of hiding another independently supported disease signal.
- Adds nutritional or biostimulant review only for documented stress or a preceding Agronomist-established nutrition program during an active growth stage; nutrition is never presented as disease control.
- Keeps unverified product combinations in separate homogeneous passes and includes every selected product in the required-inventory calculation.

## 1.5.3

- Rebuilds historical treatment simulations from recorded phenology, same-date disease screening, weather, and prior treatment cadence before loading the actual field record for comparison.
- Shows a product-by-product independent replay versus actual Agronomist program, explaining same-target alternatives, different-target products, and nutritional/support additions without copying the historical mixture.
- Matches multi-day completed treatments from their documented operation span, not only the database start date.
- Enforces both per-hectare and per-100-L label ranges so low carrier-water assumptions cannot produce an excessive tank concentration.

## 1.5.2

- Combines the selected field-severity scenario with historical weather evidence instead of allowing a low weather-only score to erase moderate or severe observed conditions.
- Restores justified multi-product simulation programs for historical replays while keeping support products in separate homogeneous passes unless exact same-tank compatibility is verified.
- Adds visible treatment-seasonality intelligence using scenario date, growth stage, historical disease-pressure timing, and Baiamonte's same-month treatment history; it can prioritize review but cannot prove disease or authorize an application.

## 1.5.1

- Moves the treatment scenario simulator into its own focused Agronomy tab.
- Repairs historical replays so the selected date remains visible even when daily weather cannot establish a safety-cleared application window.
- Labels completed simulations clearly while preserving weather, label, compatibility, PHI, REI, PPE, and Agronomist approval gates.
- Shows the complete required-inventory plan for every calculated product, including recorded stock, negative receipt-pending balances, exact shortages, and projected post-treatment balances.

## 1.5.0

- Reorganizes the dashboard into Operations, Agronomy, Enology, Hospitality, and Admin workspaces with Treatments under Agronomy and Laboratory under Enology.
- Splits the long cellar workspace into focused overview, tank-record, and label/display task pages while preserving the authoritative records behind every view.
- Makes system-generated damage-chain assessments read-only and replaces the conflicting editable save with an idempotent Agronomist approval of changed recalculations.
- Allows a scouting observation and its attachments to join an existing damage event or open issue so later reports refine one chronological evidence chain.
- Restricts Home Assistant team-presence data in the WhatsApp IVR and free-text manager assistant to contacts explicitly identified as administrators.

## 1.4.75

- Keeps the latest Agronomist-approved damage-chain result authoritative while newer system recalculations wait as explicit replacement proposals.
- Shows the approved final, system proposal, change, and active forecast on every damage-assessment card with a one-step “Approve as new final” action.
- Prevents later AI drafts from silently changing harvest-yield forecasts after a chain has an approved result.

## 1.4.74

- Links the five-minute live weather refresh, canonical daily rainfall, disease-pressure screening, treatment watch alerts, product program, application-window screening, inventory/PHI checks, and Agronomist approval into one visible treatment pipeline.
- Calculates a multi-product program with a primary disease-control product and one evidence-matched support product when justified, including quantities, inventory needs, homogeneous sprayer passes, and explicit same-tank compatibility gates.
- Replays simulations for prior dates from stored daily weather and disease evidence, and shows the actual treatment recorded on that date alongside—but never copied into—the independent result.
- Preserves negative stock balances while delayed invoices are pending and makes every prepared tank's homogeneous-mixture rule explicit.

## 1.4.73

- Repairs treatment-simulator presentation by resetting Safari-restored stale scenario dates to today on first load and showing the actual forecast-selected application day directly in the result.
- Adds release-version detection that reloads an open dashboard when a newer add-on version is installed, and forces JavaScript, CSS, HTML, and manifest assets to revalidate instead of retaining an old simulator renderer.
- Keeps the complete primary mixture, sprayer fill recipe, reviewed support products, alternatives, excluded products, inventory and safety checks visible in every calculated result.

## 1.4.72

- Persists edited Agronomist damage percentages as the authoritative final value when approved and immediately recalculates the event comparison, adjusted yield totals, and visible forecast impact.
- Queues the learned harvest pipeline whenever a quantitative damage value or approval status changes, so downstream harvest projections are refreshed from the authoritative database record.
- Prevents an estate-wide damage assessment from being approved without an explicit final percentage and confirms the recalculation in the interface.

## 1.4.71

- Makes the system yield-loss determination independent of the Agronomist percentage; the Agronomist comparison is review context only and the reviewed/edited approval remains the final authoritative value.
- Starts the independent system timeline at the first report, then shows each later report's revised event-wide estimate, range and point change.

## 1.4.70

- Consolidates hail yield-loss comparison and the active forecast into one event-level progress chain instead of repeating the same prediction on every supporting report.
- Keeps each field report limited to its own attachments, summarizes aggregate AI evidence without repeating every photo, and adds an explicit event re-run control.
- Seeds a new system-assessment approval from that assessment's system estimate rather than an older Agronomist approval, while keeping provisional and approved values visibly separate.
- Expands treatment simulation with complete primary-product details, sprayer fill recipes, reviewed support products, verified alternatives, excluded products, mixing order, inventory needs, and safety blocks.
- Records and displays the event-wide posterior after each follow-up report, including its range and point change from the preceding determination, without compounding losses or copying another report's percentage.

## 1.4.69

- Makes the treatment simulator use the configured primary GS sprayer by default instead of choosing the first active sprayer alphabetically.

## 1.4.68

- Adds the owner-confirmed Blue Bird Carrier 500 H (code 885160) as the separate tracked carrier asset used with the removable primary GS 200 L sprayer group, retaining official engine, transmission, capacity, track, and weight specifications.

## 1.4.67

- Identifies the primary sprayer as the owner-confirmed GS 200 L M2192017.1 group with AR 252 pump, Honda GP160 engine, M2400050 hose-reel assembly, and M2030102.1 six-nozzle T-bar.
- Keeps the brochure's 25 L/min and 30 bar ratings separate from measured field calibration so exact nozzle flow, selected operating pressure, speed, usable fill and carrier rate remain approval-gated.

## 1.4.66

- Makes treatment-review photographs optional while retaining structured scope, counts and measurements as the primary evidence request.
- Restores growth-stage choices in the simulator and adds a direct system yield-loss calculation control to damage cards.
- Adds Home Assistant configuration defaults for sprayer capacity and calibration fields, and seeds the owner-confirmed FUXTEC FX-MSP2.2 as a second 26 L sprayer pending physical calibration.
- Allows reviewed label or safety-sheet intake to create a new treatment product and source-linked evidence record without silently granting crop authorization or prediction eligibility.
- Preserves negative inventory balances when treatment use posts before a delayed purchase invoice, displaying the pending receipt and automatically netting it when received.

## 1.4.65

- Removes grape, wine, olive, and other general inventory records from the product-label analyzer even when an obsolete treatment-profile link exists.
- Correctly classifies OSSICLOR 20 BLU FLOW as a plant-protection product and deactivates erroneous treatment profiles created for crop and finished-product records.

## 1.4.64

- Restricts the product-label analyzer selector to plant-protection products, fertilizers, and products with an established treatment reference, excluding grapes, olives, wine, and other general inventory items.

## 1.4.63

- Corrects the remaining imported Treatment 3 source-text annotation from 2,250 g total to 2,250 ml total so the displayed historical sheet agrees with the structured IMPULSIVE liquid record and reconciled liter inventory movement.

## 1.4.62

- Shows a compact hail-damage evidence chain with the independent system yield-loss estimate, confidence range, Agronomist-approved percentage, active forecast basis, report/photo counts, and change after newer evidence.
- Recalculates the event result from subsequent reports while preserving the original AI estimate separately from the editable Agronomist approval.
- Corrects IMPULSIVE PREMIUM F to a liquid product, repairs historical application units from grams to milliliters, posts completed use in liters, and prohibits density-based conversion until an authoritative density is supplied.
- Adds reviewable AI ingestion for container labels, manufacturer labels, technical sheets, and safety sheets, preserving the source and requiring Agronomist approval before structured product evidence is accepted.
- Adds editable sprayer profiles with nominal and usable tank volumes, nozzle setup, flow, pressure, speed, carrier rate, calibration date, and completeness checks before a profile can be marked verified.

## 1.4.58

- Replaces free-text growth stages and field observations with controlled, mobile-friendly vineyard dropdowns shared by the dashboard, API, and guided WhatsApp forms.
- Routes each scouting result through every applicable audited pipeline: damage assessment, treatment/stress prediction, harvest prediction, or Agronomist review.
- Supports a combined hail-with-mold/rot report so damage percentage, harvest reduction, and treatment-risk review can progress independently without marking any recommendation approved.
- Prevents disease and mold photos from creating yield-damage proposals unless the selected observation explicitly includes a damage route.

## 1.4.57

- Keeps one deterministic active planning link when Google Tasks or Apple Reminders contains repeated source items, while preserving redundant links as inactive audit evidence.
- Deactivates stale Google task mirrors and links on every successful planning sync so repaired duplicates cannot return as an amber data-quality condition.

## 1.4.56

- Logs the exact migration filename and statement number when MariaDB rejects startup DDL, without exposing credentials or record contents.

## 1.4.55

- Stores new scouting scope and AI evidence in a constrained companion table, avoiding all DDL changes to the legacy scouting table and its MariaDB-managed relationships.
- Keeps whole-estate and variety reports compatible with the legacy required block field by using a validated storage-only anchor that is ignored by authoritative scope calculations.

## 1.4.54

- Adds scope columns and indexes without changing or dropping legacy production constraints; whole-estate and variety reports use a validated internal anchor block while their explicit scope remains authoritative.
- Conditionally restores block or variety foreign-key protection only when the database reports that relationship missing after an earlier failed attempt.

## 1.4.53

- Drops the legacy scouting-block foreign key in a separate idempotent MariaDB statement before rebuilding the scouting table, then conditionally restores both block and variety integrity constraints under unique names.

## 1.4.52

- Makes every migration 082 scope column and index idempotent so a MariaDB host can recover safely from a partially attempted DDL change.
- Retains application-level estate ownership validation for optional block and variety scope fields without recreating conflicting foreign-key names during startup.

## 1.4.51

- Uses a distinct name for the replacement optional scouting-block foreign key so MariaDB can apply migration 082 atomically after dropping the original constraint.

## 1.4.50

- Serializes database migrations across the Operations and public-label services with a MariaDB advisory lock, preventing simultaneous startup from attempting the same schema change.

## 1.4.49

- Marks the authoritative 2026 hailstorm event chain as whole-estate while keeping geographic extent separate from assumed damage severity.
- Adds scope-aware AI damage estimates with central, low, and high percentages for reported zones, blocks, varieties, and representative whole-estate surveys.
- Reassesses all current chronological reports and photos as supplementary evidence arrives, records change from the previous AI result, and keeps every result draft-only until Agronomist approval.
- Preserves approved harvest forecasts while a newer assessment is pending and continues to use only the latest approved event evidence without compounding follow-up reports.

## 1.4.48

- Adds calculated scouting and photo-based damage-reduction proposals with confidence, source evidence, mapped block/variety area, and a visible kilogram preview.
- Groups supplementary reports into stable event chains and derives improving, stable, or worsening progress without compounding follow-up estimates.
- Requires Agronomist approval before any proposal changes the authoritative harvest forecast; the latest approved report replaces the prior report for the same event, block, and variety.
- Reconciles approved reductions through Vintage, blend planning, projections, allocations, wine output, and TV displays while isolating every vintage year.

## 1.4.47

- Completes the treatment prescription by calculating every selected ingredient for each physical sprayer fill, not only the total mixture and carrier-water split.
- Shows practical grams or milliliters for sub-unit batch quantities while preserving exact mass and volume totals without unsafe conversions.
- Keeps per-batch recipes subordinate to the existing Agronomist, label, compatibility, PHI, REI, weather, PPE, stock and calibration approval gates.

## 1.4.46

- Adds the approved 2026 hail-event assessment timeline for the June 26 evening event, with its June 27, June 30, and August 6 field-photo evidence.
- Makes the latest approved assessment replace earlier estimates for the same damage event, preventing compounded harvest reductions.
- Adds Agronomy controls to view, edit, approve, or remove damage assessments while preserving the audit record.
- Leaves forecast impact unchanged when an estate-wide loss percentage is not supported, rather than guessing from close-up photos.

## 1.4.45

- Keep active camera tiles refreshing on unattended and secondary-HDMI kiosk windows.

## 1.4.44

- Keep the TV dashboard, camera pages, ADS-B, and AIS data refreshing when Chromium places an unattended or secondary-HDMI window in the background.
- Bypass the browser cache for live TV JSON requests so every refresh uses current Baiamonte data.

## 1.4.43

- Make the reconciled database work plan authoritative for the TV Today page and show only current or future actionable work plus upcoming hospitality.
- Prevent completed or cancelled treatments from reopening when a stale Google Task or Apple Reminder still says it needs action.
- Recognize explicit `COMPLETATO` / `COMPLETED` task titles as closed work and repair existing stale treatment tasks during migration.

## 1.4.42

- Treat the current Home Assistant Person state as authoritative until Home Assistant changes or invalidates it, instead of falsely expiring unchanged presence after 45 minutes.
- Resolve renamed Home Assistant Person entities and their attached trackers for People, manager messaging, and payroll presence checks.
- Keep camera-recognition evidence time-bounded while ensuring People, Payroll, and WhatsApp report the same conservative presence result.
- Move People profile presentation and payroll presence resolution into focused modules to keep the core application within its maintenance budgets.

## 1.4.41

- Restore the shared known-value formatter and projection renderer as true global functions, eliminating the `known is not defined` popup across harvest, cellar, blend, and projection views.
- Add a regression guard that rejects stray patch prefixes in the harvest dashboard extension.

## 1.4.40

- Repair Fatture in Cloud Agriplanet stock ingestion by classifying current and historical receipts before any treatment-stock evidence uses that result.
- Preserve the owner-confirmed zero-stock boundary on 1 January 2026 while allowing both earlier historical supplies and current receipts to sync reliably.

## 1.4.39

- Keep valid payroll-only workers active without requiring a Home Assistant account or Person immediately.
- Add a deferred **Link Home Assistant** workflow that appears only for identified, unlinked payroll workers and preserves all labor, approval, and payment history.
- Validate and audit every administrator-approved payroll-to-Person link, then use the selected Home Assistant name and identity authoritatively on subsequent refreshes.

## 1.4.38

- Keep payroll-card actions attached to the worker's stable identity after sorting by hours, so only genuine unidentified historical workers show **Identify worker**.
- Reconcile hourly and monthly payroll identities with authoritative Home Assistant Person names while retaining prior names as exact history aliases.
- Mark payroll identities explicitly as identified and Home Assistant-linked, preventing UI behavior from being inferred from card position or display text.

## 1.4.37

- Add complete, bilingual WhatsApp guided forms for field scouting, phenology and fruit-maturity samples, using live block and grape choices and an explicit final save step.
- Keep field evidence distinct from treatment and harvest approval, audit every guided submission, and queue harvest-prediction refreshes when new field evidence is saved.
- Expand the WhatsApp operational-submission menu with complete field requirements for labor and services, completed work, harvest receipts, cellar work, treatments, and inventory or finance review.
- Reconcile completed treatment quantities against received stock, retain zero as the visible minimum when historical use exceeds recorded receipts, and improve purchase advice from the reconciled balance.
- Complete current treatment-product directions, use the configured 400 L sprayer basis, and correct Gel di Silice to liquid dosing and inventory units.
- Add reviewable AI photo analysis for scouting, phenology and maturity evidence and apply only bounded, non-authoritative suggestions.
- Adjust production projections from deduplicated, reviewable scouting damage evidence without changing baseline forecast records.

## 1.4.36

- Make vineyard TV alerts cycle through open items and return to the newest alert instead of stopping at the end.
- Replace the generic laboratory suggestion box with a compact enology decision brief showing review state, priority readings, next action, next check, and review queue.
- Keep completed work out of the active TV work plan.
- Compact TV communication, review and delivery-alert rows to titles and timestamps without message-body details.
- Page overflowing Communications and Work Plan lists row by row, preserve unchanged content, and loop reliably on Samsung TVs.

## 1.4.35

- Keep completed tasks out of the active unified work plan and constrain long work-plan, calendar, and issue lists to readable scrolling panels.
- Contain the finance source status inside the same visual system as its other connection indicators.
- Make Today and Review use one clear active-alert meaning, acknowledge live conditions without letting them reappear, and preserve automatic resolution when conditions clear.
- Separate active issues and follow-up from closed history, record terminal dates consistently, clear stale dates when reopening, and stop undated legacy closures from leaking into unrelated years.

## 1.4.34

- Repair OpenAI credit rechecks by using the model's supported minimum output limit and show the provider's actual failure detail when a check cannot succeed.
- Add persistent Low, Medium, and High AI effort controls plus Economy, Standard, and Fast processing choices to Operations Control.
- Apply the selected AI mode to every Responses API text and vision request while keeping Standard and Medium as safe defaults.

## 1.4.33

- Keep the automatic OpenAI credit retry deadline stable while the Admin page refreshes.
- Distinguish available, blocked, unverified, and not-configured API status instead of assuming that no alert means credits are usable.

## 1.4.32

- Enforce January 1, 2023 as the operational-data boundary in dashboard year selection, charts, history feeds, lab trends, cellar and grape summaries, olives, treatment-pressure comparisons, projections, and display payloads.
- Keep rejected pre-operation evidence stored for audit without allowing it to appear in operational dashboards or influence forecasts.
- Show AI cost statistics with two decimal places and distinguish local usage estimates from the provider's prepaid balance.
- Add a direct OpenAI balance link plus a tiny, automatic credit-availability recheck that clears the AI quota alert as soon as a newly funded API request succeeds.
- Remove unreachable database-write code beneath the read-only finance guards; Fatture in Cloud remains authoritative.

## 1.4.31

- Slowly scroll overflowing TV lists on Today, the seven-day plan, latest laboratory guidance, INGV notices, and communications while preserving position across refreshes and pausing inactive screens.
- Remove frontend row caps from those TV panels so every row supplied by the database-backed display feed can become visible.
- Start estate vintage, production, cellar, laboratory, and operating-history charts with Baiamonte's first actual harvest in 2023 while retaining rejected 2022 evidence for audit history.
- Scale TV chart typography, margins, strokes, and pressure trends to remain readable on large high-resolution screens.

## 1.4.30

- Add database-backed olive harvest-style preferences and a confidence-labeled greener-harvest prediction to Olives and Today without using a fixed calendar date.
- Reject the invalid pre-operation 2022 grape harvest record and start operating-history harvest charts with the estate's first actual vintage in 2023.
- Keep Etna, trends, projections, finance summaries and historical operating evidence database-authoritative while removing the retired workbook runtime dependency and image payload.
- Keep financial history private to finance-authorized users and distinguish completed treatment trends from planned records.
- Repair the digital-label logo, compact header and shared physical tank animation, and activate the corrected label assets immediately with release 1.4.30.
- Show every database-backed Today priority notice in severity order, scroll overflowing Today and Intelligence alert lists, and use one authoritative feed for counts, urgent findings and notices.
- Align Today dates and vintage selection with Europe/Rome, and clearly distinguish a historical-vintage review from live estate systems.

## 1.4.29

- Automatically resolve weather, cellar, cistern, disease, laboratory, task, system, power, AI-service and Etna alerts when their underlying condition clears, including matching Home Assistant notifications.
- Expand Today and Weather dashboards with condition, reading freshness, wind and gusts, soil moisture, UV, pressure, solar radiation, dew point, VPD, forecast and active vineyard advice.
- Make database weather fallback retain the complete sensor record and remove the retired weather-file upload path.
- Disable all remaining workbook migration command entry points so MariaDB and authenticated application or connected-service inputs are the only operational authorities.

## 1.4.28

- Make the Projections section clear stale values after a failed refresh and label allocation and outlook ranges from the selected database year.
- Show database forecast provenance and keep Operations and TV scenario ranges aligned with the same historical evidence.
- Retire every workbook write path, remove dormant upload controls, and make MariaDB the sole authority across projections, finance, olive history and operational records.

## 1.4.27

- Confine fermentation bubbles and process motion to the wine inside each physical vessel.
- Remove the stray animated bubble field from the surrounding tank-label card.
- Serve a true transparent-background logo to label tablets instead of relying on kiosk-browser blend modes.

## 1.4.26

- Blend the tank-label logo into the animated background instead of showing its rectangular image canvas.
- Replace the old fermenter silhouette with a visibly new stainless cylindroconical vessel shared by the label and `/tv` views.
- Keep the liquid-level and fermentation motion inside the new physical vessel design.

## 1.4.25

- Replace the legacy tank-label wordmark file with the current official Tenuta Baiamonte logo asset.
- Prevent the larger tank title from overlapping its status line and header divider on compact kiosk screens.
- Preserve the larger legal-field and reading typography introduced in 1.4.24.

## 1.4.24

- Make the Hospitality workspace use the same reliable menu activation path as Operations and Admin.
- Switch Reservations, Guest inquiries and Hospitality Admin correctly on desktop and mobile.
- Restore the last selected Hospitality subsection when returning to the workspace.
- Make always-on tank labels activate new container artwork immediately when a display release is installed.

## 1.4.23

- Generate the Android managed-device provisioning QR inside Vineyard Operations instead of opening Fully Cloud's popup.
- Cache the checksum-pinned official Fully Kiosk Browser EMM installer in the add-on and serve it through the read-only HTTPS label gateway.
- Import a private one-page profile that starts the assigned label automatically after boot, recovers after connection loss and enables local-network Remote Admin.
- Keep a separate Start URL QR as a manual fallback and retain the per-tablet permanent-link QR codes.
- Compact the enology workspace, tablet controls and setup instructions while moving multi-year history and AI review behind clear expandable sections.

## 1.4.22

- Use the same physical container silhouettes and stage-driven liquid motion on digital tank labels as the cellar `/tv` page, enlarged for tablet readability.
- Serve cached label data when the network returns a temporary server error, including the unassigned-tablet screen.
- Require the configured HTTPS label gateway for provisioning so service-worker offline support is available.
- Allow operations users who manage tablets to open their QR codes, and preserve the short-screen vessel layout.
- Synchronize the API release version and extract provisioning routes to keep the main application module within its size guardrail.
- Move the label service startup migration hook to FastAPI's supported lifespan API.
- Add GitHub release checks for dependencies, Python compilation, JavaScript syntax and the complete test suite.
- Lock the WhatsApp service dependency tree and update Express to the patched 4.22.2 release.
- Keep the agronomy dashboard available when no public label gateway is configured, and never use stale cached labels for revoked 404/410 links.

## 1.4.21

- Cache each read-only tank and tablet label shell, branding and last successful data response so an already visited label can reopen during a connection outage.
- Mark saved offline readings with an amber status light and an explicit `Copia offline` notice while keeping enrollment and administration uncached.

## 1.4.20

- Enlarge the Baiamonte mark and increase the compact landscape label typography for easier reading on cellar tablets.
- Make the live vessel more legible with a larger silhouette, layered liquid movement, rising fermentation bubbles and a restrained active-tank glow.

## 1.4.19

- Add an individually generated QR code beside every registered tablet's permanent kiosk link.

## 1.4.18

- Fall back to a selectable copy window when Home Assistant ingress or the device browser blocks direct clipboard access for provisioning and label links.

## 1.4.17

- Show the Fully Kiosk Start URL and its scannable QR code together with one action in the tablet-provisioning panel.

## 1.4.16

- Treat Meta WABA account review as a separate prerequisite from business verification. The live Baiamonte WABA is business-verified but its account review is still pending.
- Disable the PIN and registration controls until both `business_verification_status=VERIFIED` and `account_review_status=APPROVED`, preventing repeated rejected requests while Meta finishes review.

## 1.4.15

- Read Meta's WABA business-verification and account-review states directly from the official Graph API alongside phone ownership and display-name status.
- Block repeated WhatsApp registration attempts while the WABA is unverified, explain the distinct account-level prerequisite, and link administrators to Business Support Home.

## 1.4.14

- Preserve Meta's safe registration diagnostics, including user-facing details and error subcodes, so a rejected WhatsApp Cloud API registration can be corrected instead of appearing only as `(#100) Invalid parameter`.
- Show the verified number's ownership, display-name and platform readiness beside the one-time registration form without exposing the access token or PIN.
- Stop registration early when Meta has explicitly rejected the WhatsApp display name.

## 1.4.13

- Add the missing one-time WhatsApp Cloud API registration control for verified production numbers.
- Send the six-digit registration PIN directly to Meta without retaining it in the dashboard, runtime settings, logs, or database.
- Activate the registered production sender only after Meta confirms `/register` success.

## 1.4.12

- Keep the vineyard atlas at the operator's selected center and zoom through data refreshes, tab changes, rotations, resizing, and page reloads.
- Preserve the selected base map and visible atlas overlays, while retaining explicit Fit land and Baiamonte reset controls.
- Avoid rebuilding the Leaflet map when refreshed atlas data has not changed.

## 1.4.11

- Fix treatment prescription and stock guidance cards to honor the active light/dark theme instead of forcing a white background.

## 1.4.10

- Imports Agriplanet supply history with accurate Fatture in Cloud date filtering, canonical treatment/fertilizer matching, and a zero-stock bridge into the confirmed 2026 baseline.
- Compacts Today and Work Plan TV rows, fixes the planning-row grid, and displays up to eight useful items per section.
- Adds a verified-number WhatsApp Cloud API registration path that never stores or logs the six-digit PIN, then activates the registered production sender.

## 1.4.9

- Add a live Needed stock list to treatment predictions with required, on-hand and shortage quantities.
- Automatically ingest recognized treatment-stock lines from Agriplanet received invoices during the existing Fatture in Cloud sync.
- Reuse invoice and stock records idempotently, keep Fatture in Cloud read-only, and exclude unrelated Agriplanet lines from treatment inventory.
- Treat January 1, 2026 stock as zero and post every 2026 Agriplanet invoice on its actual date; show unfamiliar lines in a classification queue instead of guessing.

## 1.4.8

- Post the supplied 2026 invoice quantities as actual inventory stock receipts with quantities, units, unit costs and source links.
- Show received and current on-hand stock in the treatment prescription, and distinguish in-stock, insufficient-stock and suggested-purchase products.

## 1.4.7

- Replace the stale Treatment 5 plan and copied recipe with an evidence-based, fail-closed prescription proposal.
- Calculate a target-specific mixture by treated area and water volume, show per-hectare, total, and per-100-L quantities, and select only a conservative weather window.
- Keep scouting, exact blocks, water volume, current label, PHI, REI, compatibility, weather, PPE, stock and Agronomist approval as visible application gates.
- Import the two supplied 2026 Agriplanet invoices as purchase evidence, while clearly allowing recommended purchases outside the invoice history.
- Mark Sacron 45 WG unavailable after its recorded 2026-08-15 authorization expiry and prevent invoices or historical use from overriding current legal status.

## 1.4.6

- Render all 17 portrait pages in the scrollable in-window system-manual viewer.

## 1.4.5

- Fix the Agronomy dashboard's internal treatment call so it always requests the vineyard scope after the crop-specific treatment split.

## 1.4.4
- Separate vineyard and olive treatment programs at the database, API, entry-form, prediction, and dashboard layers.
- Restore the 2026 olive treatment from the owner-supplied treatment sheet with exact products, per-100-L doses, 200 L water volume, and calculated product totals; retain legal and safety checks as unconfirmed where the source is silent.
- Import the two historical 2025 olive treatments from exact workbook rows without inventing missing products or doses.
- Repair vineyard treatments 2-4 from the owner-supplied sheets, including their real multi-day operation dates, products, doses, instructions, and the one exact 500 L water total.
- Keep Treatment 1 visibly incomplete and Treatment 5 planned until authoritative evidence changes their states.
- Add an olive harvest-date outlook based only on exact estate harvest dates, with an uncertainty window and explicit confidence.
- Remove the 45-day cutoff that hid old overdue treatment plans and exclude unconfirmed or olive applications from vineyard disease-model recency.
- Add a fail-closed product-selection layer that can rank only current crop-and-target authorizations; historical product use alone never becomes a recommendation.

## 1.3.31
- Keep Home Assistant authoritative for each person's name and username by reconciling ingress user identity at sign-in; Vineyard Operations remains authoritative only for estate role, access and approval responsibilities.
- Remove the temporary Sebastiano name override so Home Assistant People corrections appear directly in the dashboard.

## 1.3.30
- Correct Sebastiano Vinci's dashboard display name while preserving the existing Home Assistant Person link and combined Agronomist & Enologist role.

## 1.3.29
- Rename the Cellar tab to Enology and place tank, wine-lot, cellar-reading, blend, label and display controls in that workspace.
- Give Agronomy a distinct vineyard workspace for scouting, phenology, maturity, harvest readiness and field planning while keeping Treatments as its own dedicated tab.
- Correct treatment and disease-pressure guidance so Agronomist review is required without incorrectly assigning Enology responsibility.
- Add the combined Agronomist & Enologist estate role, assign it to Sebastiano Vinci for the current operation, and enforce discipline-specific approval gates for disease/treatment and lab/cellar decisions.

## 1.3.28
- Make the TV intelligence page consume its actual remaining screen height, allowing disease-pressure charts to shrink correctly on shorter and lower-resolution TV browsers.
- Remove Sebastian's name from TV treatment guidance and use the role-based terms Agronomist and Enologist.

## 1.3.27
- Replace Safari's embedded PDF frame with a portrait, vertically scrolling page viewer that works reliably on tablets and phones.
- Keep the original PDF download available and render all 16 pages sharply inside the administrator Docs window.

## 1.3.26
- Add an administrator-only System Manual in Docs with in-window viewing and PDF download.
- Repair the authoritative 2024 olive seed and estate scoping while showing unsaved years as not modeled instead of a false zero-cost result.
- Refresh hidden Atlas geometry safely, reveal prepared Gmail replies, reclaim stale intake work atomically, and prevent replies to unapproved WhatsApp senders.
- Restore contact filtering in compact messaging views and add regression coverage for the repaired workflows.

## 1.3.25
- Corrected olive YoY history keys and restored the owner-supplied 2024 cost defaults before the first authenticated save.
- Sentinel-2 readiness now recognizes the seven verified cadastral parcel polygons as the estate geometry fallback instead of falsely reporting that the mapped estate has no geometry.

## 1.3.24
- Made olive-cost startup independent of historical estate re-keying by keeping defaults in the dashboard until the first user save writes them with the app's verified live estate identity; database foreign-key protection remains intact.

## 1.3.23
- Corrected the olive cost migration to use the canonical seeded Tenuta Baiamonte estate UUID used throughout the database schema.

## 1.3.22
- Fixed the olive cost migration to resolve the active Tenuta Baiamonte estate by slug, so installations with the canonical live estate ID start reliably.

## 1.3.21

- Record the owner-authoritative 2024 olive result of 332 kg and 40 liters, calculated as 8.3 kg per liter and 12.048% oil yield.
- Add an editable annual olive cost model for pressing, bottle size and count, bottling, supplier net and VAT, annual labor, harvest labor and per-tree harvest rate.
- Calculate costs from the inputs—220 × €2.30 is €506 and €751 + 22% VAT is €916.22—without retaining incorrect handwritten arithmetic.
- Reconcile pressing and bottling as components of the supplier subtotal by default so the invoice is not double-counted; allow switching the invoice to a separate added cost when appropriate.
- Graph euro cost components and actual oil bottle equivalents against the bottle plan, with total, per-liter and per-bottle economics.
- Add dedicated year-over-year charts for harvested olives, oil output, kg-per-liter conversion, total modeled cost and cost per liter.

## 1.3.20

- Keep the live alert and intake queues visible while folding secondary Gmail, upload, AI and processing tools into compact expandable rows.
- Place upload and vineyard-question tools side by side on larger displays and collapse the detailed WhatsApp assistant configuration until needed.
- Arrange alert delivery rules in responsive columns with tighter controls and channel status cards, preserving every routing and safety setting.

## 1.3.19

- Render the Treatments board inside its own failure boundary and redraw it whenever the tab opens, so healthy treatment data cannot be hidden by another dashboard section's drawing error.

## 1.3.18

- Draw the vineyard Atlas only after its page is visible and initialize Leaflet with the Baiamonte estate view, preventing the world-map startup state.
- Keep verified parcel geometry available when the optional official cadastral WMS cannot initialize.
- Isolate Atlas rendering failures from the rest of the dashboard and redraw Alert Settings directly when its page opens.

## 1.3.17

- Protect approved, rejected, and archived intake from delayed or duplicate AI analysis, with atomic processing claims and safe stale-worker recovery.
- Restrict WhatsApp approval and rejection to the Manager role; Reporter submissions remain queued for manager review.
- Quarantine messages from senders outside configured Gmail and WhatsApp allowlists without automated analysis or replies.
- Validate the selected Meta receiver before ingestion and analyze captioned media and selected group evidence reliably.
- Remove intake files when a duplicate or failed database insert rolls back, and count linked-account messages only after accepted ingestion.
- Show six nearest tasks and six genuinely recent completed-work rows, excluding future-dated work from the Recent work card.

## 1.3.16

- Prevent the early-loaded messaging bundle from calling application helpers before they exist, eliminating the startup JavaScript error.
- Bind the grape and cellar history selectors after the main application has initialized so their charts remain interactive.

## 1.3.15

- Restore David Rahamin as the approver on 22 paid July labor rows whose retained source notes explicitly identify his confirmation.
- Classify six zero-value historical attendance rows as non-payable paid records instead of falsely reporting missing payment timestamps.

## 1.3.14

- Derive paid, payable, verification-hold and outstanding payroll totals from the non-voided payment ledger, including deposits and partial balances.
- Surface verification-held labor in a separate administrator queue and require an explicit audited release before payment.
- Protect paid invoices from financial edits or deletion, reject held and zero-value payments, and prevent batch payments from duplicating an existing partial ledger.
- Expand payment integrity diagnostics and add a database constraint that rejects zero or negative payment rows.

## 1.3.13

- Keep the audited harvest-model evidence visible after the later-loaded harvest and blend extension renders, preventing the legacy compact recommendation list from replacing it.

## 1.3.12

- Populate the harvest recommendation dashboard with predicted dates, GDD progress, operational confidence, training vintages, and leave-one-vintage-out back-test error.
- Show the health and strict decision role of the credential-free ensemble, seasonal, SIAS, and Sentinel-2 evidence feeds; visibly flag the missing block geometry needed for satellite trends.
- Prefer the ready learned target over cold-start configured GDD, cap evidence-based AI timing interpretation to three days, and prevent deterministic and ensemble forecasts from double-counting the same future weather.
- Label SIAS as historical-catalog-only and disclose the limited available-year baseline behind seasonal anomaly comparisons.

## 1.3.11

- Tolerate missing ECMWF seasonal member and ensemble-mean values without failing the source refresh.
- Load the external prediction cadence and authorized public-location switches into the running application environment while preserving privacy-off defaults for new installations.

## 1.3.10

- Add credential-free Open-Meteo ECMWF ensemble forecasts with member spread and probability thresholds; any automatic picking-date effect is horizon-limited and capped at one day.
- Add ECMWF seasonal temperature and rainfall outlooks with local observed-climatology anomalies for early planning only; seasonal data is prohibited from selecting an exact harvest date.
- Add a SIAS regional validation connector that visibly reports the anonymous catalog's historical/stale state and never replaces the on-site GW2000.
- Add a privacy-gated, credential-free Sentinel-2 block vegetation connector for NDVI, NDRE and an explicitly labelled LAI estimate; exact block polygons are not transmitted without owner opt-in.
- Store source freshness, failures, roles and evidence snapshots in MariaDB and expose them through the process monitor and prediction-source API.

## 1.3.9

- Require every new grape laboratory report to identify its variety, calculate fresh latest-value and per-day analyte trends, and exclude readings older than 21 days from forecast adjustments.
- Durably invalidate and recalculate harvest predictions within the next one-minute scheduler pass when laboratory, maturity, phenology, scouting, treatment, plan or actual-harvest evidence changes.
- Make MariaDB the sole operational authority by retiring the workbook upload UI and API while preserving previously migrated rows as immutable database provenance.
- Record the database authority, workbook independence, learned-model calibration and lab statistics inside every forecast evidence snapshot.

## 1.3.8

- Normalize every retained Nerello legacy spelling to the authoritative 2023-2025 pick date and evidence status, preventing stale alias metadata from appearing in merged historical views or model inputs.

## 1.3.7

- Keep the learned GDD/calendar ensemble from being blended a second time with the same historical pick-date evidence.
- Prevent narrative AI review from moving a learned harvest date when no current grape laboratory or maturity measurement exists; missing evidence now lowers confidence without inventing a date adjustment.

## 1.3.6

- Apply the user-authoritative nine-date harvest matrix for Grecanico, Grenache and Nerello Mascalese across 2023, 2024 and 2025.
- Clear earlier pick dates from operational history and training while retaining only the correction audit; preserve ancillary pressing evidence without associating it with a discarded pick date.
- Expand learned harvest-date training and backtesting to three complete vintages.

## 1.3.5

- Add the September 17, 2023 Grenache lot as the first pick while retaining September 24 as the later confirmed pick.
- Preserve its crew, crate, mastalone, pressing-pressure, tank 13 and approximate bottle evidence without converting ambiguous wording into invented quantities.
- Add exact 2025 pick dates for Grecanico, Grenache and Nerello Mascalese, expanding learned-model training and two-way vintage backtesting.

## 1.3.4

- Add an auditable small-data harvest learning model that learns standardized GDD-at-pick and variety timing offsets from exact historical harvest records.
- Gate learned dates on at least three exact variety/year records across two vintages, with leave-one-vintage-out backtest error and visible missing-evidence status.
- Standardize the model's historical and current base-10 GDD calculation, select one preferred weather source per day, and preserve expert-confirmed plans.
- Show model training progress or measured backtest error on the vineyard TV instead of presenting seasonal fallback dates as learned predictions.
- Record the user-confirmed 2023 Grecanico, Grenache and Nerello Mascalese pick dates as exact training evidence, with their later crushing dates preserved separately as cellar chronology.

## 1.3.3

- Fix the live harvest-refresh SQL alias used by the new maturity-evidence filter and cover the declared alias in regression tests.

## 1.3.2

- Exclude placeholder maturity rows and unreviewed laboratory results from harvest confidence and recommendation evidence.
- Cap disease-model refreshes at 30 minutes and correct the recent-rain window to the current plus two prior calendar days.
- Keep rainfall-bug model v2 assessments out of current and historical disease views while retaining their database audit trail.
- Label long-range workbook production outlooks as planning projections, including their stored provenance.
- Add behavioral regression coverage for prediction evidence and cadence safeguards.

## 1.3.1

- Apply the audited physical-tank occupancy rule to the TV payload as well as the dashboard and label APIs, preventing planned empty lots from duplicating a vessel on the live display.

## 1.3.0

- Correct disease-pressure rainfall by using canonical daily totals instead of summing repeated cumulative station observations.
- Keep planned zero-volume wine lots from replacing current manual tank contents, duplicating physical vessels, or producing incorrect tank labels.
- Exclude laboratory reports still marked for review from forecast-evidence counts and show the excluded count explicitly.
- Add a compact operational data-quality snapshot for future dates, laboratory vintages, treatment safety, and shared vessel assignments.

## 1.2.45

- Restore the Grape and Projections dashboards by importing the historical vintage reconciliation helper used by both views.
- Close the matching canonical work-plan task whenever a treatment is completed, publish that completion to the shared task source, and reconcile already-completed treatment tasks during migration.
- Collapse repeated audit events for the same treatment action in user-facing processed history while retaining the full database audit trail.
- Reject future-dated reimbursements and keep laboratory samples marked for review out of harvest-model inputs.

## 1.2.40

- Reconcile every selected dashboard year across harvest, work/labor, cellar, olives, laboratory, treatment, weather, finance, issues and historical Apple Notes evidence.
- Include recorded labor rows and hours in the main Work logged metric and recent-work timeline without double-counting separate work-activity hours.
- Surface all historical Apple Notes facts in the selected-year History view, including retained conflicts; show 2023/2024 bottled production in Cellar and olive-source evidence in Olives without promoting disputed values to canonical actuals.
- Keep issues inside the years when they were actually active instead of repeating current 2026 issues throughout 2022–2025.

## 1.2.39

- Represent the source-preserved, unsplit Federico 2023–2024 compensation period in both affected year views without allocating its amount or inventing hours for either year.
- Mark a year as partial labor coverage when exact recorded hours coexist with historical source activities whose hours were never recorded.

## 1.2.38

- Audit prior-year labor and harvest chronology against the Baiamonte workbooks, the canonical audit register, Apple Notes and the live database without converting payment dates or note modification dates into work or harvest dates.
- Show every source-traceable historical activity for the selected year in newest-first order, including its exact-day, month-only, year/period or unknown date precision.
- Represent prior work in the multi-year comparison even when hours were never recorded; retain the one explicit 47-hour November 2024 record as known partial evidence instead of implying that other billed work had zero hours.
- Order historical harvest cards by sourced picking date with undated variety summaries retained afterward, and keep September 23, 2025 Nerello as the only confirmed exact prior pick date currently available.

## 1.2.37

- Reconcile all 61 CI.MA.LAB samples and 212 measurements against the source workbook with no missing, extra, duplicate, unit or numeric discrepancies.
- Assign the May 2024 wine reports to the preceding 2023 cellar vintage and link the May 2025 Brett samples to their matching April 2025 sample identities, which explicitly identify vintage 2023.
- Preserve the October 2025 malolactic reports in vintage 2025 with an explicit inferred-vintage evidence trail because their source Annata field is blank.
- Store and display how every laboratory vintage was assigned, distinguish confirmed and inferred assignments, expose live laboratory audit counts, and use vintage rather than report calendar year in historical dashboards.

## 1.2.36

- Reconcile treatments whose retained source note already contains the user's authoritative completion confirmation, so they no longer appear as overdue plans.
- Keep completed treatments with unresolved actual application details or PHI checks in a separate harvest-clearance evidence set, preserving safety without mislabeling the work as unfinished.
- Write every approved batch payment to the immutable invoice-payment ledger before marking its records paid, verify the entire block persisted, and make retries idempotent.
- Backfill ledger rows for previously paid approved invoices, reconcile payment status from non-voided deposits, and expose a live integrity count so fully paid invoices cannot silently reappear.

## 1.2.35

- Audit production forecasting with walk-forward historical tests, report its measured error and automatically widen the scenario range when prior performance requires it.
- Exclude the unresolved 2025 liquid-recovery figure from model training until its cellar stage is confirmed, while retaining the source record and reconciliation warning in history.
- Use one audited historical conversion across Operations, the TV and future production totals instead of a separate fixed 70% assumption.
- Assign every newly entered laboratory report linked to a wine lot to that lot's vintage, and group laboratory trends by vintage rather than report calendar year.
- Keep harvest-date forecasts explicitly low-confidence and approval-required while only one sourced exact harvest date and no current numeric maturity samples are available.

## 1.2.34

- Remove only the three newly imported Apple Notes laboratory rows when an identical dated workbook report already exists, preserving the original audited sample and results.
- Verify calendar-overlap reports remain assigned to their wine vintage: 2023 reports tested in April 2025, 2024 reports tested through May 2025, and 2025 reports tested through February 2026.

## 1.2.33

- Make the Apple Notes history migration compatible with the app's statement parser by keeping note punctuation out of SQL delimiters.

## 1.2.32

- Import source-traceable Baiamonte history from Apple Notes, including 2022 variety yields, olive harvest evidence, bottled production, a historical inventory snapshot, and Nunzio work evidence without duplicating canonical workbook totals.
- Record September 23, 2025 as the confirmed Nerello harvest date with 8 people, 164 cassettes and 3,036 kg, and show exact sourced dates when switching dashboard years.
- Import the September 15 and 17, 2023 Baiamonte grape maturity reports as laboratory evidence while keeping them clearly separate from unconfirmed harvest dates.
- Filter the laboratory decision queue, report list and history to the year selected in the dashboard while retaining multi-year comparison charts.
- Assign every lab sample to an explicit vintage: grape and must reports follow their report year, while wine reports retain their linked wine-lot or selected vintage across calendar-year overlaps; repair existing mismatches automatically.
- Feed all valid prior vintage totals, weather/GDD history, exact sourced pick dates, maturity samples, variety-linked laboratory results and clearly labeled estate-level grape reports into future projection and harvest-readiness evidence.
- Preserve conflicting provisional/final quantities as audit notes and expose the Apple Notes evidence in Vineyard Records.

## 1.2.31

- Show source-traceable prior Baiamonte work, compensation and explicit labor hours on the dashboard for the selected historical year.
- Repair Italian day-first and month-only legacy dates already stored in the database, and retain explicit hour values from old payment descriptions.
- Keep current tasks and alerts out of historical-year views and label missing harvest dates honestly instead of implying that a completed historical vintage was not picked.
- Base the production conversion forecast on weighted reconciled grape and wine totals, and attach the available historical weather/GDD years as forecast evidence.

## 1.2.30

- Normalize historical color suffixes so “Nerello Mascalese / red” merges into the canonical Nerello Mascalese row instead of appearing as a duplicate variety.
- Keep the selected year's variety evidence in view instead of always showing the newest vintage.
- Hide current unassigned tank readings and generic current processes from prior-year cellar screens.
- Show reconciled historical grape and wine totals prominently when a prior year has summary evidence but no detailed cellar lots.

## 1.2.29

- Populate selected prior years from reconciled vintage summaries when detailed harvest lots or cellar lots were not historically recorded.
- Apply the year selector to vintage totals, variety cards and charts, cellar history, weather history, olives, treatments, finance, and year-dated work activity without inventing missing detail.
- Keep live weather and forecast values out of prior-year views and label summary-only harvest entries as historical workbook evidence.
- Verify every completed treatment is durably persisted before reporting success.
- Slow the Today TV alert ticker to approximately half its previous speed for comfortable reading.

## 1.2.28

- Import the legacy `BAIAMONTE 2024-2026` work/payment workbook and `Baiamonte Costs Worksheet` into source-traceable historical cost records.
- Include only Baiamonte/TNB expenses; exclude Società La Nave and mixed-company rows that do not provide a safe allocation.
- Retain payments separately from expenses, suppress duplicate Ture summaries, preserve Federico's unsplit 2023/2024 compensation period, and expose yearly expenses/payments in historical comparisons.
- Add historical cost records and the two legacy workbook inputs to the Records screen.

## 1.2.27

- Keep reconciled historical vintage comparisons from double-counting the workbook's `Vintage total` row alongside its individual grape rows.
- Prefer the explicit reconciled total when present and fall back to summing component varieties for older or partial imports.

## 1.2.26

- Add an animated TODAY marker to both TV Intelligence charts, positioned from the current vineyard-local calendar date across the annual temperature and rainfall timelines.
- Limit the marker animation to the visible Intelligence screen so unattended TV rotation does not spend rendering work on hidden charts.
- Keep an open payment/deposit form stable while it is being edited instead of letting the administrator page's background refresh close it and discard the entry.

## 1.2.25

- Allow multiple audited deposits and payments against one approved labor or contractor invoice, with running paid and balance totals plus payment history.
- Sort Approved time by worker by current-year hours, highest first.
- Recognize the working shared Meta/WhatsApp token when reporting Facebook and Instagram configuration health.

## 1.2.24

- Reconcile TV work-plan status from all linked canonical sources so a completed Apple Work Plan item cannot be reopened by a stale Google `needs_action` mirror.
- Deduplicate canonical tasks and shared reminders before calculating overdue and due-today totals.
- Show the live treatment decision window in Next seven days as a clearly labeled prediction requiring review/approval.
- Keep the Work Plan calendar consistent with completion status and render date-only events on their exact vineyard date.

## 1.2.23

- Add an administrator-only Delete record action to the labor correction window with an explicit confirmation prompt.
- Remove the selected labor row from totals and history while retaining its full prior contents in the administrator audit log.

## 1.2.22

- Make each labor-history row point to its exact source record instead of choosing an arbitrary entry that shares the same date.
- Treat a saved administrator correction on an approved imported/manual record as verification and move it from `verification_needed` to `unpaid` while preserving paid records.
- Show undated records as "Date needs correction" and list individual records so duplicate source rows can be corrected independently.

## 1.2.21

- Reflow the complete live label into a height-aware compact tablet layout instead of only adding a scroll container.
- Use a two-column vessel card and denser legal fields on portrait tablets, with an additional short-screen layout for landscape kiosk displays.
- Measure both visual-viewport dimensions and refresh the layout after browser chrome or orientation changes.

## 1.2.20

- Use Android WebView's live visual viewport height instead of a fixed CSS viewport so label content is not cut off by Fully Kiosk browser chrome or orientation changes.
- Give the screen label its own full-height touch scroller while preserving the fixed one-page A4 and 4×6 print layouts.
- Print vessels with a clean stainless outline and accurate liquid fill, without the screen-only glare and bubble layers that produced white diagonal artifacts in PDFs.

## 1.2.19

- Keep A4 labels on one landscape page with white print-safe charts, correctly sized vessel artwork and a compact four-column legal record.
- Rebuild the 4×6 thermal label as a true single-page compact record instead of clipping the lower fields.
- Make tablet labels switch to the stacked layout in portrait orientation even when Fully Kiosk reports a desktop-width viewport.
- Version label assets and disable caching on local display assets so provisioned tablets receive layout fixes immediately after reload.
- Let labor and contractor correction dialogs use the available screen width, scroll their form body and keep save/close controls reachable on short tablet windows.

## 1.2.18

- Draw each cellar label with the correct animated vessel silhouette, wine color, liquid level and fermentation activity instead of a generic horizontal fill bar.
- Show current liters, total liters, hL capacity and the calculated percentage together so vessel volume can be checked at a glance.
- Add a restrained Etna-eruption animation to the Baiamonte label identity, with faster activity during fermentation and full reduced-motion and print fallbacks.
- Add compact recent temperature, density, Brix and pH charts without crowding the core vessel identification.
- Update the legal identity to Azienda Agricola Tenuta Baiamonte S.S. and show Sebastiano Vinci's cellar phone beside his name on every tank label.

## 1.2.17

- Apply the Baiamonte favicon, Apple touch identity and installable PWA manifest across Vineyard Operations, crew entry, TV displays, enrollment and every public cellar label.
- Add a locally generated, no-third-party Start URL QR to the protected Fully Kiosk provisioning panel and link the official Fully factory-reset/device-owner QR generator for complete Android provisioning.

## 1.2.16

- Add a complete installable identity to tank labels and enrolled displays: favicon, Apple touch icon, Android/PWA manifest, maskable icon declaration, standalone/fullscreen metadata and platform theme colors.
- Keep each installed label's start URL and scope on the direct Nabu Casa label gateway.

## 1.2.15

- Register the label and MCP HTTPS gateways even when the installation intentionally keeps Home Assistant's stock login page.

## 1.2.14

- Pass saved enrollment, public label origin and iPad destination options into the running display services so the provisioning profile remains available after an app update.
- Restore the same runtime wiring for saved cellar sensors, planning cadence and account-role options.

## 1.2.13

- Serve the tokenized cellar-label and display-enrollment routes through the existing Home Assistant Cloud HTTPS connection without requiring Home Assistant login.
- Keep the public gateway read-only and restricted to labels, enrollment, brand artwork and display assets; Vineyard Operations administration remains authenticated.
- Allow the configured public label origin to include the hidden Home Assistant gateway path.

## 1.2.12

- Add factory-reset Android display enrollment with a private Fully Kiosk Start URL, hashed device identity, expiring six-digit pairing codes and audited approval or rejection.
- Allow each enrolled display to become either a reassignable tank label or the larger Vineyard Operations display routed to the dedicated `ipad` dashboard.
- Add audited reprovision controls that retire an old tank-tablet identity and return known hardware to fresh short-code pairing.
- Support an optional public HTTPS label origin so read-only tokenized labels can operate outside the vineyard VPN without Home Assistant authentication while administration remains protected.
- Keep the `ipad` password out of provisioning artifacts and direct that display to the configured external Home Assistant URL for a one-time persistent `ipad` login.
- Convert invalid contractor records into one editable, multi-line job invoice and keep fixed-price services in the normal payment workflow.
- Add the official cadastral-map reference plus an editable gold estate-boundary overlay to Atlas.
- Tighten the approved-labor layout and use the available lower edge of the TV Today screen without clipping its navigation.

## 1.2.11

- Separate Giancarlo and Carmela labor, presence and payment totals by exact identity instead of their shared Pafumi surname.
- Add one-off contractor jobs and services, including water delivery, transport, equipment, materials, fuel and tools, to the labor entry and payment workflow.
- Keep reimbursable expenses separate from hourly labor while allowing approved manual labor and fixed-price work to enter the audited payment queue.
- Validate custom workers, hourly entries and fixed-price costs at the labor endpoint and add regression coverage for sibling identity isolation.

## 1.2.10

- Keep operators in Inbox & Review after saving, approving or rejecting incoming information instead of resetting the application to Today.
- Make AI-draft and review modal controls resilient to list rerenders, show an in-dialog save result and add a quick audited rejection form with clear reasons.
- Cache Facebook and Instagram posts between views, refresh incrementally only on request, show compact publishing statistics and support direct JPG, PNG or WebP photo uploads.
- Keep the tank-label release regression check valid across later add-on versions instead of pinning it permanently to 1.2.4.

## 1.2.9

- Route the Manager WhatsApp menu's live operational choices through verified MariaDB and Home Assistant snapshots, with concise AI explanation only when the configured assistant is available.
- Default replies to the medium received, retain explicit text, voice and combined preferences, and use saved language, message wording and country code to choose English or Italian.
- Make address-book saves report success independently from a delayed communications refresh and move live WhatsApp snapshot construction into its own domain module.

## 1.2.8

- Give Vineyard Overview a dashboard-outline sidebar icon so Vineyard Operations remains the only grape icon in the Home Assistant left rail.

## 1.2.7

- Replace every visible Vineyard Overview top-bar label with a distinct destination icon while retaining view titles for tooltips and accessibility.
- Align Home, Cameras, Security, Weather, Systems, Harvest, Media and AI navigation with the icon vocabulary already used by the dedicated iPad and administrator dashboards.
- Refresh the editable Home Assistant sidebar icons for Overview and Map while retaining the already-consistent Vineyard Overview and Admin identities.
- Make the mobile vineyard Atlas map recalculate its Leaflet canvas when the hidden view opens, its container resizes or the phone rotates, preventing the persistent partial-tile gray map.

## 1.2.6

- Reorganize Agronomy & Cellar Control around compact task shortcuts for vessel readings, the tank register, wine labels, harvest transfers, treatments and blend planning.
- Collapse the tank register, blend planning and legal-label administration by default while keeping the daily vessel-reading workflow immediately available.
- Separate wine/legal data, label-tablet assignments and retired records into focused expandable sections without changing existing tank-label or print behavior.

## 1.2.5

- Verify the visitor-facing public homepage after each vineyard-feed publish so Website status cannot remain green when only the receiver endpoint is reachable.

## 1.2.4

- Restrict the public vintage feed to Grecanico, Grenache and Nerello Mascalese so internal Blend and Other planning placeholders never appear on the website.
- Keep vineyard hectares and parcel/block counts private while retaining the public vine count; sanitize both newly published and previously stored website payloads.
- Retire the legacy workbook's Blend and Other grape-variety placeholders and cancel only their unapproved scheduled harvest plans while preserving the separate Nerello/Grenache blend-production program.
- Keep Blend and Other out of MCP harvest reports and prevent future workbook imports from recreating either placeholder as a grape variety.

## 1.2.3

- Add complete numbered English and Italian WhatsApp menus for Reception, Reporter and Manager assistants, with deterministic routes for weather, work, harvest, treatments, cellar, cameras, presence, power, traffic and Etna.
- Let contacts change assistant language with ENGLISH, ITALIANO or LANGUAGE AUTO and keep the existing text, voice, both and match-received reply preferences.
- Add an explicit HUMAN/PERSONA handoff, focused clarification prompts and safe next steps whenever a request is unclear, unsupported or missing live data.
- Keep AI outages from generating a new urgent notice for every message: retain the message, record the integration failure and return a concise MENU/HUMAN recovery path.

## 1.2.2

- Reduce Eufy load by increasing the bridge polling interval from 10 to 30 seconds while retaining push-driven events.
- Make TV camera pages reuse the one-at-a-time scheduler's durable snapshots for up to 30 minutes instead of opening new P2P sessions whenever the page appears.
- Refresh camera walls no more than every five minutes, clearly mark older snapshots, and retain the visible last-good image when a refresh fails.
- Keep upstream camera requests serialized with exponential retry backoff so sleeping or offline cameras do not disrupt the rest of the wall.

## 1.2.1

- Add an explicit Red, White or Rosé wine-color choice to manual cellar readings and legal wine profiles, and carry the matching liquid tint through operations, TV and tank-label displays.
- Keep the current administration section and scroll position after successful cellar or tablet saves instead of returning operators to Today.
- Add controlled vineyard contents, cellar stage and legal processing-phase choices, while keeping an explicit Other contents field for exceptional records.
- Add tank renaming, date-based next checks, cantiniere and complete Tenuta Baiamonte legal identity fields to the editable tank register and live/print labels.
- Fix Aging tank saves by migrating all supported vessel types and by mapping manual process stages safely onto the narrower wine-lot lifecycle.
- Add compact payroll totals to Finance and system documentation, show social publishing readiness separately from optional recent-post readback, and improve navigation icons and cellar-card spacing.

## 1.2.0

- Replace the Mac Home Assistant payroll month interaction with a compact inline editor made from ordinary month buttons and a numeric year field. It no longer invokes a native month picker, dialog, focus trap, browser-history transition or page-level scroll lock.
- Split the browser application into focused payroll, messaging, cellar, alerts and harvest modules while preserving the existing routes, API contracts and shared application state. The core `app.js` is reduced from about 362 KB to about 243 KB.
- Introduce matching backend domain boundaries for payroll policy, WhatsApp event handling, cellar migration, alert transitions and harvest blend calculations. Existing call sites retain compatibility aliases so the separation can continue safely in later releases.
- Add assembled-source regression helpers so domain behavior remains covered after extraction, and cache-bust every new module with the packaged add-on version.

## 1.1.12

- Remove placeholder Blend and Other varieties from operational harvest dates, projections and calendar output.
- Keep only the latest power-restoration notice open and clear it after the short recovery window.
- Make the scheduled complete refresh recover only stale sources while preserving a true full refresh for manual runs.
- Align the API and packaged add-on version metadata and add regression coverage for the cleanup behavior.

## 1.1.11

- Remove the monthly payroll action from the native HTML dialog path that still crashed Home Assistant's Mac WebView.
- Open monthly attendance in a lightweight in-page sheet with explicit Month and Year selectors and no modal, autofocus or browser-history transition.
- Keep the same audited monthly-total API and add a regression check that forbids `showModal()` from returning to this action.

## 1.1.10

- Replace the native monthly payroll date picker with stable Month and Year selectors for Home Assistant's embedded Mac browser.
- Preserve the existing `YYYY-MM` monthly attendance record and decimal total-hours workflow without opening a crash-prone native picker.
- Add a regression check that prevents the incompatible monthly input from returning.

## 1.1.9

- Add an authoritative vintage blend program for the three finished wines: 100% Grecanico, Nerello with adjustable Grenache, and the remaining 100% Grenache.
- Calculate the Grenache component as a percentage of the finished Nerello blend, including exact kilograms, 15 kg whole-crate picking target, rounding surplus and available-fruit shortage.
- Switch Today to a live additional-crate target as soon as recorded Nerello picking begins and recalculate it after each Nerello or Grenache harvest lot.
- Add an Agronomy administrator control for blend percentage, crate weight, juice yield and safe tank working fill, plus a non-destructive scenario calculator.
- Show predicted liters, 750 ml bottles, required gross vessel capacity and fitting current tanks for all three wines in Agronomy, Grapes and Projections.

## 1.1.8

- Repair the TV disease-pressure sparklines on Samsung browsers by isolating their tiny 0–100 scale from the large risk-score typography.
- Bound and clip each rolling trend plot inside its card so axis labels and lines cannot overflow into adjacent pressure cards.

## 1.1.7

- Print the selected tank's current live legal label directly from Agronomy & Cellar administration.
- Offer a complete A4 landscape record and a compact high-contrast 4×6-inch UPS-style thermal label.
- Reload the authoritative tank and wine record before opening the browser print dialog so printed labels do not silently use stale admin-form data.

## 1.1.6

- Backfill permanent legal-label tokens for every active cellar tank during startup, including vessels installed before the label service was added.
- Keep all tank and tablet label links on the unauthenticated vineyard VPN endpoint at `http://192.168.0.10:8102`, even when administration is opened through another hostname.

## 1.1.5

- Add a dedicated branded cellar-label kiosk service on port 8102 with one stable, auto-refreshing URL for every active tank.
- Store origin, denomination, vintage, wine type, contents, processing phase, racking history and enologist confirmation with the wine lot so legal identity follows the wine through tank transfers.
- Keep live capacity, volume, level, temperature, density, Brix and pH sourced from each tank's selected manual or sensor mode.
- Retire a tank's live kiosk label without deleting its wine, transfer, legal or audit history, and expose retired labels in a read-only cellar archive.
- Register or retire Android label tablets and reassign each tablet's permanent kiosk URL to a different physical tank without changing the URL saved on the device.
- Present the legal identity in a polished Baiamonte display with the estate logo, restrained cellar motion, animated vessel level and fault-safe last-known readings.

## 1.1.4

- Keep WhatsApp alert delivery reliable for configured recipients, with durable templates, actionable diagnostics and separate delivery evidence.
- Compact the Agronomy & Cellar workspace and preserve the correct physical vessel type, icon and stage animation across the dashboard and TV.
- Fit the TV Today view safely inside Samsung 1080p screens, reduce the harvest-calendar typography and show same-month grape dates as one compact sequence.

## 1.1.3

- Keeps the on-site GW2000 station authoritative and gives delayed observations 48 hours to arrive before using any fallback.
- Replays Home Assistant Recorder history in small scheduled batches and fills only persistent missing days from the labelled Open-Meteo historical archive.
- Prevents fallback observations from overwriting on-site readings or double-counting daily GDD.
- Corrects seasonal GDD and harvest projection selection, recalculates the three grape forecasts, and shows their dates and evidence clearly on the Today and TV views.
- Preserves available historical fields while repairing gaps and reports weather coverage and archive-backfill progress in processing status.

## 1.1.2

- Consolidate legacy individually approved labor rows into one employee/month payment block while preserving each daily record inside its audit detail.
- Show all three authoritative predicted or completed grape harvest dates on TV Today, using the same recommendation priority as Vineyard Operations instead of a stale planned-date field.
- Replace the compressed disease-pressure bar strips with labelled, high-contrast rolling trend lines sized for television viewing.
- Let the agronomist choose each cellar vessel's physical type independently of manual/sensor mode, and carry the selected animated tank, fermenter, aging vessel, barrel, amphora, demijohn, harvest bin or press shape through dashboard and TV views.

## 1.1.1

- Fix the Agronomy & Cellar Control dashboard and related write actions to use the authoritative season ID returned by the shared season helper.

## 1.1.0

- Convert every existing configured cellar vessel into an explicit, editable manual tank while retaining a protected sensor mode for future Home Assistant tank sensors.
- Add the Agronomy & Cellar Control workspace for manual readings, tank creation and safe retirement, maintenance, cellar-stage updates and treatment-program review.
- Trace each picking lot into its cellar lot and current tank, preserving the chain from grape harvest through cellar operations.
- Show all three grape harvest dates or completed picking dates on Today and shorten the Operations and Admin navigation labels.
- Keep sensor entity mapping exclusively in Home Assistant App Configuration; sensor-mode tanks reject accidental manual readings.

## 1.0.47

- Split Apple Reminders into two strict, disjoint desired-state feeds: general work only in **Baiamonte** and planned treatments only in **Baiamonte Treatments**.
- Stop treatment-list imports from republishing into the shared Google/general task store, preventing the round trip that recreated treatment and general reminders together.
- Add explicit cross-list reconciliation output so the Mac sync can remove existing wrong-list copies without approving, applying or otherwise changing a treatment record.

## 1.0.46

- Add a separately monitored **Harvest readiness & projections** schedule that runs after GW2000 history and before calendar/task synchronization.
- Recalculate auditable provisional harvest dates from GDD pace, recent weather, maturity samples, grape labs, phenology, scouting, prior vintages, open work, treatment PHI and available cellar capacity.
- Add an optional evidence-cached AI review with bounded timing adjustments, explicit missing-evidence notes and usage tracking; AI remains decision support and cannot approve or move a protected harvest plan.
- Preserve confirmed, approved, in-progress, completed and held harvest dates while updating only draft or provisional plans in the authoritative database.
- Feed the same current dates into Today, Grapes & Vintage, TV, calendar/tasks, WhatsApp intelligence and the public website, with approved human plans taking precedence over model forecasts.

## 1.0.45

- Capture one genuinely new camera frame every two minutes by default, rotating safely through the configured inventory without opening simultaneous camera streams.
- Keep cached and last-good images available without falsely advancing the timestamp of the last real capture.
- Send manager-only and cistern cameras directly to Home Assistant instead of first requesting the TV-only camera route, and retry one transient Supervisor DNS failure after an outage.

## 1.0.44

- Keep every approved inbound timesheet together as one employee payment block instead of showing a separate payment card for each reported day.
- Provide one audited **Mark block paid** action while retaining the individual dates, hours, notes and reimbursements in an expandable record list.
- Validate that every record in a block belongs to the same employee and source timesheet before recording payment atomically.

## 1.0.43

- Finish applying the Baiamonte login branding before exposing the Home Assistant MCP proxy, so a branding failure cannot leave a partially initialized integration.
- Restore the stock login page without registering the Baiamonte MCP route, and rely on Home Assistant's supported route handling instead of an incompatible custom `OPTIONS` method.

## 1.0.42

- Make the Operations/Admin mode switch use delegated click handling so it remains responsive inside Home Assistant ingress and mobile WebViews.
- Route tab activation through one reliable view controller, including Payroll & Labor, system control, documentation and their data refresh hooks.

## 1.0.41

- Keep stored operational alerts visible even if legacy WhatsApp/email inbox reconciliation encounters a bad record.
- Preserve alert type, source and severity in the Today fallback response, with urgent alerts ordered first.
- Distinguish an alert refresh failure from a healthy system with no active alerts instead of silently showing an empty list.

## 1.0.40

- Put approved legacy Apple Messages and imported labor records with an unresolved payment state into the employee payment queue without changing their recorded hours or worker attribution.
- Keep one source message split into independently editable, approvable and payable worker reviews whenever Giancarlo reports hours for more than one named person.
- Merge a seeded short worker identity such as **Nunzio** into the matching Home Assistant person such as **Nunzio Testa**, keeping one labor card while preserving all aliases, services, hours and payment records.

## 1.0.39

- Let administrators review a timesheet as dated daily lines or as a single monthly total without inventing unsupported work dates.
- Keep unsaved worker, period, hours, notes and reimbursement edits while the dashboard refreshes, and show a prominent labor-plus-expenses total before approval.
- Include imported approved timesheets and linked reimbursements in the worker payment queue, with a separate audited **Mark paid** step.
- Consolidate duplicate labor-person cards by normalized worker name while retaining every underlying labor record.

## 1.0.38

- Add editable reimbursable expense rows to incoming timesheet review for fuel, tools, materials, delivery, services and other verified costs.
- Keep reimbursements separate from labor-hour calculations while linking approved costs to the same employee and unpaid payment queue.
- Treat either the Mac intake API key or the MCP bearer token as a valid Mac/Codex connection, and show the exact missing fields for Facebook and Instagram instead of a generic setup warning.

## 1.0.37

- Exclude entrance, vineyard and Etna camera pages from Pi Zero low-power rotation after the WPE threaded compositor was observed faulting on live camera content; larger kiosks retain every camera page.

## 1.0.36

- Add an administrator-only System documentation page with live service links, ports, safe API references, role summaries and connection readiness while never returning passwords or tokens.
- Start authorized users on Operations → Today on a fresh Vineyard Operations launch; explicit deep links and the dedicated hourly-worker portal continue to open their requested page.

## 1.0.35

- Reduce the Pi Zero clock refresh from every second to every 15 seconds, lowering continuous WebKit layout work while preserving the minute-accurate TV clock.

## 1.0.34

- Make People and Payroll refreshes perform a fresh Home Assistant read, show an exact success count or failure reason, and retain the existing directory when a refresh fails.
- Keep the administrator People and Payroll pages full-width and stable on narrow Apple and Android screens, with one readable person card per row on phones.
- Let hourly and seasonal workers submit one-off services such as water delivery, materials or transport with receipts; review them separately and queue approved charges alongside labor for payment.
- Let an administrator assign retained records from an unidentified part-time worker to the correct named worker without discarding the original labor history or audit trail.
- Restore AIS vessel positions on the TV with a bounded fallback marker layer; live targets remain primary and stale cached positions are clearly faded and labelled as last known instead of silently leaving the map blank.
- Preserve unsaved timesheet edits across background status refreshes so employee selection, dates, hours and notes no longer disappear during approval.
- Add a monthly-total attendance entry for Giancarlo without inventing unsupported daily shifts, while retaining the dated workflow for hourly workers.
- Keep labor-history expansion state across refreshes and compact worker summaries into a denser responsive grid with history opened only when needed.

## 1.0.33

- Keep Pi Zero map frames asleep during the dashboard data refresh as well as initial page load, preventing the refresh from waking every hidden map and blocking page rotation.

## 1.0.32

- Keep hidden live-map frames fully asleep on Pi Zero and load only the map belonging to the visible page, preventing background map rendering from consuming the single CPU core.

## 1.0.31

- Delay hidden ADS-B, AIS and weather map frames on Pi Zero kiosks until the browser needs their dashboard section, improving the first display and reducing unnecessary startup work.

## 1.0.30

- Cache versioned TV styles, scripts, images and proxied map assets so the Pi Zero reuses them instead of downloading them again.
- Automatically use a low-power display mode in Cog/WPE kiosks, removing costly decorative animation while preserving live vineyard data and page rotation.

## 1.0.29

- Recover member rosters for retained WhatsApp groups that are absent from the bulk participating-group response by requesting their metadata individually.
- Keep group rosters current after membership changes and show a clear explanation when WhatsApp retains a group title but no longer exposes its members.

## 1.0.28

- Prioritize every visible WhatsApp group before direct chats when requesting older history, removing the earlier 25-chat cutoff that could exclude group conversations.
- Synchronize and display group participants with resolved contact names and phone identifiers where WhatsApp makes them available.
- Restrict Mac/phone address-book imports to identities already visible in the linked WhatsApp account and remove unrelated address-book rows left by the first importer.

## 1.0.27

- Pair WhatsApp phone-number and LID identities in both directions, remove duplicate contact rows and apply learned names dynamically to retained conversations.
- Import an exported phone address book (`.vcf`) so private phone contact names can be matched to synchronized WhatsApp chats even when the linked-device protocol withholds those names.
- Add downloadable chat backups and a safe relink flow that preserves retained chats, learned names and administrator settings while replacing the linked-device credential.
- Add an unmistakable full-width Save account settings control at the bottom of each system-account card.

## 1.0.26

- Resolve QR-linked WhatsApp LID contacts through phone mappings, contact events, chat titles, group metadata and sender profile names without letting later numeric placeholders overwrite learned names.
- Add explicit prior-chat synchronization with retained history counts, safe append handling that does not re-ingest old messages, and clear relink guidance when WhatsApp did not supply an initial history seed.
- Let administrators name any remaining unresolved linked-account contact directly; saved names persist across refreshes and reconnects.

## 1.0.25

- Keep inbound and outbound WhatsApp health as separate sender-specific status lights, including the latest outbound failure instead of treating any historical send as proof that the selected number works.
- Record the Meta phone-number ID with inbound, text and media events so production and test traffic can no longer contaminate one another's status.
- Persist the selected production or test sender while saving TV and other GUI settings, and keep its matching token, business account and template library active after refreshes and restarts.

## 1.0.24

- Reorganize each linked WhatsApp system account into full-width collapsible Contacts, Groups and Membership sections so names and controls remain readable instead of being squeezed into narrow columns.
- Increase mobile touch targets and stack identity, action, selector and add-contact controls cleanly inside the Home Assistant mobile application.
- Constrain the WhatsApp conversation window to the real viewport, keep it centered, and stack its reply control on narrow screens so dialogs can no longer extend beyond or slide off the page.

## 1.0.23

- Synchronize participating groups and their members immediately after a QR-linked WhatsApp account connects, with a manual **Refresh contacts & groups** control for existing sessions.
- Request the linked account's available recent chat history, contacts and chats, and retain the synchronized catalogue and recent messages across Vineyard Operations restarts.
- Keep historical synchronization read-only while routing only newly received messages from administrator-selected contacts or groups into the existing review-and-approval intake flow.
- Expose catalogue refresh time and errors in Messaging admin, and make selected-group ingestion explicit in the group picker.

## 1.0.22

- Repair QR pairing against the current WhatsApp handshake by using the live WhatsApp Web client version instead of Baileys' stale bundled registration version.
- Upgrade the QR-linked bridge to Baileys 6.7.24, expose the active Web client version and retain the real disconnect status in administrator diagnostics.
- Bound reconnect attempts with backoff so a rejected pairing cannot create a rapid background retry loop.

## 1.0.21

- Add one narrow Home Assistant Cloud HTTPS route for the authenticated Vineyard Operations MCP protocol so managed Codex tasks can reach the server without exposing MariaDB or other add-on ports.
- Preserve the existing MCP bearer-token validation and forward MCP session/protocol headers and streamed responses through the TLS edge.
- Repair QR-linked WhatsApp account startup across the Alpine/Node module export shapes used by the packaged Baileys client, restore QR generation for both independent system accounts and move off the vulnerable 6.7.18 release to patched 6.7.22.

## 1.0.20

- Make the Home Assistant Person record authoritative for each estate team member's name, picture, presence entity and linked Home Assistant user ID.
- Preserve Vineyard Operations as the owner only of estate role, application access, hourly-labor settings and payroll history.
- Reconnect renamed Person entities by stable Home Assistant user ID and conservative username/name aliases so a rename does not create a duplicate worker or detach prior labor history.
- Use the live Home Assistant Person name on the private worker dashboard instead of an older saved profile or add-on display-name value.
## 1.0.19

- Keep a sleeping or temporarily unreachable camera from creating an estate-wide processing error; retain its last good image, rotate it to the back of the refresh queue and retry later.
- Reuse the serialized TV camera endpoint first and the supported Supervisor camera API second, removing obsolete internal camera hostnames that could mask the useful failure with a DNS error.
- Treat a successful authenticated Meta sender lookup as connected even when Meta omits its optional platform type, and distinguish saved configuration from a genuine live connection failure in Messaging admin.

## 1.0.18

- Show the private clock-in workspace only for people explicitly marked as hourly labor in the Estate team profile; other worker and operations accounts keep their normal views.
- Standardize estate roles with an administrator dropdown and reuse the saved role across People, presence, labor and worker context without overwriting existing legacy roles.
- Let authorized operations users mark a planned treatment complete with an actual date and optional completion notes while retaining the plan and immutable audit history.
- Repair the multi-year cellar overlay by ordering vintages, labeling units and redrawing the chart only after its tab or expandable section is visible.
- Replace indefinite worker-profile loading with a clear account assignment state and a safe display-name fallback during profile refresh.
- Add a configurable Camera snapshot cache process that refreshes only the oldest selected camera per run, saves last-good images and honors the existing camera failure backoff.

## 1.0.17

- Keep the Estate team directory names and live details synchronized with Home Assistant Person entities while retaining Vineyard Operations access and labor settings.
- Replace the fragile TV Mount Etna illustration with a Samsung-compatible animated SVG that clearly distinguishes normal monitoring from active conditions.
- Replace raw comma-separated TV camera configuration with a searchable Home Assistant camera selector, availability labels, select-available and clear actions.
- Require an explicit employee selection for each incoming timesheet so a reporter can submit separate hours for themselves and another worker without mixing approvals.
- Open the most recent retained cistern camera image, estimated level, confidence and capture time directly from the Today cistern card.
- Separate treatment forecasts and planned work from verified completed applications, with cancelled or rejected records excluded from the active forecast while retained in full history.

## 1.0.16

- Keep Estate team & presence synchronized with every Home Assistant Person, automatically adding new people to the directory while retaining their live person and tracker entities.
- Add an administrator-owned profile for each person with Home Assistant username, Vineyard Operations access level, estate role and optional hourly-labor tracking.
- Keep finance permission independent from person access levels so Operations and Worker assignments never broaden private finance access.
- Separate the timesheet sender from the employee whose hours are being reviewed, show daily rows and totals compactly, and keep reported expenses outside labor approval.
- Prevent horizontal mobile page drift across every Operations, Admin and worker view and reset stray horizontal position when changing pages.

## 1.0.15

- Let each QR-linked system WhatsApp account interact with all contacts or only administrator-selected contacts, independently for both accounts.
- Enforce the same contact scope for inbound monitoring and outbound messages while keeping group selection separate.
- Keep Meta Business Manager, Reception assistants, templates, webhooks, delivery receipts and review intake isolated from the two linked system accounts.
- Pack the mobile Operations and Admin menus into a continuous three-column flow without empty grid cells between navigation sections.
- Keep worker navigation English-only and remove personal names from the worker welcome header while retaining bilingual work instructions.
- Restrict each worker's waiting-approval records and pay summary to the currently logged-in worker; cross-worker payroll remains available only in the administrator view.
- Personalize the private clock-in card with the authenticated worker's name, waiting hours, approved amount due and paid-to-date totals.
- Replace the oversized administrator labor dump with a compact searchable worker/payment filter, live entry/hour/cost totals and expandable audited rows.
- Give every labor user a compact Apple- and Android-friendly personal workspace with clock-in/out, a live timer, assigned work, editable pending time, expenses, photos, private pay totals and locked history.
- Route the Mattia and Carmela accounts directly to that minimal worker-only dashboard, even if broader account lists are changed later.
- Format manual labor entry as a clear single-employee form and reject mixed-worker timesheet approvals so hours are reviewed and locked per employee.
- Split People, Payroll & labor and System control into independent administrator pages instead of one oversized linked surface.
- Restore the TV display after removing the retired iMessage bridge by repairing the communications payload and serving both `/` and `/tv` on the kiosk port.

## 1.0.14

- Rebuild the mobile header into a compact, stable two-row layout so the Baiamonte brand, year, refresh and menu controls remain fully visible.
- Give the Operations/Admin switch its own full-width row and replace the bulky active-section label with a small gold navigation indicator.

## 1.0.13

- Fix the Home Assistant image build for the QR-linked WhatsApp system accounts by including the Git client required by the Baileys dependency during installation.

## 1.0.12

- Add two independent QR-linked WhatsApp system accounts with persistent sessions, clear linked-state diagnostics and selectable direct chats or groups for ingestion.
- Keep the official Meta Business API entirely separate, including its registered senders, templates, webhooks, assistants, native groups and delivery log.
- Give each system account its own label, direct/group filters, selected-chat list and administrator-controlled send permission; sending is limited to chats already visible on that linked account.
- Triage linked-account messages and attachments through the existing AI review workflow, quietly archive ordinary conversation, retain material vineyard information, and deduplicate overlapping Mac or linked-account intake by sender, time, text and attachment hash.
- Replace the legacy iMessage workspace, routes and webhook with the compact two-account system view.
- Add a synchronized contact book, recent-chat view and explicit administrator approval or rejection for WhatsApp group invitations and pending join requests.
- Move system WhatsApp, Meta Business messaging and social publishing into the Admin navigation and enforce the same administrator boundary on every related read, send, configuration and membership endpoint.
- Keep routine Operations navigation focused on vineyard work, review and decisions while grouping finance, payroll, messaging, publishing, alerts and system controls naturally under Admin.
- Rebuild the TV Work Plan into an action-first board with overdue and today work, a deduplicated seven-day plan and the upcoming Baiamonte calendar; completed and stale items no longer clutter rotation.

## 1.0.11

- Add a simple bilingual Baiamonte worker portal for the existing Giancarlo, Luca, Mattia and Carmela Home Assistant accounts with clock-in/out, current work, work photos and optional expenses.
- Let workers correct submitted or returned time and work details before approval, visibly mark time edits, and retain every change in the audit log.
- Add an administrator queue to compare worker submissions with GPS/person or camera evidence, display an evidence confidence rating, approve and lock records, or return them for correction.
- Queue approved records for payment instead of treating approval as payment, and add one audited **Mark paid** action with due and paid dates.
- Keep approved hours, compensation, payment state and prior history read-only in the worker portal, with MariaDB remaining authoritative for labor reconciliation.
- Reorganize the complete navigation without removing data, including separate administrator and operations modes plus direct Payroll & labor and System control tabs.

## 1.0.10

- Add an administrator timesheet review gate in Operations Control with editable worker, date, hours, rate and work-note rows before approval.
- Cross-reference reported days with retained Home Assistant person, phone/GPS and recognized-camera history as supporting evidence, clearly marking missing telemetry as unknown rather than absence.
- Approve all reviewed daily rows in one transaction, retain exact duplicates without creating another entry, and preserve the source and approval evidence in the audit log.
- Allow audited corrections to existing labor entries directly from worker history and the full labor log, with recalculated labor cost when hours or rate change.

## 1.0.9

- Add compact year-over-year disease and stress screening charts to Treatments, including monthly average and peak lines for every recorded pressure type and expandable prediction evidence.
- Make resolved Issues & Decisions leave the active work list immediately and remain available in a compact resolved/deferred history.
- Compact the Alerts & Inbox workspace while keeping active alerts, review items, filters and full notice details accessible.

## 1.0.8

- Call Home Assistant's write-only Google Tasks services without requesting unsupported response data, allowing existing Vineyard Operations work to publish to the shared Baiamonte task list.

## 1.0.7

- Keep Calendar & Tasks on Home Assistant's supported Supervisor Core proxy and retry short post-restart interruptions instead of falling through to unauthenticated internal hostnames.
- Report a concise actionable planning error only after three failed attempts, without exposing credentials or replacing the original failure with an unrelated DNS message.

## 1.0.5

- Separate per-message WhatsApp delivery and assistant failures from estate-wide integration health, keeping message details in Communications without raising a false vineyard-service outage.
- Keep one live weather, laboratory, overdue-work and cellar-check alert per condition, resolve it when the condition clears, and retire duplicate date-based alerts from earlier releases.
- Give Home Assistant persistent alerts stable IDs and dismiss them when their underlying condition is resolved or acknowledged in Operations Control.
- Automatically archive harmless analyzed messages that contain no vineyard facts, questions, proposed records, or review requirement while retaining their source and audit history.
- Add compact one-tap “No action” and bulk routine-WhatsApp cleanup controls, and replace slow sequential Operations Control error clearing with one transactional request.
- Make Gmail dialog actions reliable through delegated controls and show immediate success or error feedback inside the open message.

## 1.0.4

- Rebuild Finance as a compact review surface with collapsible open-items, inventory, performance and accounting-document sections.
- Add source-backed receivable, payable, VAT, overdue-document, sync-freshness and inventory-count review indicators while keeping Fatture in Cloud authoritative for accounting.
- Add current inventory quantities, bottle totals, stock value, stale-count warnings and a direct inventory-count action without exposing Finance to kiosk or standard users.

## 1.0.3

- Keep qualifying Linguaglossa/Etna earthquakes active for the full Europe/Rome calendar day and reopen the matching alert if an earlier refresh resolved it prematurely.
- Wire the configured WhatsApp test sender into the runtime, retain production and test senders together, and clear recovered DNS/channel transport errors without hiding message-delivery failures.
- Restore Home Assistant's native frontend and authorization route for Companion app sign-in while retaining the full Tenuta Baiamonte browser login treatment.

## 1.0.2

- Retain qualifying nearby earthquakes for the complete Europe/Rome calendar day, normalize INGV FDSN timestamps as explicit UTC, and reopen an event alert if an earlier refresh resolved it prematurely.
- Pass the saved Meta test-sender settings into the app runtime and clear only recovered WhatsApp DNS/transport errors after a successful live connection check, while preserving failed-message audit history.

## 1.0.1

- Upgrade already-versioned Baiamonte login bundles and image assets safely, ensuring mobile browsers actually receive the new cache-busted login after an app update.

## 1.0.0

- Promote Vineyard Operations to its first stable release after a full runtime, database, Home Assistant and TV-display audit.
- Cache the large Home Assistant state inventory briefly and use the Supervisor Core proxy exclusively, reducing repeated work and eliminating invalid fallback authentication attempts.
- Treat temporary cistern-camera and WhatsApp connectivity failures as recoverable monitored conditions, retain the last accepted cistern estimate, retry transient WhatsApp checks and automatically clear recovered alerts.
- Reuse one live cistern or integration-failure alert instead of creating daily duplicates, while preserving resolved audit history.
- Keep the TV disease and stress-pressure grid inside its card at large-screen resolutions.
- Show one Today alert per type, rotate additional alerts of the same type, and slow the alert ticker according to its message length.
- Publish a new cache-busted Baiamonte login handoff that uses Home Assistant's current authorization component and avoids the stale Brotli/gzip frontend path seen on mobile browsers.

## 0.25.32

- Raise a specific intervention alert when the OpenAI API key, quota/credits or token limit blocks analysis, retain the exact safe error and failed feature in Control, and clear the alert after the next successful AI request.

## 0.25.31

- Keep up to three critical Today findings visible together in the red alert rail instead of hiding them behind timed rotation.
- Retain all active alert text in the scrolling ticker when more than three findings exist.
- Detect an unplanned return after a power or host interruption, retain the restoration finding for the day, and notify configured Home Assistant, email and WhatsApp recipients with the measured monitoring gap.
- Keep planned upgrades and Core restarts from producing false power-restoration alerts by recording a graceful shutdown marker.
- Make AI cost control denser and more useful with today's spend, today's requests and tokens, month-to-date spend, month-end projection, budget percentage, average request cost, cache efficiency, feature detail and model rates.

## 0.25.30

- Keep answered WhatsApp questions in Recent Communications while removing them from the TV Needs Review queue.
- Limit Needs Review to genuinely unprocessed items, failed processing, pending approvals and pending manager controls.
- Add live-condition icons, a compact current-weather card and restrained animated weather scenes to the TV Weather page.
- Route the normal Home Assistant sign-in handoff through a fresh cache-busted Baiamonte page, matching the proven Miami Home Assistant behavior while retaining the stock authentication controls.
- Add the Baiamonte icon and logo to the branding integration and give its Home Assistant detail page a clean estate-facing name.

## 0.25.29

- Reconcile every successfully handled WhatsApp notice regardless of the AI classification label, including older camera and weather requests that were misclassified as records.
- Keep generic newsletter and account-email questions out of Priority Notices while retaining their full message and analysis in Communications.

## 0.25.28

- Mark approvals, failures and other exceptions explicitly as Action needed, allowing legacy unmarked question cards to leave Today while remaining available in the Communications history.

## 0.25.27

- Treat Today Priority Notices as an intervention queue: a successfully answered WhatsApp question closes its notice only after the reply is accepted for sending.
- Keep approval requests, failed assistant replies, disabled-review routing, daily-limit exceptions and failed controls visible until a person intervenes.
- Reconcile earlier WhatsApp question notices that already have an approved, rejected, archived or successfully answered disposition without deleting their source messages or audit history.

## 0.25.26

- Prioritize today's Etna and nearby-earthquake records ahead of older critical alerts in the bounded TV payload, so a seismic warning cannot be crowded out by historical cistern or system alerts.
- Rebuild the TV disease and stress card around the lead current risk, 14-day direction, compact comparative scores, recommended field action and visible agronomist-review status.

## 0.25.25

- Retain Etna and nearby-earthquake findings on Today and TV through the full database-local calendar day in which they occurred.
- Mark a cleared condition as a recent event rather than active, while preserving its time, explanation, animation and ticker until the day ends.

## 0.25.24

- Keep current Etna activity and nearby-earthquake findings visible in the TV Today urgent area until the official source condition clears.
- Automatically resolve obsolete Etna and seismic alerts on the next successful official-source refresh instead of leaving stale warnings open.
- Rotate multiple urgent findings without allowing a cistern warning to hide a seismic event, with distinct restrained earthquake and volcanic motion treatments.
- Preserve the original alert description and type in the TV payload so the finding explains what happened and why it remains active.

## 0.25.23

- Restyle the Home Assistant sign-in page with the Baiamonte charcoal, wine and gold visual system while retaining the stock authorization controls.
- Install the required logo assets and enable the guarded branding integration automatically, with a timestamped configuration backup and a single Core restart required.

## 0.25.22

- Switch nearby-earthquake monitoring to the official national INGV FDSN feed and create distance/magnitude-guarded alerts within minutes.
- Show current earthquake and Etna notices with restrained siren beacons and scrolling alert text on Today, Etna, and TV pages.
- Add a safe “Flush completed” intake action that archives approved and rejected items, clears them from active/TV views, and retains source files and audit history.
- Populate the WhatsApp Manager camera selector from the live Home Assistant camera catalog and provide a one-click TV/default selection.
- Add the Mobile Safari-tested Tenuta Baiamonte login treatment while preserving Home Assistant's stock authorization component.
- Keep an atomic stock-page backup and refuse to patch an unknown frontend layout.

## 0.25.21

- Fixes upgrades from `0.25.19` by making the newly added Meta test WhatsApp Business Account ID backward-compatible with existing saved app options.
- Preserves the configured production WhatsApp sender and all existing credentials while allowing the optional test sender to remain unset.

## 0.25.20

- Separates production and Meta test WhatsApp credentials, accounts, senders and template catalogs so either registered number can be selected without crossing tokens or templates.
- Gives supported inbound WhatsApp messages an auditable response path, bilingual capability menu and configurable text, voice, both or match-inbound replies.
- Expands the authorized Manager assistant with disease/stress intelligence, latest laboratory findings, cistern estimates, AIS/ADS-B status, safe device/camera access and conservative team-presence answers based only on fresh evidence.
- Adds WhatsApp connection and catalog refresh to Operations Control and repairs the TV AIS bridge so valid scoped vessel targets remain visible.

## 0.25.19

- Makes received Gmail, WhatsApp, and iMessage entries expandable so the original message and AI analysis can be inspected without leaving Communications.
- Shows the recorded reason, reviewer, and review time on rejected intake items, with an explicit historical fallback when older records have no saved reason.
- Requires a reason for every new rejection from the review interface and accepts an optional reason after WhatsApp `REJECT` or `RIFIUTA` approval codes.
- Adds a database migration that preserves rejection explanations as part of the authoritative intake audit trail.

## 0.25.18

- Replaces the stylized striped rain with a subtle depth-based canvas rain field and low mist on Vineyard Operations and the TV Today page.
- Repairs Samsung TV remote handling across the main display and embedded pages with keydown/keyup support, Tizen key registration, focus recovery, and duplicate-press protection.
- Keeps the production WhatsApp sender and the Meta test sender available together, clearly marks the test number, and allows administrators to switch without overwriting either configuration.
- Adds a secure bilingual camera command backend for approved WhatsApp Manager contacts, including camera listing, natural name matching, live snapshots, clearly labeled cached fallback images, throttling, and an audit log.

## 0.25.17

- Replaces the simple Today-page weather stripes with layered, condition-driven rain, drizzle, downpour, storm, fog, cloud, clear-sky, clear-night, snow, sleet, hail, and wind scenes.
- Applies the same live Home Assistant weather atmosphere to the rotating TV Today display, with mobile, Samsung TV, and reduced-motion safeguards.
- Distinguishes a verified WhatsApp phone from one fully registered to Cloud API, exposing the registration state and a specific corrective diagnostic instead of a misleading healthy status.

## 0.25.16

- Repairs the administrator person-detail window so it remains centered within desktop, tablet, phone, and Home Assistant ingress viewports without horizontal clipping.
- Adds a compact device, coordinate, GPS accuracy, source, and update summary above the person map.
- Keeps the close control visible while scrolling and organizes complete Home Assistant person, phone/GPS, and camera attributes into readable expandable sections.

## 0.25.15

- Keeps Luca as year-round hourly labor and adds Carmella, Mattia, Nunzio, and both historically unidentified part-time workers as seasonal hourly labor.
- Shows each seasonal worker's preserved historical entries, annual totals, daily drill-down, correction control, and full audit log directly in Labor Reconciliation.
- Retains Giancarlo's monthly attendance model and leaves historical worker names unchanged rather than silently reassigning records.

## 0.25.14

- Rebuilds administrator people management as a compact directory with live presence, location map popups, phone/GPS entity data, full timestamps, Home Assistant attributes, and matching camera-recognition state.
- Replaces the awkward labor and inbox links with working administrator controls.
- Expands Giancarlo and Luca reconciliation from a 62-day window to all named historical records, including annual summaries, daily drill-down, the full underlying labor log, correction entry controls, and a separate unassigned-history list so legacy names are never silently reassigned.
- Adds compact Home Assistant person tiles with native detail popups to the Admin User Tracking dashboard.

## 0.25.12

- Ignores stale unavailable router entities discovered from replaced integrations unless an administrator explicitly selects them for monitoring.

## 0.25.11

- Omits unused auto-discovered router ports from the estate alarm summary while preserving any port explicitly selected by the administrator.

## 0.25.10

- Stops unused LAN ports and healthy `problem=off` sensors from creating false red network alarms.
- Prefers a live internet-link or connectivity sensor over an obsolete unavailable WAN entity for the LTE status light.
- Excludes unrelated Miami network entities from the Baiamonte estate health summary.
- Preserves Meta's useful WhatsApp API explanation in the processing log instead of recording only a generic HTTP 400 error.

## 0.25.09

- Opens the labor-hours entry form directly from the administrator People dashboard instead of landing on the general Work page.
- Keeps the reconciliation deep link focused on the compact Giancarlo and Luca labor panel.
- Treats seven-hour-old Person states as stale and uncertain rather than showing a false green on-site status.

## 0.25.08

- Prevents stale Home Assistant Person/GPS states from showing someone as on site.
- Requires Person/GPS evidence within 45 minutes or matching camera identity within 30 minutes; otherwise the status is amber and uncertain.

## 0.25.07

- Replaces unreliable ingress query-string links with Home Assistant deep paths for Reconcile Labor and Add Labor Hours.
- Removes the labor explanation and account-routing table from the People page, including the requested Finance access note.
- Uses three balanced columns for the map, on-site lights and labor actions to eliminate the unused right-side space.

## 0.25.06

- Resolves Giancarlo and Luca's simple on-site status from Home Assistant Person/GPS state or a matching Eufy identity seen within 30 minutes.
- Shows only the resulting On site, Away or Uncertain light; raw GPS and camera evidence remains hidden.

## 0.25.05

- Adds clear green on-site, gray away and amber unknown status lights to the compact administrator People view.
- Uses only the current Home Assistant Person state; detailed GPS, Wi-Fi and camera evidence remains hidden.

## 0.25.04

- Compacts the administrator People dashboard into two balanced columns and removes the detailed phone, Wi-Fi and camera presence-evidence panels.
- Keeps current person status and annual recorded labor hours visible while limiting daily drill-down to work records and payment status.
- Repairs the Reconcile Labor route, focuses the labor panel after navigation and refreshes Operations Control while its actual view is open.
- Keeps Giancarlo's monthly prior-month payment rule and Luca's hourly invoice workflow explicit in the compact reconciliation view.

## 0.25.03

- Records Giancarlo as monthly-paid on the 15th for the prior month while retaining hours only for attendance reconciliation.
- Records Luca as an hourly contractor whose invoice arrives on an undetermined schedule.
- Prefills labor adjustments with the correct payroll category and role for each person.

## 0.25.02

- Adds compact, drill-down labor reconciliation for Giancarlo and Luca with today, seven-day and monthly recorded totals.
- Keeps payable labor records separate from supporting phone GPS, vineyard Wi-Fi and Eufy recognition evidence.
- Adds prefilled missing-time/correction entry actions without silently overwriting or inferring payroll hours.
- Adds live Eufy identity sensors and phone tracking to the Admin user-tracking dashboard; vineyard Wi-Fi remains clearly marked for commissioning.
- Reformats Solcast P10/P50/P90 cards for readable Cloudier, Most likely and Sunnier columns.
- Removes obsolete Baiamonte helper references from Admin dashboards so missing-entity warning blocks no longer obscure system status.

## 0.25.01

- Fixes the live `system/status` and Operations Control 500 errors by making error-acknowledgement comparisons safe across upgraded MariaDB collations.
- Restores the TV display payload, which shares the same system-status calculation.
- Corrects Giancarlo's live Home Assistant Person entity to `person.giancarlo` throughout the administrator map, presence list and history.
- Improves administrator location details with phone/tracker name, battery and charging state when available, GPS accuracy and last-report age.
- Adds subtle live rain, storm, fog, cloud, clear-sky, snow, hail and wind motion to the Today views in Vineyard Operations and the TV display, with reduced-motion support.
- Corrects the error-clear refresh request to use the real system-status endpoint.

## 0.25.00

- Fixes missing Today solar predictions by discovering renamed Solcast entities instead of requiring one exact Home Assistant entity prefix.
- Adds the genuine Solcast P10/P50/P90 possibility envelope, remaining-today and tomorrow energy, and detailed cloudier/likely/sunnier power curves without generating artificial uncertainty values.
- Adds consistent solar outlook cards to Vineyard Operations, the TV Today page, Vineyard Overview, the iPad dashboard, Display Panel and administrator solar view.
- Adds a dedicated, GitHub-managed **Baiamonte iPad** dashboard at `/vineyard-ipad/home` for the `ipad` Home Assistant account.
- Uses the larger iPad screen for live weather, Growatt and Solcast solar, estate load, safe circuit and lighting controls, cameras, security, vineyard operations, media and AI access while keeping Finance excluded.
- Keeps `ipad` as a built-in read-only Vineyard Operations viewer even when an upgraded installation still has the older saved viewer list.
- Documents the one-time Home Assistant default-dashboard selection that makes the iPad account open directly to its assigned interface.
- Expands the administrator dashboard with dedicated Operations and Devices views, processing and recovery links, communications and database controls, inventory and maintenance entry points, stronger network/LTE monitoring, actual-versus-forecast solar, and cistern/camera safety status.
- Adds an administrator-only **User Tracking** view with the latest Home Assistant person locations on a map, tracker source and accuracy, last-update age, seven-day presence history, role guidance and dashboard routing controls.
- Resolves the dedicated `display` and `ipad` Home Assistant user IDs during dashboard installation and limits each device dashboard's views to its matching account.
- Removes obsolete hard-coded user IDs from Vineyard Overview so current standard vineyard users receive the shared dashboard consistently; Finance remains protected separately inside Vineyard Operations.
- Excludes the `mqtt` service login from person tracking and dashboard routing, and documents that its redundant Home Assistant Person profile should be removed without deleting the working login.

## 0.24.99

- Corrects the MariaDB collation of the new error-acknowledgement table so live display and system-status queries work with the established vineyard schema.

## 0.24.98

- Separates live Growatt generation from Solcast prediction and displays the source clearly on Vineyard Operations and the TV Today page.
- Adds a read-only Home Assistant inventory in Operations Control with device/entity totals, functional categories, unavailable entities and missing dashboard references.
- Adds safe error acknowledgement controls for individual or visible failures while retaining the complete immutable processing audit trail.
- Stops resolved integration failures and acknowledged errors from keeping the current Errors indicator red.

## 0.24.97

- Removes the obsolete `sensor.baiamonte_harvest` dependency from the managed Vineyard Overview and Display Panel dashboards.
- Replaces the broken harvest tile with direct links to the authoritative Grapes & Vintage view and the compact harvest-entry workflow.

## 0.24.96

- Separates active Processing from unresolved Errors across Vineyard Operations, Operations Control, the TV display and the MCP `processing_status` tool.
- Shows real running jobs, prevents duplicate manual runs and records a clear timeout after three minutes while keeping the underlying worker visible until it exits.
- Adds current-error hover, keyboard-focus and tap details to the Today status lights, with the full recovery list remaining in Operations Control.
- Refreshes live system status every 15 seconds so running and error indicators clear without reloading the whole dashboard.

## 0.24.95

- Compacts Operations Control and reports website publishing from a recent successful cycle instead of treating a saved URL as online.
- Upgrades Gmail to a normal message view with sender address, date and time, message size, visible Inbox/Junk/Trash folders, one-tap Junk/Trash actions, and a sticky open-message toolbar.
- Removes aircraft from both weather-map presentations, adds LTE health to system and TV status, and adds live/day/predicted solar input to Today.
- Makes the atlas resilient to a primary Leaflet CDN failure, parses legitimate map-link coordinates, lists unmapped parcels explicitly, and keeps satellite tools available.
- Adds pre-harvest multi-year variety and cellar-process overlays so readiness and conversion history remain useful before the first picking lot.

## 0.24.94

- Adds a read-only **Communications** page to the automatic TV rotation with Gmail, WhatsApp and iMessage channel health.
- Shows compact 24-hour message counts, recent sender-safe summaries, review-queue items and delivery or processing alerts at a glance.
- Keeps full message bodies, addresses and protected credentials off the public display while linking the live view to the authoritative database intake records.
- Completes the TV navigation as an even two-row, six-column layout for Samsung displays.
- Restores reliable Samsung remote control by registering Tizen media/channel keys, capturing directional keys before browser focus navigation, recovering focus after page resumes and showing brief on-screen command feedback.

## 0.24.93

- Adds a one-tap, recoverable **Move to Trash** control to every Gmail inbox row, plus Junk classification and restore-to-Inbox controls.
- Allows permanent deletion only from the Trash folder, behind an explicit confirmation, and records every mailbox action in the audit log.
- Verifies Facebook and Instagram against Meta live instead of treating entered credentials as a successful connection.
- Discovers the Page-specific access token and linked Instagram professional account from Meta, reuses the protected permanent Meta/WhatsApp system-user token when appropriate, and never exposes tokens to the browser.
- Adds Facebook image publishing, Instagram media-readiness checks, clear connection diagnostics and recent social publishing success/failure history.

## 0.24.92

- Makes the WhatsApp address book substantially more compact: contacts are short scan-friendly rows with editing hidden until tapped.
- Improves mobile organization while keeping role, assistant access, activity and invitation actions readily available.
- Makes Check connections show a persistent result with sender, number, inbound, outbound and template-library status.
- Adds a Text + voice reply preference so a contact can receive both the readable answer and the spoken version.

## 0.24.91

- Sends administrator invitations through an explicitly selected, Meta-approved WhatsApp template so Baiamonte can initiate a conversation legally outside the 24-hour customer-service window.
- Verifies the template name, language and approved status against the live Meta catalog before sending, and gives clear mobile guidance when no approved template is available.

## 0.24.90

- Adds an administrator-only WhatsApp sender selector that loads every registered number directly from the configured Meta business account without exposing access tokens.
- Keeps the selected production Phone Number ID in the app data volume so future add-on updates do not revert to Meta's test sender.
- Applies the selected sender consistently to normal messages, attachments, alerts and native groups, with immediate connection diagnostics after a change.

## 0.24.89

- Corrects the Manager and Reporter WhatsApp assistants to read alerts from the authoritative `alerts` table used by this installation.
- Records assistant reply failures in the processing log and sends the approved contact a brief bilingual failure notice instead of leaving a background-task exception.
- Keeps short conversational prompts such as **Vineyard weather** in the chatbot instead of incorrectly creating an APPROVE / REJECT intake item; explicit reports and measured updates still enter review.
- Adds contact activity indicators for an open 24-hour conversation window, recent Baiamonte message activity and the latest delivery/read state. Meta does not expose true online or last-seen presence.
- Supervises webhook background work so failures are logged and cleanly cancelled during shutdown, and repairs fallback IDs for group and iMessage events.
- Restricts trusted Home Assistant identity headers to Supervisor-network requests and limits the TV camera proxy to configured cameras.
- Adds shared TV payload caching, slower traffic summary polling and camera retry backoff to reduce repeated MariaDB, AIS/ADS-B and camera requests.
- Tightens the Contacts page and notices for phone screens.
- Adds focused regression tests for bilingual question-versus-record routing.

## 0.24.88

- Adds a dedicated **Contacts** tab to Messages instead of burying WhatsApp contacts inside the channel panel.
- Replaces the compressed contact rows with readable cards for name, number, vineyard role, AI access, language and text/voice replies.
- Adds contact search and a direct **Send invitation** action on every saved Reporter or Manager contact.
- Shows all saved contacts in the administrator invitation selector and clearly identifies contacts that must first be assigned Reporter or Manager access.
- Gives Manager contacts live read access to Home Assistant solar, battery, grid, inverter, energy and allow-listed device states.
- Adds administrator selection of ordinary Home Assistant devices a Manager may switch only after a one-time confirmation; safety-critical equipment remains excluded and Reporter contacts receive no Home Assistant access.

## 0.24.87

- Keeps hidden administrator-only messaging forms fully hidden in direct-port and non-admin sessions while retaining server-side authorization.
- Shortens the Messages-page voice description while preserving the required compact AI identification on spoken replies.

## 0.24.86

- Moves WhatsApp and iMessage onto a dedicated **Messages** page, leaving Gmail and its mailbox controls in the Inbox.
- Adds separate bilingual **Reception** and **Manager** WhatsApp assistants with per-contact Automatic, English or Italian replies and explicit AI Off, Reception, Reporter or Manager assignments.
- Limits Reception to public harvest and current weather information; Manager receives selected operational context but never finance, credentials, camera URLs or security details.
- Lets approved Reporter and Manager contacts submit text, photos, documents and voice notes into the review workflow, with bilingual `APPROVE` / `APPROVA` and `REJECT` / `RIFIUTA` confirmation codes.
- Adds optional text or spoken WhatsApp replies and English/Italian voice-note transcription for approved contacts; unknown audio remains human-review-only.
- Uses a warm female-style Marin voice by default, adds a simple voice selector, and keeps the AI label compact on voice replies.
- Adds single-use bilingual confirmation codes for allow-listed data refreshes while excluding gates, doors, pumps, treatments and every other physical control.
- Adds an administrator-only invitation action that sends approved Reporter or Manager contacts bilingual instructions for questions, voice, submissions, approvals and confirmed controls.

## 0.24.85

- Replaces the full mobile navigation wall with a compact current-section bar and an accessible expandable menu while preserving every permitted Vineyard Operations page.
- Tightens the mobile brand header, vintage and refresh controls, Today hero, weather summary and urgent finding card so field information appears sooner with less scrolling.

## 0.24.84

- Adds a visible WhatsApp address book for names, international numbers and vineyard roles; known inbound senders appear immediately and new direct-message senders are saved automatically.
- Preserves Meta's exact outbound receipt progression and displays accepted, sent, delivered, read and failed states with WhatsApp-style checkmarks, including historical receipts already captured by the webhook.
- Adds official Meta Groups API discovery, eligibility diagnostics, invite-only group creation, invite-link retrieval, two-way group text/media sending and group-aware inbound review processing.
- Keeps private delivery lists available while clearly distinguishing them from Meta API-managed two-way groups.

## 0.24.83

- Normalizes Meta WhatsApp delivery receipts to the database integration status vocabulary while retaining the exact `sent`, `delivered`, `read`, or `failed` state in the audit payload.
- Prevents delivery-status callbacks from returning HTTP 500 and blocking inbound WhatsApp messages from reaching the review inbox.

## 0.24.82

- Makes **Check connections** perform a fresh Meta WhatsApp sender and template check instead of returning the five-minute cached result.
- Shows an in-progress state and a clear success or failure notice so the connection control no longer appears unresponsive.

## 0.24.81

- Fixes the Operations Control 500 error by registering the Google planning process and making future process lookups fail safely.
- Replaces the Atlas placeholder map with a satellite-first interactive Baiamonte estate map, parcel and block overlays, layer selection, fit, recenter, fullscreen, and parcel-detail tools.
- Keeps a satellite fallback centered on Baiamonte when the interactive map library is unavailable and keeps the estate visible before all parcel boundaries are entered.
- Extends stage-aware tank animation to the Vineyard Operations cellar so fermentation, ageing, settling, transfers, and resting vessels move consistently with the TV cellar display.

## 0.24.80

- Uses a Home Assistant 2026.8-compatible serializable text field for the WhatsApp bridge endpoint while preserving strict URL validation after submission.

## 0.24.79

- Fixes the Baiamonte WhatsApp Bridge setup form on Home Assistant 2026.8 by using Home Assistant's serializable URL schema.
- Keeps the stricter Vineyard Operations webhook-path check when the form is submitted.

## 0.24.78

- Adds the branded Baiamonte WhatsApp Bridge custom integration for Nabu Casa subscribers.
- Provisions a public Home Assistant Cloud callback that supports Meta's GET verification and signed POST delivery.
- Relays the exact request body and signature to the existing Vineyard Operations processor without duplicating WhatsApp credentials.
- Adds a Home Assistant status entity with the callback URL, latest delivery time, HTTP result and relay error.
- Installs managed custom integrations safely with timestamped, recoverable backups.

## 0.24.77

- Keeps each managed Home Assistant camera card on its latest event image when available and installs the transparent Baiamonte logo as the standard offline fallback.
- Publishes the latest successful cistern still into Home Assistant's local camera cache; the camera page keeps that frame during an outage and starts with the logo until the first successful capture.
- Extends the TV aircraft and vessel target-size controls down to 20 percent for close local map views.

## 0.24.75

- Replaces the overloaded Today status strip with readable service, network, and power summaries while still surfacing individual problems.

## 0.24.74

- Replaces the tiny Today status captions with larger, high-contrast status pills: a prominent state light, short service name, and essential value.

## 0.24.73

- Keeps all six Today summary cards, including the cistern camera estimate, in one compact row on the TV display.

## 0.24.72

- Keeps the TV AIS count and vessel rail synchronized with the fresh contacts actually visible in the embedded Sicily map.
- Shows an empty in-view state while the map is loading instead of briefly listing the entire cached AIS feed.
- Adds a compact urgent finding panel to TV Today, prioritizing low cistern with the latest camera image and then other critical vineyard alerts.
- Loads the native ADS-B TV route so saved zoom settings work, and extends both traffic target-size controls down to 30%.
- Keeps Today system and power indicators in one compact top row.
- Explains directly on Grapes & Readiness which authoritative plan, history, laboratory, weather and approved field inputs underpin the working outlook.
- Animates cellar vessels by recorded process stage—fermentation, aging, settling, transfer or resting—while preserving each configured container shape and level.
- Forces an immediate camera refresh whenever Entrance or Vineyard is opened, rather than allowing one camera page's refresh interval to leave the other page on placeholders.

## 0.24.71

- Saves successful TV camera stills on disk and falls back to the last image across camera outages and app restarts.
- Clearly labels fallback frames with their age so a stale image can never look live.
- Lets the native AIS and ADS-B apps apply saved TV zoom controls without a second zoom adjustment.

## 0.24.70

- Extends ADS-B and AIS TV zoom controls to +20 and applies the saved close view directly after each embedded map is ready.
- Adds Fit all, Local view and Very close presets while preserving independent map fine-tuning.
- Seeds the existing Baiamonte coordinates from the maintained Home Assistant dashboards when the database estate location is blank, so the Atlas physical map opens immediately.

## 0.24.69

- Adds a compact urgent-finding strip to Today, prioritizing a low-cistern warning with the latest saved camera finding, percentage, confidence and immediate action.
- Creates a persistent cistern alert below 10% and stores one lightweight snapshot from the existing scheduled AI check, without adding another live camera request.
- Adds a physical estate map to the Vineyard Atlas using OpenStreetMap plus authoritative parcel pins, parcel boundaries and existing block GeoJSON from the database.
- Adds a simple parcel map editor for verified coordinates, direct cadastral links and GeoJSON boundaries so the database becomes the authoritative vineyard map without extra paperwork.

## 0.24.68

- Removes the missing Cistern 360 camera-enable switch from both maintained dashboard sources.
- Retires the old port 8080 aircraft table and map from the legacy dashboard source so a future import cannot restore the dead feed.
- Keeps the current Baiamonte ADS-B app as the single aircraft display path.

## 0.24.67

- Redesigns Today as a compact operational briefing with a weather hero, six at-a-glance vineyard metrics and clearer visual hierarchy.
- Keeps essential service lights visible while moving the complete equipment and network list into an expandable diagnostic section.
- Places next work and recent work side by side on larger screens, reduces the Today alert list to the three highest-priority notices and links directly to the full inbox.

## 0.24.66

- Replaces the unreliable More dropdown with a permanent two-row navigation bar.
- Keeps every permitted page directly visible using shorter, clearer labels that adapt across desktop, tablet and phone widths.
- Removes the now-unused dropdown script and styling.

## 0.24.65

- Adds six zoom-out steps and twelve closer zoom-in steps to both ADS-B and AIS TV maps.
- Keeps map zoom and aircraft/vessel target-size controls independent.

## 0.24.64

- Protects the Eufy bridge by loading TV camera tiles sequentially, preventing overlapping refreshes and stopping immediately when the camera page is hidden.
- Caches each camera still for 90 seconds, permits only one Home Assistant camera-proxy capture at a time and serves the last good frame during brief Eufy outages.
- Keeps TV camera refreshes at 60 seconds or slower and avoids rebuilding unchanged camera walls during ordinary display-data updates.
- Removes the retired port 8080 aircraft table from Vineyard Overview and routes aircraft viewing to the dedicated Baiamonte ADS-B app.

## 0.24.63

- Keeps opened Gmail messages inside a responsive, scrollable dialog so long subjects, addresses, and message bodies cannot distort the page.
- Scans recent inbound Gmail independently of read/unread state, stores the message body plus every attachment, and automatically analyzes a small queue each cycle.
- Adds Today/Inbox alerts for new mail and important classified content, with a direct Review & approve action and a prefilled final-save form.
- Adds outbound photo/document attachments for Gmail, WhatsApp, and the iMessage relay, plus inbound WhatsApp and iMessage media ingestion.
- Drafts replies to inbound vineyard questions from current operational context and exposes a Prepare reply action for human review; nothing is sent automatically.
- Preserves every analyte from an incoming lab report in one reviewable sample and saves the approved result set together.
- Simplifies the two-row top navigation and moves less-used administration, social, history, and record pages under More.

## 0.24.62

- Saves TV settings in the Vineyard Operations persistent data directory, so the GUI works even when Home Assistant does not expose a Supervisor token.
- Continues to synchronize TV settings to Home Assistant app options when Supervisor access is available.
- Completes runtime environment mapping for the independent AIS/ADS-B target sizes and the new WhatsApp and iMessage settings.

## 0.24.61

- Replaces the WhatsApp configuration-only light with a live Meta sender check that shows the real connection error, verified sender and quality state.
- Adds approved WhatsApp templates, delivery-state tracking, contact management, named private delivery lists and opt-in native Meta group IDs for eligible WhatsApp business accounts.
- Adds a full Gmail mailbox view with folders, unread/starred filters, safe plain-text opening, attachment and EML downloads, read/unread, star, archive and recoverable Trash actions.
- Adds an optional iMessage channel through a dedicated Baiamonte Apple Account on a Mac relay, including health, conversations, sending, inbound review and an optional strict handle allowlist.
- Adds independent aircraft and vessel target-size controls to TV Settings, separate from ADS-B/AIS map zoom and brightness.

## 0.24.60

- Adds an administrator-only TV Config page for display timing, refresh interval, theme, controls, camera membership, airport and Etna visibility.
- Adds independent fit-to-detail zoom controls for the native ADS-B, AIS and precipitation maps plus the existing shared map-brightness control.
- Adds a compact Gmail and WhatsApp communication center with received and sent views, explicit sending, and a small vineyard contact list.
- Adds Facebook and Instagram Page management with recent-post views, explicit publishing and metadata-only success/error audit entries.
- Adds targeted error retry and a complete recovery sweep to Operations Control, preserving the original processing audit history.
- Reorganizes Alerts & Inbox into shorter filtered work queues and collapses long notices behind an optional full-detail view.
- Expands Laboratory with annual averages, sampling coverage, flagged-result share and measured-range charts across vintages.

## 0.24.59

- Adds an Operations Control AI cost estimator using API-reported input, cached-input and output tokens, with monthly projection, budget warning, and feature breakdown.
- Adds compact runtime, storage, attachment, recent-error, review-age and setup diagnostics for the system administrator.
- Adds a guided Mac Codex MCP setup panel; the authenticated local/VPN MCP network port remains closed until the administrator explicitly exposes it.
- Allows the vineyard Home Assistant address in MCP host protection while preserving the bearer-token requirement.
- Fixes schedule interval saves failing with HTTP 500 by adding the internal processing-event direction used by the control page.
- Begins auditable AI usage tracking for cistern images, intake documents/photos and vineyard decision-support questions.

## 0.24.58

- Consolidates every internal recurring job under one database-backed scheduler, removing the separate website-publishing loop and duplicate publishing audit entries.
- Gives the cistern camera estimate its own visible schedule, health state, interval and run-now control instead of hiding it inside weather refreshes.
- Organizes the scheduler into System, Sources, Intelligence and Publishing responsibilities with a clear description and one owner for every job.
- Removes the remaining disease-pressure recalculation from Treatments page loads; disease and stress assessment now runs only on its configured schedule or by explicit Run now.
- Keeps the complete-system refresh as the recovery and consistency sweep while preserving independent source intervals and safe minimums.

## 0.24.57

- Adds a private Operations Control page for `rahamin` with live connection lights, process health, last and next run times, safe run-now controls, pause/resume, and adjustable update intervals.
- Moves the continuous weather, Gmail, finance, Etna, traffic, disease, alert, website and complete-refresh schedules into database-backed controls with guarded minimum intervals.
- Adds a consolidated processing audit and review-queue summary so failed, stale, pending and completed updates are visible from one place.
- Adds direct Operations Control and Review Inbox buttons to the GitHub-managed Baiamonte Admin dashboard.
- Adds an authenticated Mac/Codex intake endpoint that deduplicates text updates and sends them through AI analysis and human review without silently changing authoritative records.
- Adds MCP tools for reading process health and safely queuing sourced Mac/ChatGPT items for review, separate from confirmed authoritative-record writes.
- Stops recalculating disease pressure on every page load; the scheduler now maintains the current rolling assessment and records each refresh in the audit trail.

## 0.24.56

- Reduces AIS vessel symbols by about 30 percent on the embedded TV map so dense coastal traffic no longer overwhelms Sicily.
- Makes floating vessel labels shorter and more compact while retaining the dark high-contrast treatment.
- Tightens the right-side vessel cards so more live contacts fit comfortably on a 32-inch display.

## 0.24.55

- Replaces pale AIS map callouts with opaque charcoal vessel labels, warm-white text, gold/type accents and stronger TV-distance contrast.
- Restyles the Vineyard TV vessel list as compact individual dark cards with clearer flags, identity, speed, destination and distance grouping.
- Forces the embedded AIS map labels into the Baiamonte dark theme even when the AIS browser has retained an older cached stylesheet.

## 0.24.54

- Prevents scheduled and manual full-system refreshes from overlapping, avoiding duplicate database, Home Assistant and external API work.
- Runs derived disease, traffic and operational-alert calculations every five minutes instead of rebuilding unchanged results every minute.
- Keeps the dedicated website publisher as the single scheduled harvest-feed publisher while manual full refreshes can still publish immediately.
- Pauses hidden TV-page polling, prevents overlapping display and traffic requests, and resumes with one fresh update when the screen becomes visible.
- Stops the hidden Mount Etna dashboard tab from polling while preserving an immediate refresh when opened.
- Completes background-task cancellation cleanly during add-on shutdown and updates.

## 0.24.53

- Locks the Vineyard TV AIS map and target list to the Baiamonte Sicily area instead of using the combined Sicily and Miami status feed.
- Filters AIS contacts by their assigned area, with a Sicily-bounds fallback for older contacts that do not yet include an area identifier.
- Opens the native AIS TV map with an explicit Baiamonte area so saved Miami choices cannot affect the vineyard display.

## 0.24.52

- Adds a compact on-screen TV control panel with direct page selection, map brightness, rotation timing, refresh and configured-default reset.
- Adds previous, pause/resume and next controls to every TV page while retaining fullscreen and the two-row direct page menu.
- Supports Samsung remote Arrow, Channel, Rewind/Fast-forward, Play/Pause, Back/Menu and Red/Home keys across the main display and embedded ADS-B, AIS and weather maps.
- Stores TV-specific brightness and rotation choices only in that kiosk browser; Vineyard Operations data remains view-only.

## 0.24.51

- Completes browser light/dark integration for Vineyard Operations and contractor entry, including matching browser chrome and native form controls.
- Aligns the Vineyard Operations color contract with the ADS-B and AIS dashboards while keeping the TV display intentionally dark and its traffic maps bright.

## 0.24.50

- Include the add-on manifest inside the runtime image so dashboard and TV asset cache keys use the exact installed release number instead of the development fallback.

## 0.24.49

- Generate Vineyard Operations and TV asset cache keys directly from the installed add-on version so future updates always load matching JavaScript and styles.
- Restore responsive navigation, page selectors, refresh controls, processing-log access and other interactive controls that could remain stuck on cached 0.24.35 assets.
- Serialize cistern observation timestamps safely when publishing the camera estimate to Home Assistant, clearing the cistern and full-refresh processing failures on the next cycle.

## 0.24.48

- Turns on the cistern camera light briefly before each scheduled level image, then restores its previous state immediately after capture.
- Supports an explicit Home Assistant light or switch entity and automatically discovers a matching camera light when the setting is blank.
- Records whether illumination was used alongside the estimate audit metadata.
- Shows each disease and stress assessment as current-dated data with a rolling 14-day progression and rising, stable, or falling direction in Vineyard Operations and on the TV.

## 0.24.47

- Estimates the cistern water level from one private camera still during each configured full-system refresh.
- Stores only the percentage, confidence, and audit metadata in MariaDB; the camera image is not retained.
- Publishes the estimate and low-water state across Vineyard Operations, the TV display, Vineyard Overview, the NSPanel display, and the admin dashboard.
- Retains the last valid estimate when the camera or AI is unavailable and rejects low-confidence or unconfirmed large changes.

## 0.24.46

- Uses the dedicated Generic Camera RTSP entity for every internal-cistern camera view.
- Removes obsolete Eufy P2P start, stop, snapshot and connection controls from the RTSP-backed camera page.
- Keeps the RTSP username and password stored privately in Home Assistant rather than in the GitHub-managed dashboard.

## 0.24.45

- Replaces the misleading grey cistern previews with compact connection-status tiles.
- Adds a dedicated WebRTC viewer for the connected internal cistern camera with Start, Stop, Refresh, and Back controls.
- Keeps the Cistern 360 tile linked to its existing PTZ WebRTC viewer.

## 0.24.44

- Adds one-tap Eufy P2P stream controls for the internal and 360 cistern cameras, plus a snapshot refresh control.
- Uses the live camera view after the stream is started so the Water page shows video instead of a grey event-image placeholder.

## 0.24.43

- Reorganizes Vineyard Overview into eight clearly named top-level sections and adds a compact Systems hub with access to every detailed system, device, and entity page.
- Replaces missing vineyard counter entities with direct, reliable Vineyard Operations controls on Home and Alert Settings.
- Removes the self-embedded alert-settings frame that remained stuck on Loading and replaces it with compact navigation controls.
- Restores both cistern cameras using Eufy event images as reliable previews, with direct access to the internal camera and the Cistern 360 PTZ page.
- Simplifies the weather forecast comparison and compacts the fire-safety layout without removing detector details or history.

## 0.24.42

- Repairs the Home Assistant update dialog by removing a duplicated old top-level version heading from the end of the changelog.
- Adds the missing 0.24.40 and 0.24.41 release notes so Home Assistant identifies the latest update correctly.
- Includes the GitHub-managed dashboard registration fixes from 0.24.40 and 0.24.41.

## 0.24.41

- Keeps the full Home Assistant Core configuration check when an API token is available.
- Uses strict dashboard marker, file-presence, and idempotence checks when this installation does not expose its Supervisor token to the app.
- Retains timestamped configuration backups and restores them on any real validation failure.

## 0.24.40

- Uses Home Assistant Core's documented configuration-check API and accepts its `valid` response.
- Flushes dashboard-manager validation details into the app log for clear troubleshooting.

## 0.24.39

- Fixes the packaged entrypoint import path so the dashboard manager loads correctly from the add-on image work directory.
- Keeps the 0.24.38 configuration-backup, validation, and rollback protections unchanged.

## 0.24.38

- Makes Vineyard Overview, Display Panel, and Admin authoritative GitHub-managed YAML dashboards.
- Adds a one-column, touch-friendly Display Panel for vineyard-building NSPanels.
- Adds an admin-only dashboard for application updates, processing health, networking, power distribution, solar commissioning, security, and camera diagnostics.
- Safely installs dashboard files into Home Assistant with a timestamped `configuration.yaml` backup.
- Validates the Home Assistant configuration through Supervisor and automatically restores the backup if validation fails.
- Preserves existing Lovelace settings and unrelated dashboards; future releases update only the marked Baiamonte dashboard block.

## 0.24.37

- Add a compact Controls & Power view to Vineyard Overview with live estate load, current, voltage, daily use, circuit loads, service outlets and the working light controls.
- Require a deliberate hold before changing the estate main breaker and remove retired Bluetti information from the operational solar view.
- Prepare the solar and energy views for the installed Growatt SPF 5000 ES and two Felicity LPBA48100-OL batteries (10.24 kWh nominal), using USB Growatt telemetry and a USB CAN adapter for BMS data when Home Assistant creates the live entities.
- Improve the Home solar summary so useful estate consumption and Solcast data remain visible while the new inverter and battery telemetry is being commissioned.

## 0.24.36

- Normalize saved ADS-B dashboard URLs before the Vineyard Operations weather-map proxy uses them, matching the working TV proxy and restoring the precipitation overlay and readiness check on the regular Weather page.

## 0.24.35

- Publish the ten nearest ADS-B aircraft and AIS vessels into Home Assistant every minute so Vineyard Overview uses the working local receiver services instead of stale helper sensors.
- Add configurable Home Assistant level, temperature, density, Brix and pH entity mappings for real cellar tanks in Live mode.
- Add separate Alert Settings controls for cellar temperature, tank level, density/pH, monitor availability and overdue cellar checks, with all editable thresholds kept in the normal GUI instead of add-on configuration.
- Remove the TV cellar demo banner while retaining the explicit Demo/Live configuration selector.
- Keep TV weather advisories in normal page flow, shorten their footprint and prevent them from overlapping the weather heading or precipitation map.
- Remove the redundant explanatory card below the Vineyard Overview aircraft and vessel lists.

## 0.24.34

- Keep Vineyard Operations navigation in two intentional rows: daily operations, then intelligence and records.
- Make the embedded precipitation map fill its panel and suppress aircraft markers and labels.
- Show configured fermenter, aging tank, barrel, amphora, demijohn/damigiana, press and general tank shapes with animated liquid levels on the Cellar and TV pages.
- Always show the displayed cellar volume in liters, including while the configurable Demo mode is selected.
- Show a prominent AIRSPACE CLOSED banner on the ADS-B TV page only when a recent official Catania Airport notice explicitly reports a closure; distinguish restrictions and ash advisories without claiming closure.
- Screen GW2000 readings and Home Assistant forecasts for thunderstorms, lightning, hail, extreme heat, frost/freezing, damaging wind, heavy rain/runoff, snow/ice, low visibility, high fire-weather risk, very high UV and dry-soil heat stress, with concise vineyard actions on the Weather page, TV and configured alert channels.
- Refresh dashboard asset cache keys so Home Assistant loads the corrected layout immediately.

## 0.24.33

- Remove semicolons embedded inside projection and authority seed values so the Home Assistant migration runner executes migrations 016 and 017 atomically.

## 0.24.32

- Add a configurable home airport to the ADS-B TV page, defaulting to Catania Fontanarossa (LICC / CTA).
- Add official METAR/TAF weather, Catania Airport disruption notices and Etna ash-impact decision support.
- Show a themed home-airport marker on the TV airspace map with clear aviation guardrails.
- Fit Projects, priorities and calendar into one TV-safe row with database work and Google connection status visible.
- Move the workbook's grape allocations, finished-wine outputs and 2026–2031 production outlook into editable MariaDB tables.
- Show calculated 15 kg crate, wine-liter and bottle projections with the multi-year outlook on the TV Vintage page.
- Record MariaDB as the authoritative operational source while retaining every workbook row as one-time migration evidence; Fatture in Cloud remains authoritative for finance.

## 0.24.31

- Add a configurable 0–6 weather-TV map zoom, with two extra zoom steps retained as the recommended default.
- Expand Mount Etna views with the latest Toulouse VAAC aviation color code, eruption description, ash direction and speed, plume height, forecast windows, remarks, advisory number and next update time.
- Show the transparent Baiamonte logo whenever a configured TV camera is unavailable, still connecting, or fails to load.

## 0.24.30

- Add a Mount Etna workspace and optional rotating TV page backed by official INGV communications, surveillance cameras and the EtnaRCSC seismic catalogue, with Civil Protection, Toulouse VAAC and Smithsonian reference links.
- Add distinct theme-matched monitoring and official-activity animation states, while respecting reduced-motion preferences.
- Create Etna alerts from fresh official activity notices and configured alert delivery preferences without claiming an eruption from unverified secondary data.
- Keep the most recent Etna status available from an offline cache when an official source or the vineyard internet is temporarily unavailable.
- Keep the expanded eleven-page TV menu in two compact rows.

## 0.24.29

- Make the TV Weather page a close Baiamonte precipitation view without aircraft markers or labels; the ADS-B page remains unchanged.
- Add an explicit **Review & update** action for cellar AI suggestions. It opens the existing human-review workflow with editable proposed records before anything is saved.

## 0.24.28

- Normalize saved ADS-B and AIS `/tv` dashboard URLs to their port origin before proxying map HTML, CSS, JavaScript, tiles and status data.

## 0.24.27

- Reset the native ADS-B and AIS application grid in TV map-only mode so the map fills its panel instead of being compressed into the hidden sidebar column.
- Add a dedicated rotating TV Weather page with a large live precipitation map, detailed GW2000 conditions and the Home Assistant forecast.
- Keep the AIS basemap and weather layer visible when vessel reception is unavailable, and normalize saved dashboard URLs so map assets continue loading.
- Show available flag, country, operator/company, callsign, registration, type, ICAO, MMSI and IMO identifiers in the ADS-B and AIS target lists without guessing missing fields.
- Add configurable cellar temperature, fill-level, pH and density guardrails with database, Home Assistant, email and WhatsApp alert routing through the existing alert preferences.
- Add a cellar-focused AI question panel using current readings and guardrails, with enologist safety language and an explicit Send to Review Inbox option before any suggested database update.

## 0.24.26

- Preserve the native ADS-B and AIS map applications on the TV pages so weather layers, map tiles, controls, aircraft icons and vessel flags remain available.
- Add compact target lists, shorter diagnostic lights, two-row TV navigation, overscan spacing and reduced-effects support for Samsung Tizen televisions.
- Add explicit Demo or Live cellar mode, editable demo tank baselines, gently moving demo readings, and consistent cellar views in Vineyard Operations and on the TV.
- Add next-harvest weights, 15 kg crate counts and blend details to the TV Today page.
- Add the latest laboratory sample, measured results, flags and an enologist-controlled suggestion card to Intelligence.
- Add a GW2000 conditions card, Home Assistant forecast and large moving precipitation map to Weather.

## 0.24.25

- Add a configurable 5–1440 minute master refresh that runs all configured Vineyard Operations integrations together, defaulting to hourly.
- Keep faster weather, Gmail, finance and website schedules active between full-system refreshes.
- Add an authenticated manual full-refresh API and record each full cycle in the Processing Log.
- Backfill the new schedule and TV map-brightness defaults for existing installations without replacing saved credentials or choices.

## 0.24.24

- Add a 60–180% TV map-brightness setting for the integrated ADS-B and AIS maps, defaulting to a clearer 125%.
- Keep AIS source timestamps in the configured Rome display time instead of shifting timezone-naive values.

## 0.24.23

- Replace the old embedded aircraft overview with a Baiamonte-styled ADS-B map and compact live target list sourced from port 8998.
- Add a matching AIS vessel map and target-list TV page sourced from port 8999.
- Keep both traffic pages read-only and proxy their local data through the TV service without exposing the source dashboards.

## 0.24.22

- Clear the Processing light after a failed integration is followed by a successful retry; unresolved intake failures remain visible.
- Shorten Today-page service, router, WAN, LAN and power light labels while retaining full diagnostic details in tooltips.

## 0.24.21

- Classify parking and parcheggio camera names as entrance views so the Main Parking camera appears on the Entrance TV page.

## 0.24.20

- Split the TV camera wall into separate Entrance and Vineyard pages while retaining the existing saved camera entity list.
- Add a simple Home Assistant option to include or hide the Vineyard camera page in the TV rotation.
- Shorten the Today-page system, power and network light labels for quick scanning on phones and small displays.
- Replace long diagnostic text with concise states such as Live, Online, Synced and Error while retaining the full detail as a tooltip.
- Expand disease and heat-stress screening to combine current and seven-day weather, leaf wetness, soil moisture, wind, solar load, phenology, scouting, maturity findings and recent treatment context.
- Show the evidence used for every pressure score and retain Sebastian's approval as the treatment decision gate.
- Add database-backed alert rules with simple severity and delivery controls for the Home Assistant app, Gmail and WhatsApp.
- Rename the Home Assistant dashboard to Vineyard Overview and add an embedded Alert Settings view to its managed dashboard definition.

## 0.24.19

- Restores the private Records-page workbook controls with a simple check-then-import workflow.
- Keeps Fatture in Cloud as the authoritative accounting source; this control imports only the vineyard, harvest and cellar workbook.

## 0.24.18

- Add a seventh TV page for cellar tanks, fermentation status, readings and next checks, using the same live database records as Vineyard Operations and clearly labeled demo data when sensors are not yet assigned.
- Add visible scales, month/year labels and measurement units to the TV vintage, temperature and rainfall charts.
- Separate Fatture and DDT into clean read-only finance views and remove funding actions from the Finance screen.
- Link every cadastral parcel record to the forMaps cadastral viewer while retaining the estate-location map and authoritative sheet/parcel identifiers.
- Remove the superseded Estate Log view from the GitHub-managed Baiamonte Overview dashboard.
- Normalize maturity, actual harvest, cellar lot, fermentation and mass-balance workbook rows during import in addition to retaining every non-empty source row for audit; an already-audited workbook can be safely reprocessed by a newer importer without duplicating its source archive.

## 0.24.17

- Do not treat Home Assistant's generic Shopping List as the shared Baiamonte task list.
- Report a configured calendar or task entity that does not exist instead of displaying it as connected.

## 0.24.16

- Add working harvest projections to the TV Today and Intelligence pages, including 15 kg crates, expected wine and bottle equivalents.
- Add a current-plan versus prior-vintage comparison and a historical average to the TV Vintage page.
- Add dedicated multi-year rainfall charts with visible year legends and monthly averages in Vineyard Operations and on the TV display.
- Reduce the oversized TV weather readings while retaining clear 32-inch visibility.
- Keep the latest disease and heat-stress assessment visible on TV with its assessment date, including during temporary weather outages.
- Expand priority work on TV and add safe explicit calendar and shared to-do entity settings with an automatic single-entity fallback.

## 0.24.15

- Publish the harvest feed with a dedicated `X-Vineyard-Token` header in addition to the standard bearer token so PHP receivers work on shared hosts that remove `Authorization`.
- Accept the dedicated header, LiteSpeed's redirected authorization variable, and `getallheaders()` as secure receiver fallbacks.

## 0.24.14

- Add a visible Processing log under Alerts & inbox for automated imports, Gmail, AI document handling, website publishing, and their error messages.
- Record successful and failed scheduled integrations without storing passwords, tokens, or full public payloads.
- Show the public website feed as disconnected, waiting, failed, or last successfully published instead of reporting a configured URL as automatically healthy.
- Diagnose the public website connection separately from the database harvest plan so recorded harvest dates remain visible while publishing is being configured.

## 0.24.13

- Apply TV camera, time-zone, rotation, refresh and network-equipment option changes directly from the saved Home Assistant configuration without requiring an add-on restart.
- Treat a configured camera list as exact so removed cameras no longer return through automatic gate/door discovery; automatic discovery remains the fallback when the list is blank.
- Mark individual camera snapshot failures clearly while continuing to refresh healthy camera tiles every ten seconds.
- Show explicit Vineyard Operations, Home Assistant calendar and shared-reminder connection indicators on the TV Work Plan page.
- Correct the Baiamonte Weather Google Sheets CSV column mapping so the authoritative 2023–2025 archive populates multi-year temperature and related weather measures.
- Add labeled color legends to the TV vintage and multi-year weather charts.

## 0.24.12

- Repair the main navigation, vintage selector, refresh control, quick-entry buttons and record buttons with an independent fallback initializer.
- Cache-bust the Vineyard Operations interface assets so Home Assistant does not retain an older broken script after an add-on update.
- Accelerate the initial Home Assistant Recorder weather backfill while retaining small, restart-safe 14-day checkpoints.

## 0.24.11

- Fix public website publishing when MariaDB returns vineyard measurements as decimal values.
- Normalize the complete public feed at its boundary so future decimal and date fields remain JSON-safe.

## 0.24.10

- Add Home Assistant network-equipment diagnostic lights for routers, gateways and access points on Today and the TV display.
- Auto-discover clearly named network entities and allow an authoritative comma-separated entity list in `network_equipment_entities`.

## 0.24.9

- Add a live Today-page countdown to the next planned or forecast harvest date.
- Show currently playing media from the Baiamonte Home Assistant speaker group on Today.
- Align multi-year weather and laboratory series on a shared seasonal axis with clearer overlays and year legends.
- Improve the main multi-year chart with a continuous year trend and clearer missing-data gaps.
- Add simpler, explicit enologist approval controls to laboratory decisions.
- Add a Projects & Priorities workspace with internal vineyard work, Home Assistant Google Tasks, and Google Calendar views, plus a rotating TV work-plan page.
- Add Cellar Operations with clearly marked old-system demo tanks, fermentation processes, and a path to the future tank-monitor entities.
- Put live weather at the top of Today, expand weather measures to solar and evapotranspiration, and add clickable parcel detail views with map links.
- Add read/print actions for Fatture and DDT documents and default Finance to open documents, with optional all or closed/paid filters.
- Add simple vintage blend planning with component quantities, target grapes, estimated 15 kg crates, expected wine yield, target volume and bottles, timing, approval, and prior-vintage comparisons directly inside Grapes & Vintage.
- Make the TV page cycle and data-refresh intervals configurable in the add-on options (25 seconds and 120 seconds by default).
- Drive Projections from the current blend plan when one exists, including estimated 15 kg crates, liters, and bottle equivalents.
- Recalculate the displayed harvest recommendation from recorded weather/GDD forecasts, grape labs, maturity samples, field reports, and the manual plan, while retaining human approval.
- Separate background ingestion timers so weather and Gmail no longer interfere, keep uploads/WhatsApp analysis immediate, and optionally refresh the read-only Fatture in Cloud mirror every 360 minutes.
- Make configured TV camera entities authoritative and use automatic gate/door discovery only to fill remaining camera slots.

## 0.24.8

- Show the live Solar, Grid, Generator, and Battery lights on the main Vineyard Operations Today page as well as the TV kiosk.

## 0.24.7

- Add live Solar, Grid, Generator, and Battery indicator lights to the TV Today page using available Home Assistant power sensors.
- Treat nighttime/zero production as idle rather than an error, and label missing sensors without inventing a status.

## 0.24.6

- Show a red GW2000 service indicator when Home Assistant reports no usable live weather entities instead of marking an empty sync as healthy.

## 0.24.5

- Fall back to strongly named Home Assistant weather sensors when the GW2000/Ecowitt device prefix is absent from generated entity IDs.

## 0.24.4

- Prefer the current Home Assistant GW2000 observation on the TV Today page while retaining MariaDB observations as the historical series.

## 0.24.3

- Discover GW2000/Ecowitt weather sensors from their entity IDs, friendly names, and device classes so renamed Home Assistant entities still populate the Today and TV weather views.
- Use the same discovered entity set for live readings and Recorder history imports.

## 0.24.2

- Make Home Assistant camera, solar, weather, and notification access resilient to both current and legacy Supervisor token injection paths.
- Keep all Home Assistant credentials private; diagnostics continue to report presence only, never token values.
- Show the TV clock, date, greeting, and update time in the configurable vineyard time zone (Europe/Rome by default).

## 0.24.1

- Requests the Home Assistant supervisor token needed for live camera, solar and GW2000 access.
- Ignores placeholder `null` treatment text and prevents stale historical plans from replacing the current disease-pressure review.

## 0.24.0

- Simplifies Treatments around one clear next action, timing, and evidence-based reason.
- Adds yearly treatment totals, monthly history, current disease pressure, and a processed-actions audit view.
- Adds Today and TV service indicator lights plus a fuller TV Today page.
- Adds DDT mirroring, Fatture in Cloud sync indicators, printable reporting copies, year-over-year finance charts, and projections.
- Adds Gmail check controls for the reviewed intake workflow.
- Adds detailed grape harvest lots and cellar blend/yield details to the Vintage page.
- Includes a secure public website feed receiver and an updated `about.php` using the sanitized vineyard database feed.

## 0.23.1

- Add safe Home Assistant connection diagnostics to the LAN-only TV data feed so missing solar, weather, and camera access can be resolved without exposing the Supervisor token.

## 0.23.0

- Add a fifth automatically rotating TV page with the live Home Assistant ADS-B aircraft map on port 8080.
- Use the Home Assistant host address so the map works from the vineyard TV and other kiosk browsers.
- Keep the aircraft map interactive, with a pause-rotation hint and a full-map control in the Baiamonte display design.
- Automatically include Home Assistant gate, door, entrance, driveway, and access cameras on the TV camera wall while excluding unrelated indoor cameras.

## 0.22.2

- Accept workbook vintage years stored as decimal text when backfilling authoritative treatments under MariaDB strict mode.

## 0.22.1

- Fix the MariaDB treatment migration so the application starts cleanly after the 0.22 update.

## 0.22.0

- Make the Vineyard Operations menu a responsive two-row layout and improve readable charts throughout the app.
- Restore authoritative historical vintage totals in multi-year harvest and cellar comparisons, without turning missing values into zeroes.
- Import and display the five authoritative vineyard treatment instructions with source text, assignments, doses, and clear missing-actual warnings.
- Add focused English/Italian AI questions for laboratory results and treatments, while keeping treatment approval with the agronomist.
- Add an interactive AI review inbox for documents, photos, screenshots, Gmail, and WhatsApp items before proposed data is saved.
- Keep original intake files attached to the approved lab, treatment, harvest, labor, observation, issue, or decision record.
- Add laboratory reading guidance, prior-result comparison, editable review notes, and full multi-year trends.
- Add practical issue and decision controls for monitoring, recording a decision, and resolving an item.
- Add selectable multi-year comparisons for vintages, projections, and olives, including actual results against working projections.
- Improve Home Assistant weather, solar, and camera discovery for the TV display and add restrained motion with reduced-motion support.
- Show visible source errors instead of leaving optional panels silently blank.

## 0.21.0

- Replace workbook-style data entry with six simple daily actions: work, harvest, cellar, treatment, labor, and observation.
- Keep maturity samples, new cellar lots, fermentation checks, equipment/sanitation, labs, stock, olives, and issues under one optional section.
- Add gross/tare harvest reconciliation and optional lot, condition, destination, fruit-temperature, and Babo fields.
- Add a multi-year operating view for harvest, cellar, labor, treatments, laboratory samples, olives, and oil.
- Fix photo and PDF attachments on quick-entry records so evidence links to the saved row.
- Add live Home Assistant solar information and core vineyard facts to the TV display.
- Add a fourth TV page with six explicitly selected exterior Home Assistant camera views; the supervisor token stays server-side.
- Rotate all four TV pages automatically every 25 seconds, with manual navigation, pause, and fullscreen.
- Add English/Italian assistant voice dictation and answer playback without storing recordings.

## 0.20.0

- Add transparent Baiamonte app/sidebar logos for both light and dark themes.
- Fix Vintage, Refresh, quick-entry cancellation, and all Vineyard Records controls.
- Add treatment history and safety status, weather-based disease/heat pressure screening, agronomist review tracking, and alerts.
- Add historical laboratory reports, multi-year charts, searchable results, and audited corrections.
- Add multi-year weather comparisons, Baiamonte Weather CSV import, and incremental Home Assistant GW2000 recorder backfill/live sync.
- Add a review inbox for Gmail attachments, WhatsApp webhook messages, photos, screenshots, and uploaded reports.
- Add optional OpenAI-powered extraction and read-only vineyard questions; treatment approval remains human-controlled.
- Make Finance a read-only reporting mirror of authoritative Fatture in Cloud records.
- Add the tested Baiamonte Overview dashboard and REST sensor package to the GitHub release.
- Add workbook-style Grapes & Vintage, Projections, Olives, Blocks & Atlas, Issues & Decisions, full Lab Trends, and Weather Trends pages.
- Add optional photo/PDF evidence to field observations, labor, work, harvest, cellar, treatments, lab samples, olives, and issues.
- Automatically analyze approved Gmail, WhatsApp, photo, screenshot, and document intake into structured review records.
- Add a separate Finance-free kiosk dashboard for the `display` NSPanel and `tv` accounts.
- Add a dynamic, presentation-safe Baiamonte TV webpage on LAN port 8101 with live rotation, charts, full-screen controls, and no write routes.
- Rename the Home Assistant sidebar item to Vineyard Operations.

## 0.1.5

- Allow finance-only, funding-only, or vineyard-only workbook imports.
- Ignore the empty upload placeholders browsers send for unselected workbook fields.

## 0.1.4

- Resolve finance products by either their existing name or SKU during workbook imports.
- Backfill a missing SKU when the workbook matches an existing product by name.
- Let every quick-entry dialog close with Cancel, the close button, Escape, or a backdrop tap without requiring input.

## 0.1.3

- Fix MariaDB workbook imports when a season or grape variety already exists.
- Keep the import transactional and preserve the existing database identifiers.

## 0.1.2

- Add the official Tenuta Baiamonte logo and app icon to Home Assistant.
- Add a finance-only workbook check and controlled import screen.
- Require explicit backup verification before any workbook rows are committed.
- Keep each import transactional, size-limited, and traceable to source rows.

## 0.1.1

- Allow the optional external website publishing URL to remain blank.
- Include the MariaDB schema, vineyard interface, finance access controls,
  contractor hours, laboratory comparisons, reporting, and public harvest feeds.
## 1.0.6

- Extends the bilingual WhatsApp Manager and Reporter assistants across the unified work plan, projects/tasks, operational calendar, Italian holidays, planned treatments, harvest projections, recorded contractor hours, alerts, labs, cellar, cistern, traffic and approved Home Assistant context.
- Classifies explicit WhatsApp project/task submissions for the existing human review workflow; chat never directly approves treatment application or silently changes authoritative records.
- Stops an omitted Meta `platform_type` field from falsely marking an otherwise authenticated WhatsApp sender as unregistered; real outbound failures remain visible and actionable.

- Combines projects and tasks into one compact Work plan, with project/category grouping instead of two competing task surfaces.
- Makes the configured Baiamonte Google Tasks entity the shared team store while MariaDB retains the canonical operational record, source links, and audit history.
- Adds MCP work-plan and Apple Reminders synchronization tools for the dedicated `Baiamonte` and `Baiamonte Treatments` lists.
- Merges duplicate source items by stable source ID first and normalized title second, preserving every source link and returning duplicate Apple IDs for safe completion instead of deletion.
- Adds dated work, planned treatments, projected harvests, recorded contractor attendance, open issue deadlines, Italian holidays, and Google Calendar events to one deduplicated operational calendar.
- Keeps treatment reminder completion separate from agronomist approval and from an applied-treatment record.
## 1.4.59

- Added a non-persistent vineyard/olive treatment scenario simulator with predicted review timing, verified product candidates, calculated mixture quantities, sprayer batches, PHI screening, stock readiness, and explicit approval blocks.
- Added live field-review requests with block or whole-estate scope, structured photo/count instructions, AI sampling limits, and Work Plan task creation.
- Routed hail through damage and harvest-loss assessment plus a 24–72-hour wound/mold follow-up; treatment prediction runs only when symptoms support a disease target.
- Added a record-by-record treatment safety audit for current label evidence, exact completed-use quantities, sprayer calibration, PHI conflicts, and multi-product mixture verification. Unknown evidence is visibly flagged and excluded from prescription reuse.
- Extracted treatment scenario routes and action history into a dedicated domain module to keep the primary application module within its enforced size budget.

## 1.4.60

- Routed structured Growth Stage reports exclusively to harvest prediction, removing the unrelated treatment recalculation and requiring a variety so evidence cannot land in an unusable unassigned record.
- Added controlled Fruit maturity / ripening progress and Uneven ripening observations; these wait for representative report/photo evidence before refreshing harvest.
- Added an AI harvest-evidence gate so unrelated photo notes cannot silently invalidate pick-date forecasts. Visible maturity, ripening variability, and scope-aware yield risk are returned as auditable route outcomes.
- Kept photographs as supporting evidence only: they cannot infer Brix, pH, acidity, YAN, chemical maturity, picking readiness, or an exact harvest date.
- Expanded harvest evidence with phenology completion percentage and scoped field-loss details, while retaining reviewed, variety-linked current-vintage grape laboratory results as the authoritative numeric maturity input. Maturity samples now also require their grape variety.
- Tightened MCP ingestion so unreviewed/non-grape laboratory records and maturity observations awaiting photos do not trigger misleading harvest refreshes.

## 1.4.61

- Unified quick entry, canonical APIs and MCP ingestion around the same explicit observation routes for damage, disease/treatment, phenology, maturity and harvest evidence.
- Added scope-aware AI damage assessment chains that preserve prior determinations, support whole-estate hail events, distinguish AI estimates from agronomist confirmation and recalculate forecast loss as follow-up reports arrive.
- Added visible photo-analysis status and polling so field submissions move through queued, analyzed, review and failed states without silent pipeline gaps.
- Added treatment simulation, field-review requests, stock shortfalls and safety evidence for labels, applied quantities, calibration, PHI and mixture verification; uncertain records remain blocked from unsafe prescription reuse.
- Reconciled OSSICLOR 20 FLOW with the manufacturer density range and a Baiamonte planning density of 1.40 kg/L while leaving unsupported IMPULSIVE conversions blocked.
- Improved scoped scouting and phenology displays, projection refresh reliability, startup rendering, and the end-to-end integrity audit for current and historical years.
# 1.5.9

- Adds a dedicated Enology bottling workspace that converts one or more traced tank lots into finished-bottle inventory, snapshots every linked legal parcel, records process loss, and clears the source vessels only after physical completion is confirmed.
- Adds editable vintage packaging costs for bottles, corks, front/back labels, capsules and case boxes. The newest matched Fatture in Cloud invoice line takes priority; older invoice, order and quote evidence remains clearly identified as fallback.
- Mirrors detailed Fatture in Cloud document lines so newer supplier prices can supersede prior-year estimates without making Fatture in Cloud writable.
- Seeds owner-authoritative 2023–2025 wine volume and 750 ml equivalent totals while preserving the unknown 2024 grape weight.
- Adds posted product-cost estimates to treatment simulations and completed Agronomist treatment records, with incomplete prices or unit conflicts visibly flagged.
- Separates Damage into its own Agronomy tab, keeps Field focused on observations and phenology, and makes each dated damage card show that report's own Agronomist result, independent system estimate and change from the prior report.
- Compacts Treatments around live decisions and application records, moves infrequent product/sprayer setup into one expandable area, and tightens the Simulator's inputs and calculated-program layout.
- Adds a dedicated annual Fertilization tab for vineyard soil-report uploads, structured laboratory values, year-over-year comparison, conservative screening and an Agronomist-reviewed planning basis that never bypasses Treatments.
## 1.10.27

- Added an explicit per-lot white-wine malolactic decision: undecided, allow MLF, or block MLF.
- Suppressed white-wine MLF bacteria and activator recommendations while MLF is undecided or blocked; allowed MLF remains gated by stage, malic-acid evidence, temperature and product timing.
- Added a separate white-wine MLF roadmap stage and control, keeping the decision distinct from racking, stability and aging products.

## 1.10.26

- Scoped the laboratory decision table, next-test request, scheduled tests, current chemistry, fermentation kinetics, and comparison views to the actively selected wine lot.
- Rebuilt the red-wine roadmap so Nerello pressing, malolactic fermentation, settling/racking assessment, stabilization and aging are separate ordered decisions instead of one combined “Press, finish & age” product bundle.
- Kept pressing as a physical cellar operation with no implied additive; MLF, fining, stability and texture products remain in their own evidence and process gates.

## 1.10.25

- Recorded the owner-confirmed 30 g Enartis WINY addition to the primary Grecanico white on 1 October 2026 and exposed the official technical sheet in the product catalog.
- Recorded the subsequent racking from T-03 into a provisional closed-top vessel without inventing its physical identifier, material, rated capacity, exact fill or operation time.
- Moved the primary Grecanico lot into active post-fermentation aging, emptied the former fermentation-tank control card, and scheduled the focused pH/free-SO2/total-SO2 verification needed before another sulfite decision.
