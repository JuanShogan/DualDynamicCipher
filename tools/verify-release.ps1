param([switch]$Candidate, [string]$Signer)
$ErrorActionPreference = "Stop"
$dist = Join-Path $PSScriptRoot "../dist"
$exe = "DualDynamicCipher-3.1.0.exe"
$manifest = Join-Path $dist "manifest.json"
# Verify the exact bytes used for digest comparisons, even if the path changes.
$manifestBytes = [IO.File]::ReadAllBytes($manifest)
$record = [Text.Encoding]::UTF8.GetString($manifestBytes) | ConvertFrom-Json
if ($record.version -ne '3.1.0') { throw "Unexpected version" }
foreach ($name in @($exe, "sbom.json")) {
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $dist $name)).Hash
    if ($hash -ne $record.files.$name) { throw "Digest mismatch" }
    if ($name -eq $exe -and (Get-Content -LiteralPath (Join-Path $dist "$exe.sha256") -Raw).Trim() -ne "$hash  $exe") {
        throw "Checksum mismatch"
    }
}
if ($Candidate) { Write-Output "Candidate digests only. Distribution not approved."; return }
if ($Signer -notmatch '^[a-f0-9]{40}$') { throw "Expected signer thumbprint required" }
$sig = Get-AuthenticodeSignature -LiteralPath (Join-Path $dist $exe)
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Thumbprint -ne $Signer) { throw "Untrusted executable" }
Add-Type -AssemblyName System.Security.Cryptography.Pkcs
$content = [System.Security.Cryptography.Pkcs.ContentInfo]::new($manifestBytes)
$cms = [System.Security.Cryptography.Pkcs.SignedCms]::new($content,$true)
$cms.Decode([IO.File]::ReadAllBytes("$manifest.p7s"))
$cms.CheckSignature($false)
if ($cms.SignerInfos.Count -ne 1 -or $cms.SignerInfos[0].Certificate.Thumbprint -ne $Signer) {
    throw "Untrusted manifest"
}
