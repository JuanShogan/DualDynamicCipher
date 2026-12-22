# DualDynamicCipher 3.1

[English](../../README.md) · [简体中文](README.zh_CN.md) · **日本語** · [한국어](README.ko_KR.md) · [Français](README.fr_FR.md) · [Deutsch](README.de_DE.md) · [Español](README.es_ES.md) · [Русский](README.ru_RU.md)

Windows でファイルをオフライン暗号化できます。ファイルごとにパスフレーズ、Windows ユーザー、ポータブル鍵を選べます。原本はそのまま残り、DDC2 のファイルも復号できます。

3.1 では鍵のバックアップと鍵更新後のファイルを保存前に検証します。セキュリティセンターは Argon2id と依存関係のバージョンも確認します。 [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[Windows x64 版をダウンロード · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [リリースノート](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![ホーム](../screenshots/v3.1/ja_JP/home.png)

## テストファイルで試す

単体の EXE は未署名で、Python のインストールは不要です。EXE と SHA-256 ファイルを同じフォルダーに保存し、そこで PowerShell を開きます。

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

結果が `False` なら実行を中止してダウンロードを確認してください。ハッシュの一致だけでは発行元を確認できません。

1. **設定** で言語を選び、**暗号化** にファイルをドラッグします。既存のローカル NTFS フォルダーと保護方式を選んで確定します。
2. **復号** で作成した `.ddc` を開き、必要なパスワードまたは鍵を指定します。別のフォルダーに復元して原本と比較します。既存のファイルは上書きしません。

| 保護方式 | 保管するもの | 注意点 |
| --- | --- | --- |
| パスワード保護 | 暗号化ファイルと固有の 12 文字以上のパスフレーズ | パスワードはリセットできません。 |
| Windows 保護 | 暗号化ファイルと元の Windows プロファイル | DPAPI プロファイルを失うと復号できない場合があります。 |
| ポータブル鍵 | 暗号化ファイルと対応する `.ddk` を別々に保管 | 暗号化ファイルと未保護の鍵があれば誰でも復号できます。 |

| 暗号化 | 復号 |
| --- | --- |
| ![暗号化](../screenshots/v3.1/ja_JP/encrypt.png) | ![復号](../screenshots/v3.1/ja_JP/decrypt.png) |

## 鍵のバックアップと復旧

**鍵の管理** で DDK3 の検証、バックアップの書き出し、パスワード付きコピーの作成ができます。**元の鍵も引き続き有効です。** ポータブル鍵の使用時には警告が表示されます。

鍵の保存後にドライブが切断された場合は、**復号** で `.ddc.pending` と対応する鍵を選び、**未完了ペアの復旧** を実行します。すべてのブロックの検証後に名前が変わります。鍵が使えない場合は原本からやり直します。

| 鍵の管理 | セキュリティ |
| --- | --- |
| ![鍵の管理](../screenshots/v3.1/ja_JP/vault.png) | ![セキュリティ](../screenshots/v3.1/ja_JP/security.png) |

## 10 ミリ秒ごとに何が変わるのか

システム時刻からラウンドを計算し、HMAC-SHA-256 で 256 ビットのラウンド鍵を導出します。ロックは 32～128 文字で、約 50 ミリ秒ごとに長さだけを表示します。時計の変更でラウンドが飛んだり繰り返されたりしても、保存済みファイルや復号には影響しません。

ファイルごとに新しい秘密値と ID を生成します。HKDF-SHA-256 で用途別の鍵を分け、AES-256-GCM でファイル名、長さ、番号付きの 1 MiB ブロックを保護します。パディングで正確な長さは隠れますが、ブロック数は分かります。パスワードには Argon2id を使います。

<details>
<summary>その他の画面</summary>

![デュアル動的監視](../screenshots/v3.1/ja_JP/dynamic.png)
![設定](../screenshots/v3.1/ja_JP/settings.png)
![概要](../screenshots/v3.1/ja_JP/about.png)

</details>

## 互換性とソースからの実行

DDC2 は元の `.ddc` と `.ddk` を選び、出力名を指定します。DDC2 では DDC3 を読めません。ルートの起動スクリプトは旧版用です。新版には Windows と Python 3.12 が必要です。

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- テスト · `.\ddc3\test.bat`
- ビルド · `.\ddc3\build.bat`
- 隔離デモ · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

独立したセキュリティ監査は未実施です。信頼できるローカルフォルダーを使い、バックアップを別に保管してください。以下の資料は英語です。

[利用ガイド](../../README_DDC3.md) · [形式仕様](../../DDC3_FORMAT.md) · [互換性](../../DDC2_COMPATIBILITY.md) · [セキュリティレビュー](../../SECURITY_DDC3.md) · [変更履歴](../../CHANGELOG_DDC3.md) · [ライセンス](../../LICENSE)
