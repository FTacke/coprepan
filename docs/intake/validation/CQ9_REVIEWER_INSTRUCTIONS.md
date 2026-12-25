# Instructions for the blind reviewers of the CQ9 qualification

You judge stored pages of Spanish-language press sites for a research corpus of **the outlets' own editorial articles**. You are
given case files. You do **not** know which rule or sample a case comes from, and you must not try to find out: read nothing but
this file, the codebook and your case files.

Codebook: `GOLD_CODEBOOK_2.md` with its amendment `GOLD_CODEBOOK_3.md` (same folder). Its point on CORE is what `core` means.
You judge the **stored page**, not live access: a "declares NOT free" markup alone is no reason to say `no` or `unsure`.

For every case give one JSON object:

```json
{"case": "T001",
 "core": "yes | no | unsure",
 "kind": "article | paid_or_brand | service_listing | notice_or_ad | reader_or_company_text | list_or_index | teaser_or_truncated | other",
 "wall_shown": "yes | no",
 "body_complete": "yes | no | unsure",
 "note": "at most 20 words: the evidence that decided it"}
```

- `core = yes`: a complete article of running prose that the outlet presents as its own editorial content.
- `paid_or_brand`: advertising, sponsored or branded content, a paid promotion (the page or its address says so, or it is plainly
  an advertiser's text). A note that an institution *supported* journalism is not by itself payment: judge what the text is.
- `service_listing`: lottery numbers, horoscope, exchange rates, weather and the like **as a listing or template**; an article
  *about* a lottery or the weather is an `article`.
- `body_complete`: whether the extracted text holds the whole article as far as the page shows it (opening included).

Cases with "Blocks a second extractor adds" ask one more question, as a further key:
`"added_are_article": "yes | no | partly"` — is every added block part of this article's own text (not a comment, promotion,
footer, caption or another article)?

Judge each case on its own evidence. When the file does not let you decide, say `unsure`. Write your answers as one JSON array to
the output file you are told, and nothing else into it.
