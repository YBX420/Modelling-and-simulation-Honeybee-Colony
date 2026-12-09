# Minimal static file server for previewing the project page.
# Serves the repository root so ../reproduction-py/outputs figures resolve.
param([int]$Port = 8765)
$root = Split-Path -Parent $PSScriptRoot
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$Port/")
$listener.Start()
Write-Host "Serving $root at http://localhost:$Port/project-page/"
$types = @{ '.html'='text/html; charset=utf-8'; '.png'='image/png'; '.webp'='image/webp'; '.svg'='image/svg+xml'; '.js'='text/javascript; charset=utf-8'; '.css'='text/css; charset=utf-8'; '.json'='application/json' }
while ($listener.IsListening) {
  $ctx = $listener.GetContext()
  $rel = [Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath).TrimStart('/')
  # PUT saves a file, but only into project-page/exports/
  if ($ctx.Request.HttpMethod -eq 'PUT') {
    $name = [IO.Path]::GetFileName($rel)
    $dir = Join-Path $root 'project-page\exports'
    if ($rel -like 'project-page/exports/*' -and $name -match '^[\w\-\.]+\.svg$') {
      New-Item -ItemType Directory -Force $dir | Out-Null
      $sr = New-Object IO.StreamReader($ctx.Request.InputStream, [Text.Encoding]::UTF8)
      [IO.File]::WriteAllText((Join-Path $dir $name), $sr.ReadToEnd(), (New-Object Text.UTF8Encoding $false))
      $ctx.Response.StatusCode = 201
    } else { $ctx.Response.StatusCode = 403 }
    $ctx.Response.Close(); continue
  }
  if ($rel -eq '' -or $rel.EndsWith('/')) { $rel += 'index.html' }
  $path = [IO.Path]::GetFullPath((Join-Path $root $rel))
  if ($path.StartsWith($root) -and (Test-Path $path -PathType Leaf)) {
    $bytes = [IO.File]::ReadAllBytes($path)
    $ext = [IO.Path]::GetExtension($path).ToLower()
    $ctx.Response.ContentType = $(if ($types.ContainsKey($ext)) { $types[$ext] } else { 'application/octet-stream' })
    $ctx.Response.Headers.Add('Cache-Control','no-store')
    $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
  } else { $ctx.Response.StatusCode = 404 }
  $ctx.Response.Close()
}
