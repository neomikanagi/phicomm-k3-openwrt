"""Offline contract checks. No network requests and no router writes."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]


class RepositoryTests(unittest.TestCase):
    def test_follows_the_stable_line_instead_of_a_pin(self):
        lib = (ROOT / "scripts/series-lib.sh").read_text()
        prepare = (ROOT / "scripts/prepare.sh").read_text()
        self.assertIn("SERIES_LINE='v25.12.'", lib)
        self.assertIn("series_latest_tag", prepare)
        self.assertNotIn("sources.lock.json", prepare)
        self.assertFalse((ROOT / "sources.lock.json").exists())
        proxy = (ROOT / "config/proxy").read_text().strip()
        self.assertIn(proxy, ("homeproxy", "passwall2"))
        self.assertRegex((ROOT / "config/wifi-firmware.sha256").read_text().strip(), r"^[a-f0-9]{64}$")

    def test_required_config_and_negative_cases(self):
        config = (ROOT / "config/k3.config").read_text()
        proxy = (ROOT / "config/proxy").read_text().strip()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config"
            def check(text):
                path.write_text(text)
                return subprocess.run(["bash", str(ROOT / "scripts/validate-config.sh"), str(path)],
                                      capture_output=True).returncode
            self.assertEqual(check(config), 0)
            self.assertNotEqual(check(config.replace("CONFIG_PACKAGE_kmod-usb-net-ipheth=y", "")), 0)
            self.assertNotEqual(check(config + "CONFIG_PACKAGE_dnsmasq=y\n"), 0)
            self.assertNotEqual(check(config + "CONFIG_PACKAGE_ttyd=y\n"), 0)
            self.assertNotEqual(check(config + "CONFIG_TARGET_bcm53xx_generic_DEVICE_asus_rt-ac88u=y\n"), 0)
            if proxy == "homeproxy":
                self.assertIn("CONFIG_PACKAGE_luci-app-homeproxy=y\n", config)
                self.assertIn("CONFIG_PACKAGE_sing-box=y\n", config)
                self.assertNotIn("CONFIG_PACKAGE_adguardhome=y\n", config)
                self.assertNotEqual(check(config + "CONFIG_PACKAGE_luci-app-passwall2=y\n"), 0)
            else:
                self.assertIn("CONFIG_PACKAGE_luci-app-passwall2=y\n", config)
                self.assertIn("CONFIG_PACKAGE_adguardhome=y\n", config)
                self.assertIn("CONFIG_PACKAGE_xray-core=y\n", config)
                self.assertNotIn("CONFIG_PACKAGE_sing-box=y\n", config)
                self.assertNotEqual(check(config + "CONFIG_PACKAGE_luci-app-homeproxy=y\n"), 0)

    def test_usb_uplink_drivers_are_selected(self):
        config = (ROOT / "config/k3.config").read_text()
        for package in (
            "usb-modeswitch", "kmod-usb-net-rndis", "kmod-usb-net-cdc-ether", "kmod-usb-net-cdc-ncm",
            "kmod-usb-net-huawei-cdc-ncm", "kmod-usb-net-qmi-wwan", "kmod-usb-net-cdc-mbim",
            "kmod-usb-serial-option", "kmod-usb-serial-wwan", "kmod-usb-acm",
            "uqmi", "umbim", "comgt", "comgt-ncm",
            "luci-proto-3g", "luci-proto-qmi", "luci-proto-mbim", "luci-proto-ncm",
            "kmod-usb-net-ipheth", "usbmuxd",
        ):
            self.assertIn(f"CONFIG_PACKAGE_{package}=y\n", config)

    def test_only_the_replacement_wifi_firmware_is_built(self):
        collect = (ROOT / "scripts/collect.sh").read_text()
        self.assertIn("wifi-firmware.sha256", collect)
        self.assertIn("sha256sum -c -", collect)

    def test_firmware_package_really_points_at_the_pinned_blob(self):
        stock = (
            "define Package/brcmfmac-firmware-4366c0-pcie/install\n"
            "\t$(INSTALL_DIR) $(1)/lib/firmware/brcm\n"
            "\t$(INSTALL_DATA) \\\n"
            "\t\t$(PKG_BUILD_DIR)/brcm/brcmfmac4366c-pcie.bin \\\n"
            "\t\t$(1)/lib/firmware/brcm/\n"
            "endef\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broadcom.mk"
            def patch(text):
                path.write_text(text)
                return subprocess.run(["bash", str(ROOT / "scripts/patch-wifi-firmware.sh"), str(path)],
                                      capture_output=True).returncode
            self.assertEqual(patch(stock), 0)
            patched = path.read_text()
            self.assertIn("$(TOPDIR)/k3-vendor-firmware/brcmfmac4366c-pcie.bin \\\n", patched)
            self.assertNotIn("$(PKG_BUILD_DIR)/brcm/brcmfmac4366c-pcie.bin", patched)
            self.assertEqual(patched.replace("$(TOPDIR)/k3-vendor-firmware/", "$(PKG_BUILD_DIR)/brcm/"), stock)
            self.assertNotEqual(patch("no firmware line here\n"), 0)
            self.assertNotEqual(patch(stock + stock), 0)

    def test_workflow_releases_without_a_paid_runner(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/build.yml").read_text())
        text = (ROOT / ".github/workflows/build.yml").read_text()
        self.assertEqual(workflow["permissions"], {"contents": "write"})
        self.assertEqual(workflow["jobs"]["build"]["needs"], "test")
        self.assertIn('cron: "0 2 1 * *"', text)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("25.12.6", text)
        for job in workflow["jobs"].values():
            self.assertEqual(job["runs-on"], "ubuntu-24.04")
            for step in job["steps"]:
                if "uses" in step:
                    self.assertRegex(step["uses"], r"@[a-f0-9]{40}$")

    def test_feeds_follow_the_release_instead_of_a_go_pin(self):
        prepare = (ROOT / "scripts/prepare.sh").read_text()
        self.assertIn("./scripts/feeds update -a", prepare)
        self.assertIn("./scripts/feeds install -a", prepare)
        self.assertNotIn("K3_GO_VERSION", prepare)
        self.assertIn("CONFIG_LUCI_LANG_zh_Hans=y", (ROOT / "config/k3.config").read_text())

    def test_firstboot_leaves_wifi_to_official_defaults(self):
        firstboot = (ROOT / "files/etc/uci-defaults/99-k3").read_text()
        self.assertIn("zonename='Asia/Tokyo'", firstboot)
        self.assertIn("timezone='JST-9'", firstboot)
        self.assertIn("ntp.nict.jp", firstboot)
        self.assertIn("162.159.200.123", firstboot)
        self.assertIn("cachesize='10000'", firstboot)
        self.assertNotIn("wifi config", firstboot)
        self.assertNotIn("uci set wireless", firstboot)
        self.assertIn("adguardhome.config.memlimit='104857600'", firstboot)
        self.assertNotIn("adguardhome.config.memlimit='100'", firstboot)
        proxy = (ROOT / "config/proxy").read_text().strip()
        if proxy == "passwall2":
            self.assertIn("global[0].enabled='0'", firstboot)
        else:
            self.assertIn("homeproxy.config.enabled='0'", firstboot)

    def test_firstboot_does_not_reset_retained_user_configuration(self):
        script = (ROOT / "files/etc/uci-defaults/99-k3").read_text()
        self.assertIn('k3.settings.initialized)" = 1 ] && exit 0', script)
        self.assertIn("uci set k3.settings.initialized='1'", script)
        self.assertLess(script.index("&& exit 0"), script.index("hostname='K3-OpenWrt'"))

    def test_untested_label_and_checksum(self):
        script = (ROOT / "scripts/collect.sh").read_text()
        self.assertIn("HARDWARE UNTESTED", script)
        self.assertIn("sha256sum -- * > SHA256SUMS", script)
        self.assertIn("48445230", script)
        self.assertIn(".series-openwrt", script)


if __name__ == "__main__":
    unittest.main()
