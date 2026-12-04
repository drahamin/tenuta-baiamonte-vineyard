# Admin → Analytics

This read-only admin page reads GA4 property **424146431** (`baiamonte-website`) and Google Search Console domain property **`sc-domain:tenutabaiamonte.com`**. Reports load on demand and use a ten-minute in-process cache for historical results and a short cache for realtime. Realtime refreshes while its view is open; there is no new ingestion or background job. Credentials and access tokens stay on the server.

## Connect Google

1. In the intended Google Cloud project, enable **Google Analytics Data API** and **Google Search Console API**. Create or select a dedicated Google service account with no project-wide roles for this integration.
2. In GA4 **Property access management** for 424146431, give that service account email **Viewer** access to this property only. In Search Console for `tenutabaiamonte.com`, add the same identity with permission to read Performance reports. Do not share other properties.
3. Provision the service account JSON at `/homeassistant/.baiamonte-private/website-analytics-service-account.json` on the server. Use a root-owned mode-0700 directory and a mode-0600 file outside the app's served assets. For a non-add-on environment set `WEBSITE_ANALYTICS_CREDENTIALS_FILE` to a private server-side path. Do not place the JSON in Git, browser assets, chat, or the public website. To override the Search Console property in a non-add-on environment set `WEBSITE_SEARCH_CONSOLE_SITE`; the default is the Baiamonte domain property confirmed in Google.
4. Open Admin → Analytics. Compare active users, new users, and sessions for the same explicit dates with GA4, then check Realtime and Google Search separately. Date totals use the property's own timezone; Search Console reports finalized data in Pacific time. No rows, source errors and privacy thresholding are not replaced with fabricated values.

This covers published Data API reporting dimensions, not a pixel-for-pixel copy of Google. Google's peer benchmark band, native Insights, saved custom explorations and configuration controls remain in Google. Manual campaigns show manual campaign tags rather than assuming a campaign is off-Google. The cohorts view compares up to four mature single-day acquisition cohorts. Search Console can omit some low-volume search queries.
