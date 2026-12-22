# DualDynamicCipher 3.1

[English](../../README.md) · [简体中文](README.zh_CN.md) · [日本語](README.ja_JP.md) · [한국어](README.ko_KR.md) · [Français](README.fr_FR.md) · **Deutsch** · [Español](README.es_ES.md) · [Русский](README.ru_RU.md)

Dateien unter Windows offline verschlüsseln. Wählen Sie für jede Datei eine Passphrase, Ihr Windows-Profil oder einen portablen Schlüssel. DDC3 behält das Original und kann auch bestehende DDC2-Dateipaare entschlüsseln.

Version 3.1 prüft Schlüsselsicherungen und Dateien nach dem Schlüsselwechsel vor dem Speichern. Das Sicherheitscenter prüft auch Argon2id und die Versionen der Abhängigkeiten. [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[Für Windows x64 herunterladen · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [Versionshinweise](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![Start](../screenshots/v3.1/de_DE/home.png)

## Mit einer Testdatei beginnen

Die eigenständige EXE ist nicht signiert und benötigt kein Python. Speichern Sie die EXE und die SHA-256-Datei im selben Ordner. Öffnen Sie dort PowerShell.

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

Bei `False` starten Sie das Programm nicht und prüfen Sie den Download. Eine übereinstimmende Prüfsumme bestätigt nicht die Identität des Herausgebers.

1. Wählen Sie unter **Einstellungen** die Sprache. Ziehen Sie unter **Verschlüsseln** eine oder mehrere Dateien in die Liste. Wählen Sie einen vorhandenen lokalen NTFS-Ordner und den Schutzmodus. Bestätigen Sie den Vorgang.
2. Öffnen Sie unter **Entschlüsseln** die erzeugte `.ddc` und geben Sie das Passwort ein oder wählen Sie die Schlüsseldatei. Stellen Sie die Datei in einem anderen Ordner wieder her und vergleichen Sie sie mit dem Original. Vorhandene Dateien werden nicht überschrieben.

| Modus | Aufbewahren | Einschränkung |
| --- | --- | --- |
| Passwortschutz | Verschlüsselte Datei und eindeutige Passphrase mit mindestens 12 Zeichen | Ein Zurücksetzen ist nicht möglich. |
| Windows-Schutz | Verschlüsselte Datei und Zugriff auf das ursprüngliche Windows-Profil | Ohne das DPAPI-Profil kann der Zugriff verloren gehen. |
| Portabler Schlüssel | Verschlüsselte Datei und passende `.ddk` getrennt aufbewahren | Wer beide Dateien mit ungeschütztem Schlüssel besitzt, kann den Inhalt lesen. |

| Verschlüsseln | Entschlüsseln |
| --- | --- |
| ![Verschlüsseln](../screenshots/v3.1/de_DE/encrypt.png) | ![Entschlüsseln](../screenshots/v3.1/de_DE/decrypt.png) |

## Schlüsselsicherung und Wiederherstellung

Im **Schlüsseltresor** können Sie DDK3-Schlüssel prüfen, sichern oder eine Kopie mit einem Passwort schützen. **Der ursprüngliche Schlüssel bleibt gültig.** Das Sicherheitscenter weist im portablen Modus darauf hin.

Wurde das Laufwerk nach dem Speichern des Schlüssels getrennt, wählen Sie unter **Entschlüsseln** die Datei `.ddc.pending` und den Schlüssel aus. Klicken Sie auf **Paar wiederherstellen**. Erst nach Prüfung aller Blöcke wird die Datei umbenannt. Ohne passenden Schlüssel benötigen Sie das Original.

| Schlüsseltresor | Sicherheitscenter |
| --- | --- |
| ![Schlüsseltresor](../screenshots/v3.1/de_DE/vault.png) | ![Sicherheitscenter](../screenshots/v3.1/de_DE/security.png) |

## Was ändert sich alle 10 ms?

Die Systemzeit bestimmt die Runde. HMAC-SHA-256 leitet einen 256-Bit-Rundenschlüssel ab. Daraus entsteht eine Zeichenfolge mit 32 bis 128 Zeichen. Die Anzeige erfasst etwa alle 50 ms nur ihre Länge. Zeitänderungen können Runden wiederholen oder überspringen. Die Dateien bleiben unverändert und die Entschlüsselung ist zeitunabhängig.

Jede Datei erhält einen neuen zufälligen Geheimwert und eine Kennung. HKDF-SHA-256 trennt die Schlüssel nach Zweck. AES-256-GCM schützt Dateinamen, Länge und jeden nummerierten 1-MiB-Block. Auffüllung verbirgt die genaue Länge, die Blockzahl bleibt sichtbar. Der Passwortmodus verwendet Argon2id.

<details>
<summary>Weitere Bildschirmfotos</summary>

![Doppeldynamik](../screenshots/v3.1/de_DE/dynamic.png)
![Einstellungen](../screenshots/v3.1/de_DE/settings.png)
![Info](../screenshots/v3.1/de_DE/about.png)

</details>

## Kompatibilität und Start aus dem Quellcode

Wählen Sie bei DDC2 die ursprünglichen Dateien `.ddc` und `.ddk` und geben Sie einen Ausgabenamen an. DDC2 kann DDC3 nicht lesen. Die Startskripte im Stammverzeichnis gehören zur Vorgängerversion. Zum Start aus dem Quellcode benötigen Sie Windows und Python 3.12.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- Tests · `.\ddc3\test.bat`
- Erstellen · `.\ddc3\build.bat`
- Isolierte Demo · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

Es liegt kein unabhängiges Sicherheitsaudit vor. Verwenden Sie vertrauenswürdige lokale Ordner und getrennte Sicherungskopien. Die folgenden Dokumente sind auf Englisch.

[Anleitung](../../README_DDC3.md) · [Dateiformat](../../DDC3_FORMAT.md) · [Kompatibilität](../../DDC2_COMPATIBILITY.md) · [Sicherheitsprüfung](../../SECURITY_DDC3.md) · [Änderungen](../../CHANGELOG_DDC3.md) · [Lizenz](../../LICENSE)
