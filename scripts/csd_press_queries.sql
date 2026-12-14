-- Press queries over a CO.PRE.PAN CSD state (crosscorpus-scientific-dataset/v1, draft text 3.2), for the reader qualification.
-- Run by scripts/csd_press_queries.R (R duckdb) and scripts/csd_press.py queries (Python duckdb) on the same state: each
-- result is reduced to a digest, so the two readers can be compared. Every query orders its result completely.
-- Each query starts with a name line (two dashes, a space, the word name, a colon, a space, the query name).
-- Second person plural is selected by word form: the NLP layer lemmatises "ustedes" as "tu" with an accent (measured on full-1,
-- 2026-12-14), so a lemma filter finds none. That is a property of the annotation, reported, not corrected here.

-- name: documents_by_country_month
SELECT country_id, publication_month, count(*) AS documents
FROM documents GROUP BY ALL ORDER BY country_id, publication_month NULLS FIRST;

-- name: counted_tokens_by_outlet
SELECT outlet_id, count(*) AS documents, sum(tokens_counted) AS tokens_counted, sum(tokens_total) AS tokens_total
FROM documents GROUP BY outlet_id ORDER BY outlet_id;

-- name: second_person_plural_per_million
SELECT d.country_id, lower(t.form) AS form, count(*) AS hits,
       round(1e6 * count(*) / any_value(n.counted), 3) AS per_million_counted
FROM tokens AS t
JOIN documents AS d ON d.document_id = t.document_id
JOIN (SELECT country_id, sum(tokens_counted) AS counted FROM documents GROUP BY country_id) AS n ON n.country_id = d.country_id
WHERE t.counted AND lower(t.form) IN ('ustedes', 'vosotros', 'vosotras')
GROUP BY d.country_id, lower(t.form) ORDER BY d.country_id, form;

-- name: upos_by_text_type
SELECT u.text_type, t.upos, count(*) AS tokens
FROM tokens AS t JOIN units AS u ON u.document_id = t.document_id AND u.unit_id = t.unit_id
WHERE t.counted GROUP BY ALL ORDER BY u.text_type NULLS FIRST, t.upos NULLS FIRST;

-- name: entity_types
SELECT ent_type, count(*) AS tokens FROM tokens WHERE ent_iob = 'B' GROUP BY ent_type ORDER BY ent_type NULLS FIRST;

-- name: reuse_relations
SELECT relation, text_match, count(*) AS relations FROM relations GROUP BY ALL ORDER BY relation, text_match NULLS FIRST;

-- name: core_decisions
SELECT core_decision, count(*) AS documents FROM documents GROUP BY core_decision ORDER BY core_decision NULLS FIRST;

-- name: ledger_states
SELECT state, count(*) AS rows FROM decisions GROUP BY state ORDER BY state NULLS FIRST;

-- name: first_ten_documents_tokens
SELECT document_id, token_id, form, lemma, upos
FROM tokens_for_documents((SELECT list(document_id ORDER BY doc_order) FROM (SELECT document_id, doc_order FROM csd_documents ORDER BY doc_order LIMIT 10)))
ORDER BY _csd_doc_order, _csd_row_ix;
