# DualDynamicCipher 3.1

[English](../../README.md) · [简体中文](README.zh_CN.md) · [日本語](README.ja_JP.md) · **한국어** · [Français](README.fr_FR.md) · [Deutsch](README.de_DE.md) · [Español](README.es_ES.md) · [Русский](README.ru_RU.md)

Windows에서 오프라인으로 파일을 암호화합니다. 파일마다 암호, Windows 프로필 또는 휴대용 키를 선택할 수 있습니다. 원본을 그대로 보존하며 기존 DDC2 파일도 복호화합니다.

3.1은 키 백업과 키 교체 후의 파일을 저장 전에 검증합니다. 보안 센터에서 Argon2id와 종속성 버전도 확인합니다. [3.1.0](../../RELEASE_NOTES.md) · [PR #2](../../docs/PR2_SECURITY_REVIEW.md)

**[Windows x64 다운로드 · 3.1.0](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe)** · [SBOM](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/sbom.json) · [SHA-256](https://github.com/JuanShogan/DualDynamicCipher/releases/download/v3.1.0/DualDynamicCipher-3.1.0.exe.sha256) · [릴리스 정보](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.1.0) · [v3.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v3.0.0) · [v2.0.0](https://github.com/JuanShogan/DualDynamicCipher/releases/tag/v2.0.0)

![홈](../screenshots/v3.1/ko_KR/home.png)

## 테스트 파일로 시작하기

독립 실행형 EXE는 서명되지 않았으며 Python 설치가 필요 없습니다. 실행 파일과 SHA-256 파일을 같은 폴더에 저장한 다음 그 폴더에서 PowerShell을 여세요.

```powershell
$exe = '.\DualDynamicCipher-3.1.0.exe'
$expected = (Get-Content "$exe.sha256" -Raw).Split(' ')[0]
(Get-FileHash $exe -Algorithm SHA256).Hash -eq $expected
```

결과가 `False`이면 실행하지 말고 다운로드를 확인하세요. 해시가 일치해도 배포자의 신원까지 확인되지는 않습니다.

1. **설정**에서 언어를 선택하세요. **암호화**에 파일을 하나 이상 끌어 놓고 기존 로컬 NTFS 폴더와 보호 방식을 선택한 뒤 확인하세요.
2. **복호화**에서 생성된 `.ddc`를 열고 암호나 키를 제공하세요. 다른 폴더에 복원한 뒤 원본과 비교하세요. 기존 파일은 덮어쓰지 않습니다.

| 방식 | 보관할 항목 | 주의 사항 |
| --- | --- | --- |
| 암호 보호 | 암호화된 파일과 12자 이상의 고유한 암호 | 암호를 재설정할 수 없습니다. |
| Windows 보호 | 암호화된 파일과 기존 Windows 프로필 | DPAPI 프로필을 잃으면 복호화하지 못할 수 있습니다. |
| 휴대용 키 | 암호화된 파일과 해당 `.ddk`를 따로 보관 | 암호문과 보호되지 않은 키를 모두 가진 사람은 복호화할 수 있습니다. |

| 암호화 | 복호화 |
| --- | --- |
| ![암호화](../screenshots/v3.1/ko_KR/encrypt.png) | ![복호화](../screenshots/v3.1/ko_KR/decrypt.png) |

## 키 백업 및 복구

**키 보관함**에서 DDK3를 확인하고 백업하거나 암호로 보호된 복사본을 만들 수 있습니다. **기존 원시 키도 계속 유효합니다.** 보안 센터는 휴대용 키 사용 시 이를 경고합니다.

키를 저장한 후 드라이브 연결이 끊겼다면 **복호화**에서 `.ddc.pending`과 해당 키를 선택하고 **보류된 쌍 복구**를 누르세요. 모든 블록의 인증이 끝나면 파일 이름이 변경됩니다. 키를 사용할 수 없다면 원본으로 다시 시작하세요.

| 키 보관함 | 보안 센터 |
| --- | --- |
| ![키 보관함](../screenshots/v3.1/ko_KR/vault.png) | ![보안 센터](../screenshots/v3.1/ko_KR/security.png) |

## 10밀리초마다 무엇이 달라지나요?

시스템 시각으로 라운드를 계산하고 HMAC-SHA-256으로 256비트 라운드 키를 파생합니다. 이 키로 32~128자 잠금 값을 생성하며 약 50밀리초마다 길이만 표시합니다. 시각을 변경하면 라운드가 반복되거나 건너뛸 수 있지만 저장된 파일과 복호화에는 영향을 주지 않습니다.

파일마다 새로운 비밀값과 ID를 생성합니다. HKDF-SHA-256으로 용도별 키를 분리하고 AES-256-GCM으로 파일명, 길이, 번호가 붙은 1 MiB 블록을 보호합니다. 패딩으로 정확한 길이를 숨기지만 블록 수는 보입니다. 암호 모드에는 Argon2id를 사용합니다.

<details>
<summary>화면 더 보기</summary>

![이중 동적 모니터](../screenshots/v3.1/ko_KR/dynamic.png)
![설정](../screenshots/v3.1/ko_KR/settings.png)
![정보](../screenshots/v3.1/ko_KR/about.png)

</details>

## 호환성 및 소스 실행

DDC2 파일을 복원하려면 원래의 `.ddc`와 `.ddk`를 선택하고 출력 이름을 지정하세요. DDC2는 DDC3를 읽을 수 없습니다. 루트의 시작 스크립트는 구버전용입니다. 새 버전에는 Windows와 Python 3.12가 필요합니다.

```powershell
git clone https://github.com/JuanShogan/DualDynamicCipher.git
cd DualDynamicCipher
.\ddc3\install.bat
.\ddc3\start.bat
```

- 테스트 · `.\ddc3\test.bat`
- 빌드 · `.\ddc3\build.bat`
- 격리된 데모 · `.\DualDynamicCipher-3.1.0.exe --walkthrough`

독립적인 보안 감사를 받지 않았습니다. 신뢰할 수 있는 로컬 폴더를 사용하고 별도로 백업하세요. 다음 문서는 영어로 제공됩니다.

[사용 설명서](../../README_DDC3.md) · [파일 형식](../../DDC3_FORMAT.md) · [호환성](../../DDC2_COMPATIBILITY.md) · [보안 검토](../../SECURITY_DDC3.md) · [변경 기록](../../CHANGELOG_DDC3.md) · [라이선스](../../LICENSE)
