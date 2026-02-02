# Makefile

CFG ?= configs/pipeline.yaml
CORES ?= 4

.PHONY: run watch dry clean

run:
	snakemake --cores $(CORES) --configfile $(CFG)

watch:
	snakemake --cores $(CORES) --configfile $(CFG) --watch

dry:
	snakemake -n --cores $(CORES) --configfile $(CFG)

clean:
	rm -rf runs
	rm -f latex/.artifacts.manifest
