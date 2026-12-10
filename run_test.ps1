param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidatePattern('^(tests\.)?test_[A-Za-z0-9_]+$')]
    [string]$TestName,

    [ValidateSet('cpu', 'gpu')]
    [string]$Mode = 'cpu',

    # Clear this mode's test databases before running; keep downloaded models.
    [switch]$ResetData,

    [ValidateScript({ $_ -gt 0 })]
    [int]$StartupTimeoutMinutes = 5
)

$module = $TestName
if ($module -notlike 'tests.*') {
    $module = "tests.$module"
}

if ($Mode -eq 'gpu') {
    $composeFile = Join-Path $PSScriptRoot 'docker-compose.test.yml'
    $backendUrl = 'http://127.0.0.1:48727/'
    $projectName = 'venote-gpu-test'
    $sqliteFilename = 'venote_gpu_test.db'
} else {
    $composeFile = Join-Path $PSScriptRoot 'docker-compose.cpu.test.yml'
    $backendUrl = 'http://127.0.0.1:48726/'
    $projectName = 'venote-cpu-test'
    $sqliteFilename = 'venote_cpu_test.db'
}
$exitCode = 1
$stackTouched = $false

try {
    if ($ResetData) {
        # Verify the selected configuration before removing test data.
        $configJson = docker compose -p $projectName -f $composeFile config --format json
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not read the test Compose configuration.'
        }
        $config = ($configJson -join "`n") | ConvertFrom-Json
        $qdrantVolume = "${projectName}_qdrant_data"
        $appPath = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'app'))
        $appMount = @($config.services.backend.volumes | Where-Object { $_.target -eq '/app/app' })
        if ($config.services.backend.environment.SQLITE_DB_PATH -ne "data/$sqliteFilename" -or
            $config.volumes.qdrant_data.name -ne $qdrantVolume -or
            $config.volumes.qdrant_data.external -or
            $appMount.Count -ne 1 -or $appMount[0].type -ne 'bind' -or
            [System.IO.Path]::GetFullPath($appMount[0].source) -ne $appPath) {
            throw 'Test database paths differ from the expected configuration. Reset cancelled.'
        }

        Write-Host "Resetting $Mode test databases (keeping model cache)..."
        $stackTouched = $true
        docker compose -p $projectName -f $composeFile down
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not stop the test stack before resetting data.'
        }

        $volumeNames = @(docker volume ls --format '{{.Name}}')
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not list Docker volumes.'
        }
        if ($volumeNames -contains $qdrantVolume) {
            docker volume rm $qdrantVolume
            if ($LASTEXITCODE -ne 0) {
                throw 'Could not remove the test Qdrant volume.'
            }
        }

        # Only these exact test files are removed, including SQLite sidecar files.
        $sqlitePath = [System.IO.Path]::GetFullPath((Join-Path $appPath "data/$sqliteFilename"))
        foreach ($suffix in @('', '-wal', '-shm', '-journal')) {
            $filePath = "$sqlitePath$suffix"
            if (Test-Path -LiteralPath $filePath) {
                Remove-Item -LiteralPath $filePath -ErrorAction Stop
            }
        }
    }

    $stackTouched = $true
    docker compose -p $projectName -f $composeFile up -d
    if ($LASTEXITCODE -ne 0) {
        throw "Could not start the $Mode test stack."
    }

    Write-Host "Waiting up to $StartupTimeoutMinutes minutes for the $Mode test backend..."
    $deadline = [DateTime]::UtcNow.AddMinutes($StartupTimeoutMinutes)
    while ($true) {
        try {
            Invoke-WebRequest -Uri $backendUrl -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop | Out-Null
            break
        } catch {
            if ([DateTime]::UtcNow -ge $deadline) {
                docker compose -p $projectName -f $composeFile logs --tail 30 backend
                throw "The $Mode test backend did not become ready within $StartupTimeoutMinutes minutes."
            }
            Start-Sleep -Seconds 2
        }
    }

    docker compose -p $projectName -f $composeFile exec -T backend python3 -m $module -v
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        docker compose -p $projectName -f $composeFile logs --tail 100 backend
    }
} catch {
    Write-Error $_ -ErrorAction Continue
} finally {
    if ($stackTouched) {
        docker compose -p $projectName -f $composeFile down
        if ($exitCode -eq 0 -and $LASTEXITCODE -ne 0) {
            $exitCode = $LASTEXITCODE
        }
    }
}

exit $exitCode
