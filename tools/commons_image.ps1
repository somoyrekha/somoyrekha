# উইকিমিডিয়া কমন্স থেকে বৈধ লাইসেন্সের ছবি খোঁজা/নামানো (সময়রেখার খবরের জন্য)
# খোঁজা:  powershell -ExecutionPolicy Bypass -File tools\commons_image.ps1 -Search "Bangladesh Bank building"
# নামানো: powershell -ExecutionPolicy Bypass -File tools\commons_image.ps1 -Title "File:XYZ.jpg" -Key economy
param([string]$Search = '', [string]$Title = '', [string]$Key = 'img', [int]$Width = 1600)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$UA = 'SomoyrekhaNewsBot/1.0 (https://somoyrekhabd.com; admin@somoyrekhabd.com)'
$D = 'C:\Users\user\Projects\ahm-website\_sr_tmp\img'
New-Item -ItemType Directory -Force $D | Out-Null
function Clean($s) { if (-not $s) { return '' }; return (($s -replace '<[^>]+>', '') -replace '\s+', ' ').Trim() }
if ($Search) {
  $s = [uri]::EscapeDataString($Search)
  $u = "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=$s%20filetype:bitmap&gsrlimit=10&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=400&format=json"
  $r = Invoke-RestMethod -Uri $u -Headers @{ 'User-Agent' = $UA } -TimeoutSec 40
  $list = @()
  foreach ($p in $r.query.pages.PSObject.Properties.Value) {
    $ii = $p.imageinfo[0]; $m = $ii.extmetadata; $desc = Clean $m.ImageDescription.value
    $list += [ordered]@{ title = $p.title; w = $ii.width; h = $ii.height; license = $m.LicenseShortName.value; artist = Clean $m.Artist.value; desc = $desc.Substring(0, [Math]::Min(200, $desc.Length)); thumb = $ii.thumburl }
  }
  $list | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 "$D\cands.json"
  "candidates: $($list.Count) -> $D\cands.json"
}
if ($Title) {
  $u = "https://commons.wikimedia.org/w/api.php?action=query&titles=$([uri]::EscapeDataString($Title))&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=$Width&format=json"
  $r = Invoke-RestMethod -Uri $u -Headers @{ 'User-Agent' = $UA } -TimeoutSec 40
  $p = $r.query.pages.PSObject.Properties.Value | Select-Object -First 1
  $ii = $p.imageinfo[0]; $m = $ii.extmetadata
  $allowed = @('Public domain', 'CC0', 'CC BY', 'CC BY-SA')
  $lic = [string]$m.LicenseShortName.value
  if (-not ($allowed | Where-Object { $lic -like "$_*" })) { throw "License not allowed: $lic" }
  Invoke-WebRequest -Uri $ii.thumburl -Headers @{ 'User-Agent' = $UA } -OutFile "$D\$Key.jpg" -TimeoutSec 120
  [ordered]@{ title = $p.title; page = $ii.descriptionurl; license = $lic; artist = Clean $m.Artist.value } | ConvertTo-Json | Set-Content -Encoding UTF8 "$D\$Key.json"
  "saved $D\$Key.jpg ($lic)"
}
