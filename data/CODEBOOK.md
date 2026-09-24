# Extraction codebook

One row = one treatment-vs-control comparison for one outcome in one season.
Keep every season and treatment level as separate rows; the analysis clusters by `study_id`.

| Column | Rule |
|---|---|
| study_id | `FirstAuthorYear` plus a letter if needed (Smith2014a). Same paper = same ID. Same vineyard across papers: note it in `notes`; consider merging IDs. |
| climate_zone | Koppen class of the site (e.g. Csa, Csb, Cfb, BSk). Look up from coordinates, not the paper's wording. |
| cultivar | Prime name as in VIVC (Vitis International Variety Catalogue). |
| hydraulic_class | `iso`, `aniso`, `intermediate`, `unknown`. |
| hydraulic_class_source | `measured_here` (paper measured stomatal response to water potential), `cited`, `assumed`. This is the key moderator for gap 1. |
| outcome | Controlled vocabulary: `yield`, `berry_weight`, `tss`, `ta`, `ph`, `anthocyanins`, `total_phenolics`, `tannins`, `wine_sensory_score`. Add new ones in lower_snake_case. |
| control_label | The wettest treatment in the study, or the grower-standard if no full-irrigation treatment. Note which in `notes`. |
| stress_metric | `stem_wp`, `leaf_wp`, `predawn_wp`, `soil_moisture`, `etc_fraction`, `none_reported`. |
| stress_value_mpa | Seasonal mean (or at-veraison) water potential of the treatment, MPa, negative. Blank if not water potential. |
| stress_timing | `pre_veraison`, `post_veraison`, `season_long`, `other`. |
| mean/sd/se/n | Replicates = experimental units (plots/blocks), not vines or berries. If only SE, fill `se_*`. If only LSD or p-values, leave SD/SE blank and describe in `notes`. |
| data_source | `table`, `text`, `figure_digitised` (state tool, e.g. WebPlotDigitizer). |

Double-extract a random 20% of studies by a second person and report agreement.
