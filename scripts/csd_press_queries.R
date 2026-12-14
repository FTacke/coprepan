# Run the press queries (scripts/csd_press_queries.sql) over a CO.PRE.PAN CSD state from R, with R's own duckdb package and
# nothing from Python: the reader is the plain SQL of views.sql (contract section 9).
#
#   Rscript scripts/csd_press_queries.R <views.sql> <root that replaces ${PACKAGE}> <queries.sql> <out.json>
#
# views.sql comes from a package (data/views.sql) or from `python scripts/csd_press.py views-sql`. For every query the result
# is digested inside DuckDB (each row as to_json, joined by newlines, SHA-256), so Python and R results compare exactly.

suppressPackageStartupMessages({ library(DBI); library(duckdb); library(jsonlite) })
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 4)
views <- paste(readLines(args[1], encoding = "UTF-8", warn = FALSE), collapse = "\n")
views <- gsub("${PACKAGE}", gsub("\\\\", "/", args[2]), views, fixed = TRUE)
statements <- Filter(function(s) nzchar(trimws(s)), strsplit(views, ";\n", fixed = TRUE)[[1]])
con <- dbConnect(duckdb())
t0 <- Sys.time()
for (s in statements) dbExecute(con, s)
open_seconds <- as.numeric(difftime(Sys.time(), t0, units = "secs"))

text <- paste(readLines(args[3], encoding = "UTF-8", warn = FALSE), collapse = "\n")
blocks <- strsplit(text, "-- name: ", fixed = TRUE)[[1]][-1]
results <- list()
for (b in blocks) {
  name <- trimws(sub("\n.*", "", b))
  sql <- sub(";\\s*$", "", trimws(sub("^[^\n]*\n", "", b)))
  t1 <- Sys.time()
  res <- tryCatch(dbGetQuery(con, paste0(
    "SELECT count(*) AS n, sha256(coalesce(string_agg(j, chr(10) ORDER BY rn), '')) AS digest FROM ",
    "(SELECT row_number() OVER () AS rn, to_json(q)::VARCHAR AS j FROM (", sql, ") AS q)")),
    error = function(e) e)
  if (inherits(res, "error")) {        # e.g. a table the state does not bind: reported, never hidden
    results[[name]] <- list(error = strsplit(conditionMessage(res), "\n")[[1]][1])
    next
  }
  results[[name]] <- list(rows = res$n[[1]], digest = res$digest[[1]],
                          seconds = round(as.numeric(difftime(Sys.time(), t1, units = "secs")), 3))
}
out <- list(reader = paste0("R ", R.version$major, ".", R.version$minor, " duckdb ", as.character(packageVersion("duckdb"))),
            open_seconds = round(open_seconds, 3), queries = results)
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE), args[4], useBytes = TRUE)
dbDisconnect(con, shutdown = TRUE)
