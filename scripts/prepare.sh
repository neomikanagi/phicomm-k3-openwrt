#!/usr/bin/env bash
# Clone the newest official OpenWrt release and apply this device's config.
# Usage: prepare.sh /absolute/build/directory
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BUILD=${1:?Usage: prepare.sh /absolute/build/directory}
[[ $BUILD = /* ]] || { echo "Build directory must be absolute" >&2; exit 1; }
# shellcheck source-path=SCRIPTDIR source=series-lib.sh
. "$ROOT/scripts/series-lib.sh"

PROXY=$(tr -d '[:space:]' < "$ROOT/config/proxy")
case $PROXY in
    passwall2) ;;
    homeproxy) ;;
    *) echo "config/proxy must be passwall2 or homeproxy" >&2; exit 1 ;;
esac

TAG=$(series_latest_tag https://github.com/openwrt/openwrt.git "$SERIES_LINE")
[[ -n $TAG ]] || { echo "No official ${SERIES_LINE:-stable} tag" >&2; exit 1; }
COMMIT=$(series_clone https://github.com/openwrt/openwrt.git "$TAG" "$BUILD")
printf '%s %s\n' "$TAG" "$COMMIT" > "$BUILD/.series-openwrt"
echo "OpenWrt $TAG $COMMIT"

if [[ $PROXY == passwall2 ]]; then
    "$ROOT/scripts/passwall2-feeds.sh" "$BUILD"
fi

SHA=$(tr -d '[:space:]' < "$ROOT/config/wifi-firmware.sha256")
blob_dir=$BUILD/k3-vendor-firmware
mkdir -p "$blob_dir"
curl --fail --location --retry 4 --proto '=https' --tlsv1.2 \
    -o "$blob_dir/brcmfmac4366c-pcie.bin" \
    https://raw.githubusercontent.com/xiangfeidexiaohuo/Phicomm-K3_Wireless-Firmware/bc9a70326996cc80bee5e09d5e48108c92095acf/brcmfmac4366c-pcie.bin_ac88_3
printf '%s  %s\n' "$SHA" "$blob_dir/brcmfmac4366c-pcie.bin" | sha256sum -c -

mkdir -p "$BUILD/files"
cp -a "$ROOT/files/." "$BUILD/files/"
chmod +x "$BUILD/files/etc/uci-defaults/"* "$BUILD/files/usr/sbin/"*
cat > "$BUILD/files/etc/k3-sources.json" <<EOF
{
  "openwrt_tag": "$TAG",
  "openwrt_commit": "$COMMIT",
  "proxy": "$PROXY",
  "wifi_firmware_sha256": "$SHA"
}
EOF

(
    cd "$BUILD"
    ./scripts/feeds update -a
    ./scripts/feeds install -a
    if [[ $PROXY == homeproxy ]]; then
        series_add_homeproxy "$BUILD"
    else
        series_passwall_newest_go "$BUILD"
    fi
    # Only now: feeds rewrite an existing .config and drop symbols of feed
    # packages that are not installed yet (all of LuCI, sing-box, PassWall2).
    cp "$ROOT/config/k3.config" .config
    "$ROOT/scripts/patch-wifi-firmware.sh" package/firmware/linux-firmware/broadcom.mk
    make defconfig
    "$ROOT/scripts/validate-config.sh" .config
)
echo "Prepared $BUILD ($PROXY, $TAG)"
