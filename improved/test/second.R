# A second calculation of Figure 6 in R, from the raw made-up files, written without the Python scripts' logic.
# Rscript second.R <folder> <strict 0/1> <zero keep/drop>
a <- commandArgs(TRUE); setwd(a[1]); strict <- a[2] == "1"; zero <- a[3]
rd <- function(f) read.csv(f, colClasses = "character", comment.char = "", skip = 1, encoding = "UTF-8")
acc <- rd("accounts.csv"); t <- rd("turns.csv"); truth <- rd("truth.csv"); picked <- readLines("picked.txt")
ok <- acc$user_id[tolower(acc$plan) %in% c("free", "go", "plus", "pro") & acc$training_opt_in == "1" & acc$openai_staff == "0"]
t <- t[t$user_id %in% intersect(ok, picked), ]
z <- sub("Z$", "+0000", t$sent_at); z <- sub("([+-][0-9]{2}):([0-9]{2})$", "\\1\\2", z)
t$s <- as.numeric(as.POSIXct(strptime(z, "%Y-%m-%dT%H:%M:%S%z", tz = "UTC")))
t$pos <- NA
for (h in unique(t$thread_id)) { i <- which(t$thread_id == h); t$pos[i[order(t$s[i])]] <- seq_along(i) }
t$m <- format(as.POSIXct(t$s, origin = "1970-01-01", tz = "UTC"), "%Y-%m", tz = "UTC")
t$min <- as.numeric(truth$minutes[match(t$turn_id, truth$turn_id)])      # NA where the made-up answer failed
t <- t[!is.na(t$min), ]; if (zero == "drop") t <- t[t$min != 0, ]
lim <- c(30, 60, 240, 480); hit <- function(x, l) if (strict) x > l else x >= l
A <- NULL
for (m in c("2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05")) {
  d <- t[t$m == m, ]; u <- unique(d$user_id)
  A <- rbind(A, c(length(u), sapply(lim, function(l) 100 * length(unique(d$user_id[hit(d$min, l)])) / length(u))))
}
d <- t[t$m == "2026-05", ]; g <- ifelse(d$pos >= 5, 5, d$pos); B <- NULL
for (k in 1:5) B <- rbind(B, c(sum(g == k), sapply(lim, function(l) 100 * sum(hit(d$min, l) & g == k) / sum(g == k))))
options(digits = 17)
write.table(A, "r_a.txt", row.names = FALSE, col.names = FALSE); write.table(B, "r_b.txt", row.names = FALSE, col.names = FALSE)
p <- read.csv("problems.csv", comment.char = "#"); f <- rowMeans(p[, paste0("fastest_", 1:5)])
write.table(c(cor(log(f), log(p$minutes)), cor(p$rating, log(p$minutes))), "r_c.txt", row.names = FALSE, col.names = FALSE)
