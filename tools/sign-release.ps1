# Explicit offline operator step for a fresh distribution directory. Never run in PR CI.
[CmdletBinding(SupportsShouldProcess,ConfirmImpact='High')]
param([Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$Signer,
      [Parameter(Mandatory)][ValidatePattern('^https://')][string]$TimestampServer)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Signer"
if (!$cert.HasPrivateKey) { throw "Signing key unavailable" }
$exe = "dist/DualDynamicCipher-3.1.0.exe"
$manifest = Join-Path (Resolve-Path dist) "manifest.json"
if (Test-Path "$manifest.p7s") { throw "Existing signature" }
& "$PSScriptRoot/verify-release.ps1" -Candidate
if (!$PSCmdlet.ShouldProcess($exe, "Sign reviewed build and regenerate distribution checksums")) { return }
& signtool.exe sign /sha1 $Signer /fd SHA256 /tr $TimestampServer /td SHA256 $exe
if ($LASTEXITCODE) { throw "Signing failed" }
python -m ddc3.checksum
if ($LASTEXITCODE) { throw "Checksum failed" }
python -m ddc3.build_record
if ($LASTEXITCODE) { throw "Manifest failed" }
Add-Type -AssemblyName System.Security.Cryptography.Pkcs
$content = [System.Security.Cryptography.Pkcs.ContentInfo]::new([IO.File]::ReadAllBytes($manifest))
$cms = [System.Security.Cryptography.Pkcs.SignedCms]::new($content,$true)
$cms.ComputeSignature([System.Security.Cryptography.Pkcs.CmsSigner]::new($cert))
$file = [IO.File]::Open("$manifest.p7s",[IO.FileMode]::CreateNew)
try { $file.Write($cms.Encode()) } finally { $file.Dispose() }
& "$PSScriptRoot/verify-release.ps1" -Signer $Signer
