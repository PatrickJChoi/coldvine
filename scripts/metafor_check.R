# Cross-check the Python results with metafor's multilevel model (effects nested in studies).
# install.packages(c("metafor", "clubSandwich"))
# Rscript scripts/metafor_check.R data/extraction_template.csv anthocyanins
library(metafor); library(clubSandwich)
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1]); d <- d[d$outcome == args[2], ]
d$sd_t <- ifelse(is.na(d$sd_t), d$se_t * sqrt(d$n_t), d$sd_t)
d$sd_c <- ifelse(is.na(d$sd_c), d$se_c * sqrt(d$n_c), d$sd_c)
d <- escalc("ROM", m1i = mean_t, sd1i = sd_t, n1i = n_t, m2i = mean_c, sd2i = sd_c, n2i = n_c, data = d)
d$es_id <- seq_len(nrow(d))
m0 <- rma.mv(yi, vi, random = ~ 1 | study_id / es_id, data = d, method = "REML")
print(m0); print(coef_test(m0, vcov = "CR2"))
m1 <- rma.mv(yi, vi, mods = ~ 0 + hydraulic_class, random = ~ 1 | study_id / es_id, data = d)
print(m1); print(Wald_test(m1, constraints = constrain_equal(1:nlevels(factor(d$hydraulic_class))), vcov = "CR2"))
