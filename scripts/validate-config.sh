#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
CONFIG=${1:?Usage: validate-config.sh .config}
PROXY=$(tr -d '[:space:]' < "$ROOT/config/proxy")

while IFS= read -r line; do
    grep -qxF "$line" "$CONFIG" || { echo "Missing required symbol: $line" >&2; exit 1; }
done < <(grep -E '^CONFIG_.*=y$' "$ROOT/config/k3.config")

for symbol in PACKAGE_dnsmasq PACKAGE_ttyd PACKAGE_luci-app-attendedsysupgrade; do
    if grep -qxF "CONFIG_${symbol}=y" "$CONFIG"; then
        echo "Conflicting/unwanted symbol: $symbol" >&2
        exit 1
    fi
done
case $PROXY in
    passwall2)
        for symbol in PACKAGE_luci-app-homeproxy PACKAGE_sing-box \
            PACKAGE_luci-app-passwall2_Iptables_Transparent_Proxy; do
            if grep -qxF "CONFIG_${symbol}=y" "$CONFIG"; then
                echo "Conflicting/unwanted symbol: $symbol" >&2
                exit 1
            fi
        done
        ;;
    homeproxy)
        for symbol in PACKAGE_luci-app-passwall2 PACKAGE_xray-core PACKAGE_adguardhome; do
            if grep -qxF "CONFIG_${symbol}=y" "$CONFIG"; then
                echo "Conflicting/unwanted symbol: $symbol" >&2
                exit 1
            fi
        done
        ;;
    *) echo "config/proxy must be passwall2 or homeproxy" >&2; exit 1 ;;
esac
[[ $(grep -cE '^CONFIG_TARGET_bcm53xx_generic_DEVICE_.*=y$' "$CONFIG") = 1 ]]
echo 'K3 configuration validated'
