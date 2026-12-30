"""Exercise collection with synthetic rootfs/TRX fixtures, NOT a real firmware test."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = re.findall(r'^CONFIG_PACKAGE_([^_=]+)=y$', (ROOT / 'config/k3.config').read_text(), re.M)


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.build = self.base / 'build'
        self.target = self.build / 'bin/targets/bcm53xx/generic'
        self.target.mkdir(parents=True)
        self.out = self.base / 'output'
        self.version = '25.12.6'
        (self.build / '.series-openwrt').write_text(f'v{self.version} abcdef\n')
        for repo in (self.build, self.build / 'feeds/packages'):
            repo.mkdir(parents=True, exist_ok=True)
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c',
                            'user.email=test@invalid.example', 'commit', '-q',
                            '--allow-empty', '-m', 'fixture'], check=True)
        self.image_name = 'openwrt-bcm53xx-generic-phicomm_k3-squashfs.trx'
        (self.target / self.image_name).write_bytes(b'HDR0' + b'fixture' * 20)
        self.metadata = {
            'version_number': self.version,
            'profiles': {'phicomm_k3': {'supported_devices': ['phicomm,k3'], 'images': [{
                'filesystem': 'squashfs', 'type': 'trx', 'name': self.image_name
            }]}}
        }
        self.save_metadata()
        self.manifest = self.target / 'openwrt-bcm53xx-generic.manifest'
        self.manifest.write_text(''.join(p + ' - 1\n' for p in PACKAGES))
        rootfs = self.build / 'build_dir/target-arm_cortex-a9_musl_eabi/root-bcm53xx'
        relatives = [
            'usr/sbin/k3-check', 'usr/sbin/usbmuxd', 'etc/uci-defaults/99-k3',
            'etc/k3-sources.json', 'lib/firmware/brcm/brcmfmac4366c-pcie.bin',
            'usr/bin/AdGuardHome', 'usr/bin/xray', 'usr/sbin/series-adguard',
            'usr/share/openwrt-series/adguard-config.lua', 'usr/bin/sing-box',
            'etc/config/homeproxy', 'usr/share/passwall2/0_default_config',
        ]
        self.rootfs = rootfs
        for relative in relatives:
            path = rootfs / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')
        self.blob = rootfs / 'lib/firmware/brcm/brcmfmac4366c-pcie.bin'
        (self.build / '.config').write_text('fixture\n')
        (self.build / 'feeds.conf').write_text('fixture\n')
        sources = self.build / 'files/etc'
        sources.mkdir(parents=True)
        (sources / 'k3-sources.json').write_text('{}\n')
        self.repo = self.base / 'repo'
        (self.repo / 'scripts').mkdir(parents=True)
        (self.repo / 'config').mkdir()
        (self.repo / 'docs').mkdir()
        for relative in ('scripts/collect.sh', 'config/k3.config',
                         'config/wifi-firmware.sha256', 'README.md', 'docs/acceptance.md'):
            (self.repo / relative).write_bytes((ROOT / relative).read_bytes())
        digest = hashlib.sha256(b'fixture').hexdigest() + '\n'
        (self.repo / 'config/wifi-firmware.sha256').write_text(digest)

    def save_metadata(self):
        import json
        (self.target / 'profiles.json').write_text(json.dumps(self.metadata))

    def collect(self):
        return subprocess.run(['bash', str(self.repo / 'scripts/collect.sh'), str(self.build),
                               str(self.out)], capture_output=True, text=True)

    def test_source_filename_and_repeatable_checksums(self):
        for _ in range(2):
            result = self.collect()
            self.assertEqual(result.returncode, 0, result.stderr)
            subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=self.out,
                           check=True, capture_output=True)
        self.assertTrue((self.out / f'k3-openwrt-{self.version}-squashfs.trx').exists())
        self.assertIn('HARDWARE UNTESTED', (self.out / 'STATUS.txt').read_text())

    def test_wrong_board_is_not_collected(self):
        self.metadata['profiles']['phicomm_k3']['supported_devices'] = ['phicomm,k3c']
        self.save_metadata()
        self.assertNotEqual(self.collect().returncode, 0)

    def test_missing_required_package_is_not_collected(self):
        self.manifest.write_text('xray-core - 1\n')
        self.assertNotEqual(self.collect().returncode, 0)

    def test_each_proxy_and_dns_binary_is_required(self):
        for binary in ('sing-box', 'xray', 'AdGuardHome'):
            with self.subTest(binary=binary):
                path = self.rootfs / 'usr/bin' / binary
                path.unlink()
                self.assertNotEqual(self.collect().returncode, 0)
                path.write_text('fixture')

    def test_stock_wifi_firmware_is_not_collected(self):
        self.blob.write_text('stock linux-firmware blob')
        self.assertNotEqual(self.collect().returncode, 0)


if __name__ == '__main__':
    unittest.main()
