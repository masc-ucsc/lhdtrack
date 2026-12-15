# lhdtrack -- daily QoR regression for LiveHD.
#
# The cron entry point is `make run`. It is deliberately the only thing a
# scheduled job needs to know:
#
#     0 3 * * *  cd /path/to/lhdtrack && make run >> var/cron.log 2>&1
#
# Everything is scoped to this machine. `uname -n` is in every ledger row and
# names this machine's pages, because wall clock and peak RSS -- half of what
# lhdtrack measures -- do not travel between hosts.

ROOT    := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
HOST    := $(shell uname -n)
# data/   committed: the append-only per-machine ledgers, the only source of truth
# target/ generated: every page, re-derived from data/ on each run
# (comments go ABOVE the assignment -- a trailing one leaks whitespace into the value)
DATA    := $(ROOT)/data
TARGET  := $(ROOT)/target

# Prefer an installed `lhdtrack`; fall back to running from the source tree so a
# fresh checkout works with no install step.
LHDTRACK := $(shell command -v lhdtrack 2>/dev/null)
ifeq ($(LHDTRACK),)
LHDTRACK := PYTHONPATH=$(ROOT)/src python3 -m lhdtrack.cli
endif

# Liberty for `make toolchain-local`. ciel's layout by default; override on the
# command line if the PDK lives elsewhere.
TECH_DIR ?= $(HAGENT_TECH_DIR)
SKY130   ?= $(TECH_DIR)/sky130_fd_sc_hd__tt_025C_1v80.lib
# ASAP7 ships gzipped in lambdapdk; local_toolchain decompresses and merges all
# five cell families into the single complete Liberty required by ABC/LiveHD.
ASAP7    ?= $(HOME)/projs/lambdapdk/lambdapdk/asap7/libs/asap7sc7p5t_rvt/nldm/*RVT_TT*.lib.gz

RUN_ARGS ?=

.DEFAULT_GOAL := help
.PHONY: help run usyn rustsys bsyn xls abc-sn abc-sn-external check report placement placement-report show seed toolchain toolchain-local \
        cache clean-cache clean-work clean distclean lint

help: ## Show this help
	@echo "lhdtrack -- $(HOST)"
	@echo
	@grep -hE '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'
	@echo
	@echo "  cron:  0 3 * * *  cd $(ROOT) && make run >> var/cron.log 2>&1"

## ---------------------------------------------------------------- daily ----

# A failing test must still leave a readable report and a non-zero exit: cron
# needs the signal, and whoever reads the mail needs the page. So the status is
# captured, the paths are printed either way, and the status is re-raised last.
# The lint is ADVISORY here. A corpus problem -- a test missing a testbench, a
# stale manifest -- is worth printing, but it must not stop the regression: the
# other 170 tests still have numbers to produce, and a nightly that refuses to
# run because one test is malformed reports nothing at all.
run: ## THE CRON TARGET: lint the corpus, run the regression, render this machine's pages
	-@$(LHDTRACK) check
	@rc=0; $(LHDTRACK) run $(RUN_ARGS) || rc=$$?; \
	 echo; \
	 echo "synth:   $(TARGET)/results-syn-$(HOST).html"; \
	 echo "sim:     $(TARGET)/results-sim-$(HOST).html"; \
	 echo "lec:     $(TARGET)/results-lec-$(HOST).html"; \
	 echo "history: $(TARGET)/timeseries-$(HOST).html"; \
	 if [ $$rc -ne 0 ]; then echo "STATUS:  $$rc (a test failed -- see the report's failures section)"; fi; \
	 exit $$rc

usyn: ## Compare native USYN against ABC on ASAP7, including exact-netlist LEC
	@python3 $(ROOT)/tools/run_verilog_eval.py --tech asap7 --satopt-profiles disabled $(RUN_ARGS)

rustsys: ## Four-way ASAP7 synthesis comparison (yosys+abc, LiveHD abc/usyn, RustSys) into results-syn-rustsys-<host>.html
	@python3 $(ROOT)/tools/stage_rustsys.py --no-build
	@LHDTRACK_EXTRA_FLOWS=syn_rustsys,syn_lhd_verilog_usyn $(LHDTRACK) run --tech asap7 \
	  --flow syn_yosys_abc --flow syn_lhd_verilog --flow syn_lhd_verilog_usyn --flow syn_rustsys \
	  --refresh syn_yosys_abc --no-report $(RUN_ARGS)
	@PYTHONPATH=$(ROOT)/src python3 -m lhdtrack.report.rustsys --root $(ROOT) --host $(HOST)

# The LiveHD mapper comparison legs (flows/lib/lhd_compare.py): six configurations x two timing profiles,
# exact-netlist LEC of the usyn/bsyn legs, and the yosys+abc baseline, on ASAP7 and Sky130.
LHDCMP_FLOWS := $(foreach p,phys ideal,$(foreach c,abc usyn usyn_bsyn bsyn usyn_bsyn_nopeep bsyn_clean,syn_lhdcmp_$(c)_$(p)))
LHDCMP_LEC   := $(foreach p,phys ideal,$(foreach c,usyn usyn_bsyn bsyn,lec_lhdcmp_$(c)_$(p)))
BSYN_TECHS   ?= asap7 sky130
lhdcmp_empty :=
lhdcmp_comma := ,
bsyn: ## LiveHD mappers (abc, usyn, usyn+bsyn, bsyn + diagnostics) vs yosys+abc, with LEC, into results-syn-bsyn-<host>.html
	@for tech in $(BSYN_TECHS); do \
	  LHDTRACK_EXTRA_FLOWS=$(subst $(lhdcmp_empty) $(lhdcmp_empty),$(lhdcmp_comma),$(LHDCMP_FLOWS) $(LHDCMP_LEC)) $(LHDTRACK) run --tech $$tech \
	    --flow syn_yosys_abc $(addprefix --flow ,$(LHDCMP_FLOWS) $(LHDCMP_LEC)) --keep-work --no-report $(RUN_ARGS) || true; \
	done
	@PYTHONPATH=$(ROOT)/src python3 -m lhdtrack.report.bsyn --root $(ROOT) --host $(HOST)

# XLS designs (tools/import_xls.py, tests/xls_*): xlsynth's own gates vs yosys+abc and the
# ideal-wire LiveHD legs on xlsynth's generated RTL, with LEC, into results-syn-xls-<host>.html.
XLS_FLOWS := syn_xlsynth lec_xlsynth syn_yosys_abc $(foreach c,abc usyn usyn_bsyn bsyn,syn_lhdcmp_$(c)_ideal) \
             $(foreach c,usyn usyn_bsyn bsyn,lec_lhdcmp_$(c)_ideal)
XLS_TESTS = $(notdir $(filter-out %.tmp,$(wildcard $(ROOT)/tests/xls_*)))
xls: ## XLS DSLX designs: xlsynth vs yosys+abc and LiveHD (asap7, sky130) into results-syn-xls-<host>.html
	@for tech in $(BSYN_TECHS); do \
	  LHDTRACK_EXTRA_FLOWS=$(subst $(lhdcmp_empty) $(lhdcmp_empty),$(lhdcmp_comma),$(filter syn_lhdcmp_% lec_lhdcmp_%,$(XLS_FLOWS))) $(LHDTRACK) run --tech $$tech \
	    $(addprefix --test ,$(XLS_TESTS)) $(addprefix --flow ,$(XLS_FLOWS)) --keep-work --no-report $(RUN_ARGS) || true; \
	done
	@PYTHONPATH=$(ROOT)/src python3 -m lhdtrack.report.xls --root $(ROOT) --host $(HOST)

abc-sn: ## Compare the slang/SN frontend with the shared LiveHD ABC backend on ASAP7
	@python3 $(ROOT)/tools/run_abc_sn.py $(RUN_ARGS)

abc-sn-external: ## Snapshot external RTL and compare LHD ABC against ABC/SN on ASAP7
	@python3 $(ROOT)/tools/run_external_abc_sn.py $(RUN_ARGS)

check: ## Lint the corpus (every test has both languages, a testbench, an SDC, a licence)
	@$(LHDTRACK) check

report: ## Re-render target/ from data/ without re-measuring
	@$(LHDTRACK) report

placement: ## Run a few ASAP7 corpus cases through synthesis/pre-CTS with perf stat
	@python3 $(ROOT)/tools/run_placement.py $(RUN_ARGS)

placement-report: ## Render this host's retained synthesis/pre-CTS corpus run
	@PYTHONPATH=$(ROOT)/src python3 -m lhdtrack.report.prects --root $(ROOT) --host $(HOST)

show: ## Print this machine's last run in the terminal
	@$(LHDTRACK) show

## ------------------------------------------------------------- toolchain ----

toolchain: ## Build every tool from its pin and stage it (the hermetic path)
	bazel run //:sync-toolchain

toolchain-local: ## Stage tools already on this machine (fast, NOT pinned -- rows are marked "local")
	@python3 $(ROOT)/tools/local_toolchain.py \
	  --liberty "sky130=$(SKY130)" --liberty "asap7=$(ASAP7)"

## ------------------------------------------------------------------ corpus --

seed: ## Generate the harness, driver pair and SDC for every test (or TEST=<name>)
	@$(LHDTRACK) import seed $(TEST)

## ------------------------------------------------------------------ upkeep --

cache: ## Show what the baseline cache is holding
	@$(LHDTRACK) cache

clean-cache: ## Drop cached baselines, forcing yosys and verilator to re-measure
	@$(LHDTRACK) cache --clear all

clean-work: ## Drop scratch workdirs (netlists, vobj trees); keeps the cache and the ledger
	rm -rf $(ROOT)/var/work

clean: clean-work ## Remove scratch state, generated pages and __pycache__
	rm -rf $(TARGET)
	find $(ROOT) -name __pycache__ -type d -prune -exec rm -rf {} +

distclean: clean ## Also drop the toolchain and the cache. data/ IS NEVER TOUCHED.
	rm -rf $(ROOT)/var/toolchain $(ROOT)/var/cache

lint: ## Compile-check every Python file
	@python3 -m compileall -q $(ROOT)/src $(ROOT)/tools $(ROOT)/flows && echo "ok"
