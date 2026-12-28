# JUFOSearch guide

[Open JUFOSearch](https://jufosearch.vercel.app/)

## Run locally

From the repository directory, run `python3.12 -B server.py` and open [localhost](http://127.0.0.1:8765/). Use the designated Workspace agent interpreter when working on the shared MacBook. Pass `--port 8876` to choose another port. No package installation or frontend build is required.

## Search

### OA publishing routes

Optionally open **Preferences** beside the recent searches to choose an institution and funder. **Apply** shares the selection across this page's journal cards; **Remember on this browser** also saves it in local storage for later visits. **Reset** removes only these preferences and restores the Aalto/RCF defaults. Browser storage can be unavailable or cleared; preferences are not an account profile or a shared visitor history. The settings open in a native popover instead of expanding the landing page. Each card's **OA routes** uses the current selection and offers **Change** without requiring a trip back to the search box.

Institution suggestions cover every country and are sorted by country, then name. Choose a specific name or ROR. Funders use all 29 distinct policy IDs on the [official JCT list](https://journalcheckertool.org/funder-ids/), checked on 23 November 2026; UK research councils share the UKRI policy ID. Country groups organise the selector, while internationally operating organisations have their own group. Aalto and RCF remain the defaults. A different OA institution does not change the separately labelled Aalto APC terms.

**Check routes** confirms publishing options for the selected combination. Green means a confirmed route; no route, an unmatched journal and a service failure have distinct messages. Full conditions and attribution remain under **Conditions and sources**. Applying new preferences clears previous results; rechecking preserves the current result while loading.

The checker verifies the active ROR record, funder and returned ISSN. It tries the JUFO record's ISSN-L first, followed by its other registered identifiers only on identity mismatch. A real negative verdict is not retried under another identity. Resolved checks are cached for up to an hour per process and five minutes at the CDN. ROR validation, funder wording and calculation run concurrently; source failures are not cached as verdicts.

JCT policy results do not confirm APC funding. Aalto's prior licence policy remains separate guidance for submissions from 1 January 2026. Content is attributed to cOAlition S / European Science Foundation under CC BY 4.0. See the [API documentation](https://journalcheckertool.org/apidocs/) and [Aalto policy](https://www.aalto.fi/en/open-science-and-research/aalto-university-prior-licence-model).

### Journal discovery

Use the single box for a journal title, ISSN, initials or up to eight keywords separated by commas or semicolons. Examples include `Computers and fluids`, `0045-7930`, `C&F`, `ml, pasr` and `CFD, ML, SGS, TCI`. Space-separated recognised abbreviations also work. Exact titles and identifiers take priority. Initials can identify several journals; compare titles and ISSNs. Select a journal in the results list to inspect its details alongside the list; on narrow screens the details follow the list.

Title and topic searches use prepared metadata. Ordinary searches do not wait for Crossref, JUFO or FinELib requests. Filters apply to the complete returned set, including inactive and unclassified JUFO series records. Results show 50 journals per page by default, with options for 100 or 150.

**Related topics** explains a candidate using OpenAlex subject profiles. At least two concepts must be related for a multi-keyword candidate. Profiles describe a journal's subjects; they do not establish that the requested methods occur together in one paper. Broader discovery terms connect PaSR and TCI with turbulent combustion, and SGS with large-eddy simulation. These hints are not used as substitutes for the requested concepts when checking article evidence. A missing profile does not remove a journal from title or ISSN search.

Select **Find matching articles** to run the slower Crossref check. It searches article titles only, preserves the original keyword requirements, and provides DOI links. **Back to topic matches** restores discovery results. This is a sample, not an exhaustive literature search; incomplete metadata can hide genuine matches. External failures leave the prepared search available.

The five most recent searches stay in the current browser's local storage. Opening an alternative journal is navigation, so it does not add a recent search; its ISSN still identifies the lookup, while the search field shows the verified journal title. Reloading or opening that link in a new tab keeps this behaviour. **Clear history** removes them. Successful prepared responses are also kept in memory for five minutes, up to ten query pages; that cache is not shared between visitors.

## Read the results

**Rankings** combines JUFO history and recent annual levels with a separate table of quartiles calculated from OpenAlex. The subject-area table includes the edition and snapshot date. Hover over a quartile for its field-specific rank. Assistive technology also receives the rank. The quartiles do not affect the default search order. See the [metric method and refresh procedure](metrics.md).

**Alternative journals** loads on demand. Open **Add research keywords** below the search box to guide suggestions with your own topics while keeping the journal lookup. Active filters apply to the top 24 suggestions. The card shows the first six matches and reveals up to six more per click. The score combines topic overlap, shared subject rankings and the gap in OpenAlex two-year mean citedness, with a small penalty for a recorded JUFO level 0. See the [recommendation method](recommendations.md).

The interface uses the locally served Hanken Grotesk font and a neutral search workspace. A single search result opens directly; multiple results appear beside the selected journal's details. The font licence is in `public/fonts/HANKEN-LICENSE.txt`.

The theme button follows the device preference initially and saves a manual light or dark choice only in this browser. JUFO and quartile badges share four colour tiers: JUFO 3/Q1 indigo, 2/Q2 blue, 1/Q3 ochre, and 0/unclassified/Q4 slate. The visible labels retain each metric's meaning; shared colour does not convert one classification into the other.

Agreement status uses 1 January 2027 as its earliest effective date, even before that date. Elsevier's 2026 agreement does not cover articles accepted from 2027; check Aalto for any new agreement. Other agreements retain their recorded expiry and observation dates and still require verification. Listed APC prices appear beneath Aalto support, with the original currency and an OpenAlex source link. EUR is preferred when reported, otherwise USD or another reported currency. The price snapshot is 2026-10-14 and is not an invoice quote. Discounts, taxes, eligibility and article types can change the payable amount; no discounted invoice amount is inferred. Missing prices remain unavailable.

A journal title opens its publisher website when a usable URL is present. APC support links to dated agreement details or Aalto SciFree. Agreement licences and journal licences remain distinct. The footer gives the JUFO snapshot date; source dates and agreement expiry are retained in the data and agreement dialog. Eligibility, article types and quotas still require checking with Aalto.

The publishing-model value explains Gold, Diamond, Hybrid and uncertain status on hover, keyboard focus or tap. Publisher lists and OpenAlex supplement missing JUFO models across journals. **Not fully OA** does not confirm a Hybrid option, and OA status never establishes Aalto funding. See [publishing-model evidence and refresh](publishing-models.md).

The history graph shows the full available JUFO history, excluding years before publication began. The table shows the latest five years. Hover or focus a point for its year and level. Missing values use open markers and dashed links at the baseline; a recorded level zero stays distinct from missing data. Unclassified journals are not assigned level zero.

## Refresh the prepared data

Tracked files under `data/` are compressed public metadata, not a private database. Refresh them before a release when the source information needs updating; the app does not silently replace them during a visitor's search.

1. Download the official [CSC bulk export](https://jufo-rest.csc.fi/v1.1/massa.json.zip) into an execution artefact directory outside the source tree.
2. Run the following command from the repository root, replacing the two paths with that directory's paths.
3. Run the checks below, inspect the source dates and changed files, then commit the snapshots with the code that consumes them.

```sh
python3.12 -B -m scripts.refresh_catalogue --bulk /absolute/path/massa.json.zip --cache /absolute/path/source-cache
```

The refresh builds title and topic indexes, peer profiles and a read-only SQLite store of compressed journal records. Topic search keeps posting IDs and weights in numeric arrays and builds result rows only for journals with the required keyword coverage. Search loads detailed records for the current batch. For broad searches, the first page appears while the remaining matches load. Filters become available after all batches arrive, and open card sections are preserved. Run `python3.12 -B -m scripts.prepare_search` after changing the source catalogue or topic snapshot independently. Source checksums reject stale indexes.

The script obtains full v2.1 series records and checks coverage against every series ID in the bulk export. It then retrieves OpenAlex topic descriptors and source profiles by registered ISSNs, plus the FinELib Elsevier list. Downloads are bounded and resumable within the same day; an older cache is refreshed. Each snapshot is replaced atomically after its preparation succeeds. A failed refresh exits with an error; do not publish an incomplete set of files.

JUFO retains its own levels, histories, licences and OA metadata. OpenAlex supplies topic profiles, publishing-model evidence and the inputs for our calculated quartiles, not JCR quartiles or SCIE status. Topic profiles use the API's retained topic counts across its available publication history, not a fixed-year article cohort; these counts are normalised for ranking and are not probabilities. Ambiguous ISSN joins are excluded. FinELib terms retain their agreement expiry, and the selected SciFree observations retain their original observation dates.

Sources: [CSC API](https://wiki.eduuni.fi/spaces/cscvirtajtp/pages/578257375/v2.x), [OpenAlex source attributes](https://help.openalex.org/data/sources/attributes/), [Aalto publishing agreements](https://www.aalto.fi/en/services/open-access-agreements-by-publisher), [FinELib Elsevier agreement](https://finelib.fi/open-access-publishing-in-elsevier-journals/).

## Verify and host

```sh
python3.12 -B -m unittest discover -s tests -q
node --test tests/*.cjs
```

Tests cover prepared search without network access, complete pagination, initials, Unicode, missing levels, history, topic explanations, title-only article evidence, agreement matching and compressed responses. The snapshot checks also exercise the shipped data.

Vercel serves `public/` and runs `api/search.py` using the shared handler. `data/**` must be included in the Function bundle. Prepared API results are returned in batches of at most 1,000 records. The browser requests an initial batch of 100, then collects the rest before enabling filters, with at most three page requests in flight when a total count is available. JSON responses support gzip. Complete successful responses are cached on the CDN for five minutes; source failures are not cached. Legacy journal pagination remains available, `mode=auto` and `mode=fast` use prepared discovery, and `mode=articles` explicitly requests live paper evidence.

## Refresh listed APCs

Run `python3.12 -B -m scripts.refresh_fees --sources /absolute/path/openalex-sources/2026-10-14` against the complete public Sources snapshot. The parser accepts only finite non-negative list prices with stated currencies, verifies source coverage, and omits ambiguous ISSN matches. It never substitutes reported paid amounts, missing prices or Aalto support terms for a list APC.
