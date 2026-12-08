# [INPUT]: 根目录 index.html、android/ 源码与资源、Android SDK build-tools 与 android.jar。
# [OUTPUT]: 经 zipalign 对齐与 apksigner 签名的离线 APK。
# [POS]: android/ 的无 Gradle 轻量打包脚本，所有路径均通过参数或环境变量传入。
# [PROTOCOL]: Update this header on change, then check GEMINI.md
param(
    [string]$SrcHtml = "",
    [string]$OutApk = "",
    [string]$BuildToolsDir = $env:ANDROID_BUILD_TOOLS,
    [string]$AndroidJar = $env:ANDROID_PLATFORM_JAR,
    [string]$JdkBin = "",
    [string]$Keystore = "",
    [string]$KeyAlias = "smtlocator",
    [string]$StorePass = ""
)

$ErrorActionPreference = 'Stop'
$AndroidDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $AndroidDir

if (-not $SrcHtml) { $SrcHtml = Join-Path $RepoRoot 'index.html' }
if (-not $OutApk) { $OutApk = Join-Path $AndroidDir 'build\smt-solder-locator-android.apk' }
if (-not (Test-Path $SrcHtml)) { throw "Source HTML not found: $SrcHtml" }

if (-not $BuildToolsDir -and $env:ANDROID_HOME) {
    $bt = Get-ChildItem (Join-Path $env:ANDROID_HOME 'build-tools') -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
    if ($bt) { $BuildToolsDir = $bt.FullName }
}
if (-not $AndroidJar -and $env:ANDROID_HOME) {
    $pf = Get-ChildItem (Join-Path $env:ANDROID_HOME 'platforms') -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
    if ($pf) { $AndroidJar = Join-Path $pf.FullName 'android.jar' }
}
if (-not $BuildToolsDir -or -not (Test-Path $BuildToolsDir)) {
    throw "Please pass -BuildToolsDir or set ANDROID_HOME / ANDROID_BUILD_TOOLS."
}
if (-not $AndroidJar -or -not (Test-Path $AndroidJar)) {
    throw "Please pass -AndroidJar or set ANDROID_HOME / ANDROID_PLATFORM_JAR."
}

$Javac = if ($JdkBin) { Join-Path $JdkBin 'javac.exe' } else { 'javac' }
$Keytool = if ($JdkBin) { Join-Path $JdkBin 'keytool.exe' } else { 'keytool' }

$BuildDir = Join-Path $AndroidDir 'build'
if (Test-Path $BuildDir) { Remove-Item $BuildDir -Recurse -Force }
New-Item -ItemType Directory -Path "$BuildDir\assets\www", "$BuildDir\classes", "$BuildDir\dex" -Force | Out-Null
Copy-Item $SrcHtml "$BuildDir\assets\www\index.html" -Force

# 1. Compile Java sources
& $Javac -source 8 -target 8 -encoding UTF-8 -bootclasspath $AndroidJar -classpath $AndroidJar -d "$BuildDir\classes" "$AndroidDir\src\com\smtlocator\app\MainActivity.java"
if ($LASTEXITCODE -ne 0) { throw "javac failed" }

# 2. Dex ALL compiled class files (including anonymous inner classes such as MainActivity$1.class)
$classFiles = Get-ChildItem "$BuildDir\classes" -Recurse -Filter '*.class' | ForEach-Object { "`"$($_.FullName)`"" }
$d8Args = "--lib `"$AndroidJar`" --min-api 26 --output `"$BuildDir\dex`" $($classFiles -join ' ')"
& cmd /c "`"$BuildToolsDir\d8.bat`" $d8Args"
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }

# 3. Compile & link Android resources
& "$BuildToolsDir\aapt2.exe" compile --dir "$AndroidDir\res" -o "$BuildDir\res.zip"
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }
& "$BuildToolsDir\aapt2.exe" link -o "$BuildDir\app-unsigned-unaligned.apk" -I $AndroidJar --manifest "$AndroidDir\AndroidManifest.xml" "$BuildDir\res.zip" -A "$BuildDir\assets" --min-sdk-version 26 --target-sdk-version 34 --version-code 1 --version-name 1.0.0
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }

# 4. Inject classes.dex
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::Open("$BuildDir\app-unsigned-unaligned.apk", 'Update')
$entry = $zip.CreateEntry('classes.dex', [System.IO.Compression.CompressionLevel]::Optimal)
$src = [System.IO.File]::OpenRead("$BuildDir\dex\classes.dex")
$dst = $entry.Open()
$src.CopyTo($dst)
$dst.Close(); $src.Close(); $zip.Dispose()

# 5. Align APK
& "$BuildToolsDir\zipalign.exe" -f -p 4 "$BuildDir\app-unsigned-unaligned.apk" "$BuildDir\app-unsigned.apk"
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }

# 6. Sign APK (generates temporary dev keystore in build/ if none provided)
if (-not $Keystore) {
    $Keystore = Join-Path $BuildDir 'dev-release.jks'
    if (-not $StorePass) { $StorePass = 'smtlocator-dev' }
    & $Keytool -genkeypair -keystore $Keystore -alias $KeyAlias -keyalg RSA -keysize 2048 -validity 10000 -storepass $StorePass -keypass $StorePass -dname "CN=SMT Solder Locator, O=OpenSource"
    if ($LASTEXITCODE -ne 0) { throw "keytool failed" }
}
if (-not $StorePass) { throw "Please pass -StorePass for custom keystore." }

New-Item -ItemType Directory -Path (Split-Path -Parent $OutApk) -Force | Out-Null
& cmd /c "`"$BuildToolsDir\apksigner.bat`" sign --ks `"$Keystore`" --ks-pass `"pass:$StorePass`" --key-pass `"pass:$StorePass`" --out `"$OutApk`" `"$BuildDir\app-unsigned.apk`""
if ($LASTEXITCODE -ne 0) { throw "apksigner sign failed" }
& cmd /c "`"$BuildToolsDir\apksigner.bat`" verify --print-certs `"$OutApk`""
if ($LASTEXITCODE -ne 0) { throw "apksigner verify failed" }
Write-Output "APK built and verified: $OutApk ($((Get-Item $OutApk).Length) bytes)"
