# DualDynamicCipher 3.1

[English](../../README.md) · [简体中文](README.zh_CN.md) · [日本語](README.ja_JP.md) · [한국어](README.ko_KR.md) · **Français** · [Deutsch](README.de_DE.md) · [Español](README.es_ES.md) · [Русский](README.ru_RU.md)

Chiffrez vos fichiers hors ligne sous Windows. Pour chaque fichier, choisissez une phrase secrète, votre profil Windows ou une clé portable. DDC3 conserve les originaux et déchiffre aussi les paires DDC2.

La version 3.1 vérifie les sauvegardes de clés et les fichiers après rotation avant leur enregistrement. Le centre de sécurité contrôle aussi Argon2id et les versions des dépendances. [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[Télécharger pour Windows x64 · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [Notes de version](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![Accueil](../screenshots/v3.1/fr_FR/home.png)

## Essai avec un fichier de test

L’exécutable autonome est non signé et ne nécessite pas Python. Enregistrez le programme et le fichier SHA-256 dans le même dossier, puis ouvrez PowerShell dans ce dossier.

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

Si le résultat est `False`, ne lancez pas le programme et vérifiez le téléchargement. Une empreinte identique ne prouve pas l’identité de l’éditeur.

1. Choisissez la langue dans **Paramètres**. Dans **Chiffrer**, déposez un ou plusieurs fichiers, sélectionnez un dossier NTFS local existant et un mode de protection, puis confirmez.
2. Dans **Déchiffrer**, ouvrez le fichier `.ddc` et indiquez le mot de passe ou la clé. Restaurez le fichier dans un autre dossier et comparez-le à l’original. Aucun fichier existant ne sera écrasé.

| Mode | À conserver | Limite |
| --- | --- | --- |
| Par mot de passe | Fichier chiffré et phrase secrète unique de 12 caractères minimum | Aucune réinitialisation possible. |
| Par Windows | Fichier chiffré et accès au profil Windows d’origine | La perte du profil DPAPI peut empêcher la récupération. |
| Clé portable | Fichier chiffré et clé `.ddk` correspondante, conservés séparément | Toute personne disposant du fichier et de la clé brute peut le déchiffrer. |

| Chiffrer | Déchiffrer |
| --- | --- |
| ![Chiffrer](../screenshots/v3.1/fr_FR/encrypt.png) | ![Déchiffrer](../screenshots/v3.1/fr_FR/decrypt.png) |

## Sauvegarde des clés et récupération

Le **Coffre de clés** permet de vérifier une clé DDK3, de la sauvegarder ou de protéger une copie par mot de passe. **La clé brute reste valable.** Le centre de sécurité signale ce risque en mode portable.

Si le disque se déconnecte après l’enregistrement de la clé, sélectionnez le fichier `.ddc.pending` et sa clé dans **Déchiffrer**, puis cliquez sur **Récupérer la paire**. Le logiciel vérifie chaque bloc avant de renommer le fichier. Sans clé utilisable, repartez de l’original.

| Coffre de clés | Centre de sécurité |
| --- | --- |
| ![Coffre de clés](../screenshots/v3.1/fr_FR/vault.png) | ![Centre de sécurité](../screenshots/v3.1/fr_FR/security.png) |

## Que se passe-t-il toutes les 10 ms ?

L’horloge détermine le cycle logique. HMAC-SHA-256 dérive une clé de cycle de 256 bits qui produit un verrou de 32 à 128 caractères. Seule la longueur est affichée, environ toutes les 50 ms. Un changement d’heure peut répéter ou sauter des cycles. Les fichiers restent intacts et le déchiffrement ne dépend pas de l’heure.

Chaque fichier reçoit un secret et un identifiant aléatoires. HKDF-SHA-256 sépare les clés par usage. AES-256-GCM protège le nom, la longueur et chaque bloc indexé de 1 Mio. Le remplissage masque la taille exacte, mais le nombre de blocs reste visible. Le mode par mot de passe utilise Argon2id.

<details>
<summary>Autres captures d’écran</summary>

![Double dynamique](../screenshots/v3.1/fr_FR/dynamic.png)
![Paramètres](../screenshots/v3.1/fr_FR/settings.png)
![À propos](../screenshots/v3.1/fr_FR/about.png)

</details>

## Compatibilité et exécution depuis les sources

Pour DDC2, sélectionnez les fichiers `.ddc` et `.ddk` d’origine et précisez le nom de sortie. DDC2 ne lit pas DDC3. Les scripts à la racine lancent la version précédente. La version actuelle exige Windows et Python 3.12 pour une exécution depuis les sources.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- Tests · `.\ddc3\test.bat`
- Compilation · `.\ddc3\build.bat`
- Démonstration isolée · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

Le projet n’a pas fait l’objet d’un audit de sécurité indépendant. Utilisez des dossiers locaux fiables et conservez des sauvegardes séparées. Les documents suivants sont en anglais.

[Guide](../../README_DDC3.md) · [Format](../../DDC3_FORMAT.md) · [Compatibilité](../../DDC2_COMPATIBILITY.md) · [Revue de sécurité](../../SECURITY_DDC3.md) · [Historique](../../CHANGELOG_DDC3.md) · [Licence](../../LICENSE)
