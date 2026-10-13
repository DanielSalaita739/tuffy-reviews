# DASH-309 — Manual Browser Extension Test Cases

Use these cases with the unpacked extension in Google Chrome. Record the actual result and status as PASS, FAIL, or BLOCKED. Screenshots or console output should be attached when they help explain a failure.

| ID | Test | Steps | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- |
| MAN-001 | Install/start extension | Open `chrome://extensions`, enable Developer mode, choose **Load unpacked**, and select `extension/`. | Extension installs without a manifest error and can be opened. | Not yet executed | NOT RUN |
| MAN-002 | Permissions | Inspect the installed extension and open it on a supported page. | Requested permissions match the manifest and required browser behavior works. | Not yet executed | NOT RUN |
| MAN-003 | Open/close repeatedly | Open and close the extension popup at least five times. | Popup loads consistently without becoming blank or unusable. | Not yet executed | NOT RUN |
| MAN-004 | Current product detection | Navigate to a supported product page and open the extension. | Current product is detected and Product information is populated. | Not yet executed | NOT RUN |
| MAN-005 | Product navigation | Move from one supported product page to another and reopen/refresh the extension. | Dashboard changes to the newly selected/current product rather than retaining stale information. | Not yet executed | NOT RUN |
| MAN-006 | Product Dashboard | On a supported product page, inspect name, retailer, image, price, loading, and error behavior. | Available Product fields display correctly and unavailable fields do not break the popup. | Not yet executed | NOT RUN |
| MAN-007 | Reviews Dashboard | Select/open a product that has saved Reviews information. | Reviews information is readable and corresponds to the selected product. | Not yet executed | NOT RUN |
| MAN-008 | Refresh/revisit | Refresh Product/Reviews information or revisit a previously viewed product. | Extension updates or reloads information without duplicate/stale UI behavior. | Not yet executed | NOT RUN |
| MAN-009 | Unsupported page | Open the extension on a non-product or unsupported page. | Extension shows an understandable unsupported/empty state and does not crash. | Not yet executed | NOT RUN |
| MAN-010 | Incomplete/unavailable data | Use a product/page where information is missing or make the data source unavailable when practical. | Loading/error/fallback states remain understandable and the popup remains usable. | Not yet executed | NOT RUN |

## Recording defects

For a failed case, record the test ID, browser/version, page used, exact reproduction steps, expected result, actual result, severity, and any useful screenshot or console output. Significant defects should become Jira backlog items.
