# 斐讯 K3 OpenWrt

官方 OpenWrt 最新稳定版，每月 1 日自动编译，新大版本发布后也自动跟上。只能刷 K3，不能刷 K3C。未经真机验证。

| 分支 | 里面有什么 |
|---|---|
| `main` | HomeProxy（sing-box） |
| `passwall2` | PassWall2（Xray）+ AdGuard Home |

时区 `Asia/Tokyo`。LAN 保持官方 `192.168.1.1`。Wi-Fi 默认关，进 LuCI 再开。登录 `root`，无密码，先设密码。

升级：发布页下载 `k3-openwrt-*-squashfs.trx`，LuCI → 系统 → 备份/升级。不要用 Attended Sysupgrade，官方服务器没有这些包。

`passwall2` 镜像的 AdGuard 先在 `:3000` 完成向导（DNS 端口填 5353），再执行 `series-adguard enable`。

新大版本编译失败时，在仓库变量里设 `OPENWRT_SERIES`（如 `v25.12`）暂时停在旧大版本，修好后删掉。

无线固件是华硕 RT-AC88U 的 BCM4366C0 `10.10.122.303`，不是梅林驱动。验收清单在 `docs/acceptance.md`。
