# Instructions for the blind reviewers of the CQ12 qualification

You judge stored pages of a Spanish-language newspaper for a research corpus of **the outlet's own editorial articles**. You are
given case files. You do **not** know which rule or sample a case comes from, and you must not try to find out: read nothing but
this file, the codebooks and the case files in your case folder. Do not open the repository, its code or any other folder.

Codebook: `GOLD_CODEBOOK_4.md`, which builds on `GOLD_CODEBOOK_3.md` and `GOLD_CODEBOOK_2.md`. Its point on CORE is what `core`
means. You judge the **stored page**, not live access.

For every case give one JSON object:

```json
{"case": "C001",
 "core": "yes | no | unsure",
 "kind": "article | paid_or_brand | service_listing | notice_or_ad | reader_or_company_text | list_or_index | teaser_or_truncated | other",
 "wall_shown": "yes | no | unsure",
 "body_complete": "yes | no | unsure",
 "note": "at most 20 words: the evidence that decided it"}
```

- `core = yes`: a complete article of running prose that the outlet presents as its own editorial content.
- `paid_or_brand`: advertising, sponsored or branded content, a paid promotion (the page or its address says so, or it is plainly
  an advertiser's text). A note that an institution *supported* journalism is not by itself payment: judge what the text is.
- `service_listing`: a page whose substance is a list or table of data to be used (draw results, planned power or water cuts by
  zone, timetables, prices), with little or no journalistic text around it. An article *about* a lottery or an outage, with its own
  running text, is an `article`, even when it contains a list.
- `wall_shown`: whether the stored page would show a reader a subscription or registration barrier **on this article**. Markup the
  publisher hides (`hidden`) is not shown.
- `body_complete`: whether the extracted text holds the whole article as far as the page shows it (opening included).

Judge the text, not the section name. Judge each case on its own evidence. When the file does not let you decide, say `unsure`. Write
your answers as one JSON array to the output file you are told, and nothing else into it.
