# Golden CSD stores

One small store and package per writer (synthetic content only), written by that writer's own code, with the rows every reader
must return (`expected.json`). CO.RA.PAN, CO.PRE.PAN and Studies each hold the same files and read both.

| folder | written by | commit |
|---|---|---|
| `corapan/` | CO.RA.PAN `scientific_dataset` | `e22598ce7` |
| `coprepan/` | CO.PRE.PAN `coprepan.csd` | `4489294` |

`store/` holds two working states (`s1`, `s2`), two releases (`r1`, `r2`), a column that stays null, columns whose first values
arrive in `s2`, a second version of one document, a removed document and a compaction with retirement. `package/` is the minimised
BagIt package of `r1`. `coprepan/rotated/` is an overlay over `coprepan/store` (files under `files/`, `REMOVED.json`): `d4`
withdrawn, the registry epoch sealed, release `r3` frozen in the next epoch.

The files are frozen: the digests in the manifests depend on their bytes (`.gitattributes`: `-text`). Copy state is not stored,
so copy them to a scratch folder before reading or verifying.

The fixtures are 243 files with repository paths of up to 145 characters, so under the Windows path limit of 260 characters keep the folder path of a checkout under 110 characters.

## Regenerate

With `PYTHONPATH` at the `src` of a checkout of the writer commit and a Python with `pyarrow` and `duckdb`, one writer at a time:

    python make_golden_csd.py corapan  <scratch>/gold
    python make_golden_csd.py coprepan <scratch>/gold

The CO.RA.PAN writer also needs `config/csd_type_registration_policy.json` of its checkout. Regeneration changes timestamps and
therefore digests: replace a writer's folder as a whole, in all three repositories.
