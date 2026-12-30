# 斐讯 K3 OpenWrt

官方 OpenWrt 最新稳定版，每月 1 日自动编译，新大版本发布后也自动跟上。只能刷 K3，不能刷 K3C。未经真机验证。

`main` 只出一套固件（`k3-main-*`），包含 HomeProxy（sing-box）、PassWall2（Xray）和 AdGuard Home。透明代理只开一套。

时区 `Asia/Tokyo`。LAN 保持官方 `192.168.1.1`。Wi-Fi 默认关，进 LuCI 再开。登录 `root`，无密码，先设密码。

升级：发布页下载 `k3-openwrt-*-squashfs.trx`，LuCI → 系统 → 备份/升级。不要用 Attended Sysupgrade，官方服务器没有这些包。

要用 AdGuard Home，先执行 `/etc/init.d/adguardhome start`，在 `:3000` 完成向导（DNS 端口填 5353）。若已启用 HomeProxy，先关闭它的 DNS 重定向并应用。执行 `series-adguard enable` 后，AdGuard 监听 53 并转给 dnsmasq:5053，两套代理的 DNS 重定向都保持关闭。`series-adguard disable` 恢复 dnsmasq:53。

新大版本编译失败时，在仓库变量里设 `OPENWRT_SERIES`（如 `v25.12`）暂时停在旧大版本，修好后删掉。

无线固件是华硕 RT-AC88U 的 BCM4366C0 `10.10.122.303`，不是梅林驱动。验收清单在 `docs/acceptance.md`。
