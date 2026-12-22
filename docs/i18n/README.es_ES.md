# DualDynamicCipher 3.1

[English](../../README.md) · [简体中文](README.zh_CN.md) · [日本語](README.ja_JP.md) · [한국어](README.ko_KR.md) · [Français](README.fr_FR.md) · [Deutsch](README.de_DE.md) · **Español** · [Русский](README.ru_RU.md)

Cifra archivos sin conexión en Windows. Para cada archivo puedes elegir una frase de contraseña, tu perfil de Windows o una clave portátil. DDC3 conserva el original y también descifra archivos de DDC2.

La versión 3.1 verifica las copias de las claves y los archivos tras la rotación antes de guardarlos. El centro de seguridad también comprueba Argon2id y las versiones de las dependencias. [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[Descargar para Windows x64 · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [Notas de la versión](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![Inicio](../screenshots/v3.1/es_ES/home.png)

## Prueba con un archivo de ejemplo

El ejecutable no está firmado y funciona sin instalar Python. Guarda el EXE y el archivo SHA-256 en la misma carpeta y abre PowerShell allí.

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

Si el resultado es `False`, no ejecutes el programa y comprueba la descarga. La coincidencia de la suma de verificación no acredita la identidad del editor.

1. Elige el idioma en **Ajustes**. En **Cifrar**, arrastra uno o varios archivos, elige una carpeta NTFS local existente y un modo de protección. Confirma la operación.
2. En **Descifrar**, abre el archivo `.ddc` generado e introduce la contraseña o selecciona la clave. Restaura el contenido en otra carpeta y compáralo con el original. La aplicación no sobrescribe archivos.

| Modo | Qué guardar | Limitación |
| --- | --- | --- |
| Con contraseña | Archivo cifrado y una frase única de al menos 12 caracteres | No se puede restablecer la contraseña. |
| Con Windows | Archivo cifrado y acceso al perfil original de Windows | Si pierdes el perfil de DPAPI, puedes perder el acceso. |
| Clave portátil | Archivo cifrado y su `.ddk` por separado | Cualquiera que tenga el archivo y la clave sin proteger puede descifrarlo. |

| Cifrar | Descifrar |
| --- | --- |
| ![Cifrar](../screenshots/v3.1/es_ES/encrypt.png) | ![Descifrar](../screenshots/v3.1/es_ES/decrypt.png) |

## Copias de claves y recuperación

En **Bóveda de claves** puedes verificar un registro DDK3, exportarlo o proteger una copia con contraseña. **La clave original sigue siendo válida.** El centro de seguridad advierte de este riesgo en modo portátil.

Si la unidad se desconecta tras guardar la clave, elige el archivo `.ddc.pending` y su clave en **Descifrar**. Pulsa **Recuperar par pendiente**. El programa verifica todos los bloques antes de cambiar el nombre. Si no dispones de la clave, vuelve a empezar con el original.

| Bóveda de claves | Centro de seguridad |
| --- | --- |
| ![Bóveda de claves](../screenshots/v3.1/es_ES/vault.png) | ![Centro de seguridad](../screenshots/v3.1/es_ES/security.png) |

## ¿Qué cambia cada 10 ms?

El reloj determina la ronda lógica. HMAC-SHA-256 deriva una clave de ronda de 256 bits que genera un bloqueo de 32 a 128 caracteres. La aplicación muestra solo su longitud cada 50 ms aproximadamente. Cambiar la hora puede repetir u omitir rondas. Los archivos no cambian y el descifrado no depende del reloj.

Cada archivo recibe un secreto y un identificador aleatorios nuevos. HKDF-SHA-256 separa las claves por función. AES-256-GCM protege el nombre, la longitud y cada bloque numerado de 1 MiB. El relleno oculta el tamaño exacto, pero deja visible el número de bloques. El modo con contraseña utiliza Argon2id.

<details>
<summary>Más capturas de pantalla</summary>

![Dinámica dual](../screenshots/v3.1/es_ES/dynamic.png)
![Ajustes](../screenshots/v3.1/es_ES/settings.png)
![Acerca de](../screenshots/v3.1/es_ES/about.png)

</details>

## Compatibilidad y ejecución desde el código fuente

Para DDC2, elige los archivos originales `.ddc` y `.ddk` e indica el nombre de salida. DDC2 no lee DDC3. Los scripts de inicio de la raíz corresponden a la versión anterior. Para ejecutar la versión actual desde el código fuente necesitas Windows y Python 3.12.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- Pruebas · `.\ddc3\test.bat`
- Compilación · `.\ddc3\build.bat`
- Demostración aislada · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

El proyecto no ha pasado una auditoría de seguridad independiente. Usa carpetas locales de confianza y mantén copias separadas. Los siguientes documentos están en inglés.

[Guía](../../README_DDC3.md) · [Formato](../../DDC3_FORMAT.md) · [Compatibilidad](../../DDC2_COMPATIBILITY.md) · [Revisión de seguridad](../../SECURITY_DDC3.md) · [Cambios](../../CHANGELOG_DDC3.md) · [Licencia](../../LICENSE)
