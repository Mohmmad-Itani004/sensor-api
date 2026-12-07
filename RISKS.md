# Risks

| Risk | What could go wrong | How we fixed it or would fix it |
| :--- | :--- | :--- |
| User text shown as HTML (XSS) | A sensor_id like `<script>...</script>` would run in every visitor's browser: it could change the page, show fake readings, or send visitors to another site. | **Fixed:** every user value on the dashboard goes through `html.escape`, so it is shown as text. Test A8 checks this. |
| Store grows without limit | Anyone can keep POSTing readings until the server runs out of memory and crashes (denial of service). | **Fixed:** the store keeps at most 10,000 readings and drops the oldest (reviewer agent finding). Would also add rate limiting per client. |
| No authentication | Anyone who can reach the API can add fake readings or read all data, so the dashboard and stats cannot be trusted. | **Would fix:** require an API key (sent in a header, stored in an environment variable, never in the code) for `POST /readings`, and serve the API over HTTPS. |
