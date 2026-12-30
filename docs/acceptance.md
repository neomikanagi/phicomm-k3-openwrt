# K3 真机验收

未在真机验证。每项记下结果和固件 SHA-256。`k3-check` 的输出发出去之前先删掉 IP 和 MAC。

| 项目 | 通过标准 |
|---|---|
| 刷入 | 备份 NVRAM 和分区后刷入，有线能进 LuCI |
| 端口 | 3 个 LAN 口和 WAN 逐个通，WAN 能拿到地址 |
| 双频 | 2.4G 和 5G 能开、能连，重启后仍正常；`dmesg` 显示固件 `10.10.122.303` |
| 长稳 | 72 小时无无线崩溃、OOM、意外重启 |
| SIM / 手机共享 | 手头的棒子、安卓 USB 共享、iPhone 热点能上网，重插后恢复 |
| 代理 | HomeProxy、PassWall2 分别单独启用，测试直连、代理 TCP/UDP、节点失效、停用后恢复 |
| AdGuard | 两种代理分别配合 `series-adguard enable`，客户端重新获取 IP 仍能解析、命中过滤规则，disable 后恢复 |
