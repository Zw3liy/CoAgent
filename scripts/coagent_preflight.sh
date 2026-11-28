#!/usr/bin/env bash
# TOS CoAgent preflight — strictly read-only.
# No packages are installed; no services, files, firewall rules or disks are changed.
set +e
export LC_ALL=C

section() {
  printf '\n============================================================\n'
  printf '%s\n' "$1"
  printf '============================================================\n'
}

section "IDENTITY AND OPERATING SYSTEM"
date -Is
hostnamectl --static 2>/dev/null || hostname
uname -a
cat /etc/os-release 2>/dev/null
printf '\nCurrent user: '; id

section "CPU AND MEMORY"
if command -v lscpu >/dev/null 2>&1; then
  lscpu | grep -E '^(Architecture|CPU\(s\)|Model name|Socket\(s\)|Core\(s\) per socket|Thread\(s\) per core):'
else
  grep -m1 'model name' /proc/cpuinfo
fi
free -h 2>&1
printf '\nMemory detail:\n'
grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo 2>/dev/null
printf '\nSwap devices:\n'
swapon --show 2>&1

section "GPU AVAILABILITY"
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi 2>&1
else
  echo "No NVIDIA management utility found."
  if command -v lspci >/dev/null 2>&1; then
    lspci 2>/dev/null | grep -Ei 'VGA|3D|Display' || true
  fi
fi

section "FILESYSTEM CAPACITY"
df -hT / /srv/tos-data /srv/backups 2>&1
printf '\nMount sources:\n'
findmnt -T / -o SOURCE,TARGET,FSTYPE 2>&1
findmnt -T /srv/tos-data -o SOURCE,TARGET,FSTYPE 2>&1
findmnt -T /srv/backups -o SOURCE,TARGET,FSTYPE 2>&1

section "BLOCK DEVICE LAYOUT"
lsblk -e7 -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS,PKNAME 2>&1

section "STORAGE HEALTH — READ ONLY"
if command -v smartctl >/dev/null 2>&1; then
  if [[ "$EUID" -eq 0 ]]; then
    while read -r device type; do
      [[ "$type" == "disk" ]] || continue
      printf '\n--- /dev/%s ---\n' "$device"
      smartctl -H -A "/dev/$device" 2>&1 | grep -Ei 'SMART overall|SMART Health|Reallocated|Pending|Offline_Uncorrectable|Media_Wearout|Percentage Used|Temperature|Serial Number' || true
    done < <(lsblk -dn -o NAME,TYPE)
  else
    echo "smartctl exists, but this script is not running as root; SMART details not queried."
    echo "Re-run with sudo only if you want read-only SMART details included."
  fi
else
  echo "smartctl is not installed; no package installation was attempted."
fi

section "PYTHON RUNTIME"
command -v python3 2>&1
python3 --version 2>&1
python3 - <<'PY'
import sqlite3, sys, tomllib, platform
print("Python:", sys.version.split()[0])
print("SQLite:", sqlite3.sqlite_version)
print("TOML parser: available")
print("Architecture:", platform.machine())
PY

section "OLLAMA RUNTIME"
if command -v ollama >/dev/null 2>&1; then
  command -v ollama
  ollama --version 2>&1
else
  echo "Ollama CLI not installed."
fi
if command -v systemctl >/dev/null 2>&1; then
  systemctl is-active ollama 2>&1
  systemctl is-enabled ollama 2>&1
fi
printf '\nPort 11434 listener:\n'
ss -lntp 2>/dev/null | grep ':11434' || echo "No TCP listener detected on port 11434."
if command -v ollama >/dev/null 2>&1; then
  printf '\nLocally installed models:\n'
  ollama list 2>&1
fi

section "PREFLIGHT COMPLETE"
echo "READ-ONLY: no installation, model download, service change, disk write or firewall change performed."
