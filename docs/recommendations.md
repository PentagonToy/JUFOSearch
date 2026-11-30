# Similar journal suggestions

Alternative journals finds venues with overlapping research topics and favours those with comparable OpenAlex citation indicators. Check the journal's scope before submitting. Optionally enter research keywords beneath the main search box. When supplied, suggestions stay within the reference journal’s subject scope. Candidates need the same minimum topic overlap of 0.04 as the default shortlist. For equal keyword coverage, keyword relevance is weighted by the square root of this overlap. The reference journal is excluded.

## Interface

Open **Alternative journals** inside a journal card to load suggestions. The first six matches appear immediately after loading. **Show more** adds up to six at a time, with a maximum of 24. **Show fewer** returns to the first six. Closing and reopening the section preserves its loaded list.

Active filters apply to the ranked shortlist of up to 24 suggestions before the first six matches are shown. A filter can return fewer matches because its search is limited to that shortlist.

Each suggestion shows its title, publisher, JUFO level, a compact range of OpenAlex-derived subject quartiles, the listed APC when known, Aalto support or a verification link, and one shared-topic explanation. Aalto support opens the existing agreement details. Missing prices and support are not interpreted as zero charges or funding entitlement. Clicking the journal title opens its lookup in JUFOSearch.

## Ranking by subject fit

Candidates are active JUFO channels with an OpenAlex topic profile. The JUFO catalogue also includes publication series, which can appear when their profiles match. The reference channel is excluded. Profiles are normalised retained topic counts. A candidate needs weighted Jaccard overlap (`S`) of at least 0.04.

Rank candidates by `sqrt(S) × (0.80 + 0.08 × Q + 0.12 × R) × C`, with 0.05 subtracted for an explicit JUFO level 0. A recorded level of 1, 2 or 3 and an unclassified level all receive zero adjustment. Return up to 24 candidates scoring at least 0.32. Break ties by greater topic overlap, then by JUFO ID. Each card displays the shared topic with the largest common profile weight.

- `Q` is one minus the mean absolute quartile difference across shared subject areas divided by three.
- `R` is one minus the mean absolute difference in relative rank across those same areas. Relative rank is `(rank − 1) / (population − 1)`, with zero at the top of the field. This can distinguish journals within the same quartile.
- `C = 1 / (1 + (G / 1.15)²)`, where `G = log₂((1 + reference citedness) / (1 + candidate citedness))`. Citedness is the OpenAlex two-year mean from the same snapshot for both journals. Adding one limits the effect of small differences near zero. If reference citedness is missing, use 1. If only candidate citedness is missing, use 0.55 to account for weaker evidence of comparable standing.

`Q` and `R` use 0.5 when there is no shared ranked area. With complete data, the score treats differences in citation indicators symmetrically above and below the reference journal. These indicators derive from the same OpenAlex snapshot described in the [metric method](metrics.md). Citedness can vary across fields and publication types. We use it as evidence of journal standing alongside topic overlap and field-specific ranks. The weights and cutoffs are heuristic and require researcher review.

In the shipped data, Science is the sole suggestion for Nature. PLOS ONE appears in the first six suggestions for Scientific Reports. For Applications in Energy and Combustion Science, Proceedings of the Combustion Institute appears first, and Combustion and Flame appears below Combustion Theory and Modelling and Combustion Science and Technology.

## Keyword discovery and evidence

The main search accepts titles, ISSNs, initials and research keywords in one field. For multiple keywords, equally broad matches rank higher when more concepts appear explicitly in substantial OpenAlex topic headings. Ambiguous initials such as C&F preserve all matching identities. Exact titles take priority over topic interpretation. When ordinary title and recorded-initial matches fail, a compact query can match ordered prefixes of every significant title word, such as `Pro` + `C` + `I` or `J` + `Comp` + `Phys`. This is inferred abbreviation matching, not an official alias catalogue. Primary-title matches and greater word coverage rank first; ambiguous identities remain visible.

For `ML, PaSR, PDF`, PDF expands to probability density function only with a fluid/combustion context. PaSR and other recognised domain anchors remain required in the profile evidence, so a generic ML/PDF match from an unrelated field does not replace the requested domain. SGS/LES matching accepts direct topic-keyword support as well as heading evidence. Broader hints remain distinct from proof that methods occur together in one article.

With research keywords, **Find matching articles** in the alternatives section runs the Crossref title search within the same journal scope. Each result links to a matching article. **Back to topic matches** restores the OpenAlex suggestions. A failed or empty article search leaves the topic suggestions visible. The default shortlist requires no external request.

## Preparation and verification

`scripts/prepare_search.py` prepares title/topic postings and normalised peer profiles from the tracked source snapshots. A read-only SQLite index lists the active journal IDs for every topic. The recommender considers only profiles sharing at least one topic and skips decoding a profile or its subject rankings if its maximum possible score is below the cutoff. It loads full journal records for the selected results. Older prepared databases without the topic index scan all profiles. A process cache retains up to 128 recommendation lists. Callers receive fresh row dictionaries for response enrichment.

Tests check bounded output, cross-level recommendations, the explicit level-0 penalty, proximity within and across quartiles, and the effect of large citation gaps and missing metrics. They also compare the recommendations and their order with a full scan. The ranking still needs a broader researcher assessment of topical relevance.

APC prices are dated list-price observations from OpenAlex's public Sources snapshot, stored separately from Aalto agreement terms. They are not reported historical payments, discounted invoices or guarantees of current charges. See the [project guide](guide.md) for refresh commands and the [metric method](metrics.md) for the comparison population.
