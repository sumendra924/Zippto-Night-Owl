# Early Power BI Anonymous Publish-to-Web Check

Run this **5-minute test before Day 4** so there are zero last-minute surprises before the **Dec 27, 11:59 PM IST** deadline.

## Checklist
1. **Desktop availability:** Confirm whether Power BI Desktop is installed (it was not found on `PATH` or in `C:\Program Files\Microsoft Power BI Desktop`). Install from Microsoft Store or https://powerbi.microsoft.com/desktop/ if using Power BI.
2. **Account type:** Sign in to https://app.powerbi.com with a **work/school Microsoft 365 account** (personal `@gmail.com` / `@outlook.com` accounts cannot use Publish to web).
3. **Harmless test dataset:** Upload a tiny 3-row dummy Excel/CSV table (e.g., `City, Orders`: `A, 10`, `B, 20`) — **never upload raw Zippto customer data**.
4. **Test Publish to web:**
   - Open the published report in Power BI Service.
   - Click **File → Embed report → Publish to web (public)**.
   - If you see *"Contact your admin to enable embed code creation"*, your tenant blocks anonymous public links.
5. **Incognito test:** Open the generated public URL in an **incognito/private browser window** (signed out). Confirm the visual loads and a filter works without prompting for login.
6. **Fallback decision:** If Publish to web is blocked or you lack a work/school account, we will deploy our **Streamlit fallback** on Day 4 (already installed locally: `streamlit 1.67.0`) while keeping all Power BI DAX/view/layout artifacts in `powerbi/`.
7. **Privacy warning:** Any dataset published via Power BI Publish to web is visible to **anyone on the internet** — publish only aggregated/non-PII model views (exclude `customer_id`).
