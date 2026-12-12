CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
all: ds_cli ds_battle_cli ds_fusion_cli
ds_cli: ds_core.c ds_cli.c ds_core.h
	$(CC) $(CFLAGS) -o $@ ds_core.c ds_cli.c -lm
ds_battle_cli: ds_core.c ds_battle.c ds_battle_cli.c ds_core.h ds_battle.h
	$(CC) $(CFLAGS) -o $@ ds_core.c ds_battle.c ds_battle_cli.c -lm
test: all
	python3 test_core.py $(FOLDER)
	python3 test_battle.py $(FOLDER)
	python3 test_stages.py $(FOLDER)
	python3 test_heal.py $(FOLDER)
	python3 test_status.py $(FOLDER)
	python3 test_fusion.py $(FOLDER) $(TOOL) $(MAP)
ds_fusion_cli: ds_core.c ds_fusion.c ds_fusion_data.c ds_fusion_cli.c ds_core.h ds_fusion.h
	$(CC) $(CFLAGS) -o $@ ds_core.c ds_fusion.c ds_fusion_data.c ds_fusion_cli.c -lm
