.DEFAULT_GOAL := production

R3_DIR := hardware/r3

.PHONY: all production r3 r3-gerbers r3-bom r3-cpl r3-ipc \
	r3-netlist r3-schematic r3-pcb r3-pcb-regen-silk \
	sync r3-sync r3-sync-diff r3-sync-pcb r3-rebuild \
	r3-erc r3-drc r3-silk r3-check check \
	r3-images images r3-renders renders r3-clean clean help

all: production

production r3:
	$(MAKE) -C $(R3_DIR) production

r3-gerbers:
	$(MAKE) -C $(R3_DIR) gerbers

r3-bom:
	$(MAKE) -C $(R3_DIR) bom

r3-cpl:
	$(MAKE) -C $(R3_DIR) cpl

r3-ipc:
	$(MAKE) -C $(R3_DIR) ipc

r3-netlist:
	$(MAKE) -C $(R3_DIR) netlist

r3-schematic:
	$(MAKE) -C $(R3_DIR) schematic

r3-pcb:
	$(MAKE) -C $(R3_DIR) pcb

r3-pcb-regen-silk:
	$(MAKE) -C $(R3_DIR) pcb-regen-silk

sync r3-sync:
	$(MAKE) -C $(R3_DIR) sync

r3-sync-diff:
	$(MAKE) -C $(R3_DIR) sync-diff

r3-sync-pcb:
	$(MAKE) -C $(R3_DIR) sync-pcb

r3-rebuild:
	$(MAKE) -C $(R3_DIR) rebuild

r3-erc:
	$(MAKE) -C $(R3_DIR) erc

r3-drc:
	$(MAKE) -C $(R3_DIR) drc

r3-silk:
	$(MAKE) -C $(R3_DIR) silk

r3-check check:
	$(MAKE) -C $(R3_DIR) check

r3-images images:
	$(MAKE) -C $(R3_DIR) images

r3-renders renders:
	$(MAKE) -C $(R3_DIR) renders

r3-clean clean:
	$(MAKE) -C $(R3_DIR) clean

help:
	@echo "MicroPetal Root Makefile:"
	@echo "  make [production|all|r3]  Build Rev R3 JLCPCB production files in $(R3_DIR)/production/"
	@echo "  make r3-gerbers           Export Rev R3 Gerbers + Excellon drills zip"
	@echo "  make r3-bom               Generate Rev R3 JLCPCB BOM CSV"
	@echo "  make r3-cpl               Generate Rev R3 JLCPCB CPL CSV with rotation & BOM checks"
	@echo "  make r3-ipc               Generate Rev R3 IPC-D-356 netlist"
	@echo "  make check [r3-check]     Run Rev R3 ERC, DRC (--schematic-parity), and silkscreen checks"
	@echo "  make images [r3-images]   Refresh Rev R3 README top/bottom board renders in $(R3_DIR)/images/"
	@echo "  make renders [r3-renders] Refresh $(R3_DIR)/images/, copy PNGs to analysis/, and export schematic PDF"
	@echo "  make r3-pcb               Regenerate Rev R3 routed PCB from netlist + silk_layout.json and refresh images"
	@echo "  make r3-pcb-regen-silk    Regenerate Rev R3 PCB, rebuild silk_layout.json procedurally, and refresh images"
	@echo "  make sync [r3-sync]       Sync KiCad PCB footprint positions, QR box & silkscreen into Python/JSON"
	@echo "  make r3-sync-diff         Preview sync diffs without modifying files"
	@echo "  make r3-sync-pcb          Sync PCB positions/silkscreen then re-route and regenerate PCB"
	@echo "  make r3-rebuild           Regenerate SKiDL netlist, PCB, README images, and production files"
	@echo "  make clean [r3-clean]     Remove $(R3_DIR)/production/ outputs"
