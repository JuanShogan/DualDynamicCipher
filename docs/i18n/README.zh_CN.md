# DualDynamicCipher 3.1

[English](../../README.md) · **简体中文** · [日本語](README.ja_JP.md) · [한국어](README.ko_KR.md) · [Français](README.fr_FR.md) · [Deutsch](README.de_DE.md) · [Español](README.es_ES.md) · [Русский](README.ru_RU.md)

Windows 离线文件加密工具。每个文件可选择密码、Windows 用户或便携密钥保护。DDC3 保留原件，也能解密 DDC2 的文件对。

3.1 会验证密钥备份，并在保存轮换后的文件前逐块核对内容。安全中心新增 Argon2id 和依赖版本检查。 [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[下载 Windows x64 版 · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [发行说明](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![首页](../screenshots/v3.1/zh_CN/home.png)

## 先用测试文件试一遍

独立 EXE 无需安装 Python，尚未进行数字签名。将程序和 SHA-256 校验文件下载到同一目录，在该目录打开 PowerShell 执行以下命令。

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

如果结果是 `False`，请停止运行并检查下载文件。摘要一致只能确认文件与校验值相符，无法证明发布者身份。

1. 在 **设置** 中选择语言。进入 **加密**，拖入一个或多个文件，选择已有的本地 NTFS 输出目录和保护模式，确认加密。
2. 在 **解密** 中选择生成的 `.ddc`，按提示输入密码或选择密钥。选择另一目录恢复，再与原件比对。程序拒绝覆盖已有文件。

| 保护模式 | 需要保留 | 注意事项 |
| --- | --- | --- |
| 密码保护 | 密文和至少 12 个字符的独有口令 | 密码无法重置。 |
| Windows 用户保护 | 密文和原 Windows 用户配置文件 | 丢失 DPAPI 配置可能无法恢复。 |
| 便携密钥 | 分开保管密文与对应的 `.ddk` | 任何同时持有密文与未保护密钥的人都能解密。 |

| 加密 | 解密 |
| --- | --- |
| ![加密](../screenshots/v3.1/zh_CN/encrypt.png) | ![解密](../screenshots/v3.1/zh_CN/decrypt.png) |

## 密钥备份与中断恢复

在 **密钥管理** 中检查 DDK3、导出备份或创建受密码保护的副本。**原始裸密钥仍然有效**，请单独保管。安全中心会提示便携模式的风险。

如果密钥已写出但磁盘断开，在 **解密** 中选择 `.ddc.pending` 和对应密钥，点击 **恢复待提交配对**。程序会认证全部数据块后再改名。若密钥不可用，请用保留的原件重新加密。

| 密钥管理 | 安全中心 |
| --- | --- |
| ![密钥管理](../screenshots/v3.1/zh_CN/vault.png) | ![安全中心](../screenshots/v3.1/zh_CN/security.png) |

## 每 10 毫秒，什么在变化？

引擎按系统时间计算逻辑轮次，用 HMAC-SHA-256 生成 256 位轮次密钥并派生 32～128 字符的动态锁。界面约每 50 毫秒采样，只显示长度。调整时间可能重复或跳过轮次，磁盘文件不会自行改写，解密不依赖时钟。

每次加密使用全新的随机秘密和标识。HKDF-SHA-256 分离各用途密钥，AES-256-GCM 保护文件名、长度和每个带序号的 1 MiB 数据块。填充隐藏精确长度，但块数可见。密码模式使用 Argon2id。

<details>
<summary>更多实机截图</summary>

![双动态](../screenshots/v3.1/zh_CN/dynamic.png)
![设置](../screenshots/v3.1/zh_CN/settings.png)
![关于](../screenshots/v3.1/zh_CN/about.png)

</details>

## 兼容性与源码运行

恢复 DDC2 时，选择原始 `.ddc` 与 `.ddk` 并指定输出文件名。DDC2 无法读取 DDC3。根目录启动脚本仍用于旧版。新版需要 Windows 和 Python 3.12。

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- 测试 · `.\ddc3\test.bat`
- 构建 · `.\ddc3\build.bat`
- 隔离演示 · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

本项目未经独立安全审计。请使用可信的本地目录，保留独立备份。以下技术文档为英文。

[使用指南](../../README_DDC3.md) · [格式规范](../../DDC3_FORMAT.md) · [兼容性](../../DDC2_COMPATIBILITY.md) · [安全审查](../../SECURITY_DDC3.md) · [更新日志](../../CHANGELOG_DDC3.md) · [许可证](../../LICENSE)
