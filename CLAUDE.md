# satellite_monitor

Telegram alerts for WorldView/Legion passes over the Thailand AOI. Usage and design: `README_SAT_MON.md`. Deployment target is a Linux host under `/home/cnx/satellite_monitor/`.

- Test: `.venv/bin/python -m unittest discover -s tests -t .`
- `.env` holds secrets and is gitignored. Never commit it.
- `standalone_monitor.py` is the program; `satellite_monitor_automator.py` only forwards to it.

## Open items

- Shell scripts hardcode `/home/cnx/satellite_monitor/`.
- The boot/Ollama scripts (`final_boot_config.sh`, `setup_system_boot.sh`, `setup_ollama_startup.sh`, `create_systemd_service.sh`, `setup_satellite_monitor.sh`) overlap and have not been run or reviewed beyond the cron fix.
- `simple_monitor.sh` is an unused experiment that does not detect passes.
