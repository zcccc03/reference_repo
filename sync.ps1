param([switch]$Initialize)
$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'
Set-Location $PSScriptRoot
$cache = Join-Path (Split-Path $PSScriptRoot) 'mirror-cache'
New-Item -ItemType Directory -Force $cache | Out-Null
Start-Transcript -Path (Join-Path $cache 'sync.log') -Append
function Invoke-MirrorGit {
    $result = & git -c http.version=HTTP/1.1 @args
    if ($LASTEXITCODE) { throw "git failed: $args" }
    $result
}
try {
    $owner = 'https://github.com/zcccc03'
    $parent = "$owner/reference_repo.git"
    $index = Join-Path $cache 'reference.git'
    if (!$Initialize) {
        if (!(Test-Path $index)) { Invoke-MirrorGit init --bare $index }
        Invoke-MirrorGit -C $index fetch --no-tags $parent refs/heads/main
        $base = Invoke-MirrorGit -C $index rev-parse FETCH_HEAD
        Invoke-MirrorGit -C $index read-tree $base
    }
    $urls = Get-Content sources.txt
    if ($urls.Count -ne 10) { throw 'Expected ten upstreams' }
    $failed = @()
    foreach ($url in $urls) {
        $name = [IO.Path]::GetFileNameWithoutExtension($url)
        if ($name -eq 'asc-devkit' -and $env:HARNESS_SKIP_DEVKIT) { $failed += $name; continue }
        if ($name -notmatch '^[a-z0-9-]+$') { throw 'Invalid repository' }
        $dir = Join-Path $cache $name
        $dest = "$owner/$name.git"
        try {
            if (!(Test-Path $dir)) { Invoke-MirrorGit init --bare $dir }
            $head = Invoke-MirrorGit ls-remote --symref $url HEAD
            if ($head[0] -notmatch '^ref: (refs/heads/\S+)\s+HEAD$') { throw "No default branch: $url" }
            $ref = $Matches[1]
            Invoke-MirrorGit -C $dir fetch --quiet --no-tags $url $ref
            $sha = Invoke-MirrorGit -C $dir rev-parse FETCH_HEAD
            $remote = Invoke-MirrorGit ls-remote $dest $ref
            if (!$remote -or $remote.Split()[0] -ne $sha) {
                Invoke-MirrorGit -C $dir push $dest "${sha}:$ref"
                $remote = Invoke-MirrorGit ls-remote --exit-code $dest $ref
                if ($remote.Split()[0] -ne $sha) { throw 'SHA mismatch' }
            }
            Invoke-MirrorGit -C $dir update-ref refs/mirror/latest $sha
            if ($Initialize) {
                Invoke-MirrorGit config -f .gitmodules "submodule.$name.path" $name
                Invoke-MirrorGit config -f .gitmodules "submodule.$name.url" $dest
                Invoke-MirrorGit update-index --add --cacheinfo "160000,$sha,$name"
            } else {
                if ($name -eq 'asc-devkit') {
                    $modules = Invoke-MirrorGit -C $index show "${base}:.gitmodules"
                    $line = 'url = https://gitcode.com/cann/asc-devkit.git'
                    if ($modules.Trim() -contains $line) {
                        $file = Join-Path $cache 'modules.tmp'
                        [IO.File]::WriteAllText($file, (($modules -join "`n").Replace($line,"url = $dest") + "`n"))
                        $blob = Invoke-MirrorGit -C $index hash-object -w $file
                        Invoke-MirrorGit -C $index update-index --cacheinfo "100644,$blob,.gitmodules"
                    }
                }
                Invoke-MirrorGit -C $index update-index --cacheinfo "160000,$sha,$name"
            }
            Write-Host "$name $sha"
        } catch { Write-Warning "$name $_"; $failed += $name }
    }
    if ($Initialize) { Invoke-MirrorGit add .gitmodules }
    else {
        $tree = Invoke-MirrorGit -C $index write-tree
        if ($tree -ne (Invoke-MirrorGit -C $index rev-parse "$base^{tree}")) {
            $commit = Invoke-MirrorGit -C $index -c user.name=reference-sync -c user.email=348640797+zcccc03@users.noreply.github.com commit-tree $tree -p $base -m 'Sync Harness submodules'
            Invoke-MirrorGit -C $index push $parent "${commit}:refs/heads/main"
        }
    }
    if ($failed.Count) { throw "Failed: $failed" }
} finally { Stop-Transcript }
