# Sourced by the scripts that use apt. A fresh box runs other apt jobs during startup (the
# template's Wiz Sensor install, unattended-upgrades). `apt-get update` takes the lists lock
# and ignores DPkg::Lock::Timeout for it, so it fails at once if one of them holds it. Wait
# them out, then retry, since one can start between our check and our call.

apt_wait() {
  local i
  for i in $(seq 1 120); do
    # Ask who holds the locks: matching process names would also catch the idle
    # unattended-upgrade-shutdown daemon, which runs for the box's whole life.
    sudo -n fuser /var/lib/dpkg/lock-frontend /var/lib/dpkg/lock /var/lib/apt/lists/lock >/dev/null 2>&1 || return 0
    sleep 5
  done
  echo "coder-dotfiles: another apt job is still running after 10 minutes; trying anyway"
}

# apt_update: wait for other apt jobs, then `apt-get update` with up to 5 tries.
apt_update() {
  local i
  for i in 1 2 3 4 5; do
    apt_wait
    sudo -n apt-get -qq -o DPkg::Lock::Timeout=600 update && return 0
    sleep 10
  done
  return 1
}
