param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidatePattern('^(tests\.)?test_[A-Za-z0-9_]+$')]
    [string]$TestName,

    [ValidateSet('cpu', 'gpu')]
    [string]$Mode = 'cpu',

    # Clear this mode's test databases before running; keep downloaded models.
    [switch]$ResetData,

    [ValidateScript({ $_ -gt 0 })]
    [int]$StartupTimeoutMinutes = 5,

    [ValidatePattern('^dp_[0-9]{3}$')]
    [string]$XafsNotebook,

    # Search all downloaded xAFS notebooks as one library.
    [switch]$XafsPooled,

    # Show cached xAFS progress for this mode.
    [switch]$XafsStatus,

    # Select a cached model, or use the model configured in the test environment.
    [string]$Embedder,

    # Run cached xAFS profiles for this mode. Vector quality requires -ResetData.
    [switch]$AllEmbedders,

    # Include the configured reranker in xAFS or BEIR comparisons.
    [switch]$Rerank,

    # Maximum vector hits per query before note deduplication.
    [ValidateRange(1, 99998)]
    [int]$PointLimit = 150,

    # Local folder under tests/datasets/beir, e.g. NanoMSMARCO or fiqa.
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]*$')]
    [string]$Dataset
)

$Mode = $Mode.ToLowerInvariant()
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
$composeArgs = @('-p', $projectName, '-f', $composeFile)
$qdrantVolume = "${projectName}_qdrant_data"
$isXafsTest = $module -eq 'tests.test_xafs'
$isBeirTest = $module -eq 'tests.test_beir'
if ($isBeirTest) {
    if (!$Dataset) { throw 'Use test_beir -Dataset NAME with -Mode cpu or -Mode gpu.' }
    if ($XafsNotebook -or $XafsPooled -or $XafsStatus) { throw 'Remove xAFS flags for test_beir.' }
    if ($Embedder -and $AllEmbedders) { throw 'Choose either -Embedder or -AllEmbedders.' }
    $Dataset = $Dataset.ToLowerInvariant()
    $folder = Join-Path $PSScriptRoot "tests/datasets/beir/$Dataset"
    $parts = if (Test-Path -LiteralPath "$folder/corpus.jsonl" -PathType Leaf) {
        'corpus.jsonl', 'queries.jsonl', 'qrels/test.tsv'
    } else {
        "corpus/$Dataset-*.parquet", "queries/$Dataset-*.parquet", "qrels/$Dataset-*.parquet"
    }
    foreach ($part in $parts) {
        if (!(Test-Path -Path "$folder/$part" -PathType Leaf)) { throw "Missing BEIR data: $folder/$part" }
    }
} elseif ($PSBoundParameters.ContainsKey('Dataset')) {
    throw '-Dataset requires test_beir.'
}

function Invoke-TestStack {
    param([string[]]$composeArgs, [string]$sqliteFilename, [string]$qdrantVolume)

    $exitCode = 1
    $stackTouched = $false

    try {
        if ($ResetData) {
            # Verify the selected configuration before removing test data.
            $configJson = docker compose @composeArgs config --format json
            if ($LASTEXITCODE -ne 0) {
                throw 'Could not read the test Compose configuration.'
            }
            $config = ($configJson -join "`n") | ConvertFrom-Json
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
            docker compose @composeArgs down | Out-Host
            if ($LASTEXITCODE -ne 0) {
                throw 'Could not stop the test stack before resetting data.'
            }

            $volumeNames = @(docker volume ls --format '{{.Name}}')
            if ($LASTEXITCODE -ne 0) {
                throw 'Could not list Docker volumes.'
            }
            if ($volumeNames -contains $qdrantVolume) {
                docker volume rm $qdrantVolume | Out-Host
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
        docker compose @composeArgs up -d | Out-Host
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
                    docker compose @composeArgs logs --tail 30 backend | Out-Host
                    throw "The $Mode test backend did not become ready within $StartupTimeoutMinutes minutes."
                }
                Start-Sleep -Seconds 2
            }
        }

        $execArgs = @('-T')
        if ($isBeirTest) {
            $execArgs += @('-e', "BEIR_MODE=$Mode", '-e', "BEIR_DATASET=$Dataset", '-e', "BEIR_RUN=$stamp",
                           '-e', "BEIR_LIMIT=$PointLimit", '-e', "BEIR_RERANK=$([int]$Rerank.IsPresent)")
        }
        if ($isXafsTest) {
            $rerankValue = if ($Rerank) { 'true' } else { 'false' }
            $execArgs += @('-e', "XAFS_RERANK=$rerankValue", '-e', "XAFS_RESULTS_FILE=$xafsResultsFile")
            $execArgs += @('-e', "XAFS_POINT_LIMIT=$PointLimit")
        }
        docker compose @composeArgs exec @execArgs backend python3 -m $module -v | Out-Host
        $exitCode = $LASTEXITCODE
        if ($exitCode -ne 0) {
            docker compose @composeArgs logs --tail 100 backend | Out-Host
        }
    } catch {
        Write-Error $_ -ErrorAction Continue
    } finally {
        if ($stackTouched) {
            docker compose @composeArgs down | Out-Host
            if ($exitCode -eq 0 -and $LASTEXITCODE -ne 0) {
                $exitCode = $LASTEXITCODE
            }
        }
    }

    return $exitCode
}

if (!$isXafsTest -and !$isBeirTest) {
    if ($XafsNotebook -or $XafsPooled -or $XafsStatus -or $Embedder -or $PSBoundParameters.ContainsKey('PointLimit')) {
        Write-Error 'Notebook options require test_xafs. Use -Embedder and -PointLimit with test_xafs or test_beir.'
        exit 1
    }
    if (!$AllEmbedders) {
        exit (Invoke-TestStack $composeArgs $sqliteFilename $qdrantVolume)
    }
    if ($module -ne 'tests.test_vector_search_quality' -or !$ResetData) {
        Write-Error 'Use -AllEmbedders with test_xafs, test_beir or test_vector_search_quality -ResetData.'
        exit 1
    }
}

function Get-XafsProfileKey($profile) {
    $identity = "$($profile.embedding_model)`n$($profile.vector_size)`n$($profile.collection_name)"
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $digest = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($identity))
        return [BitConverter]::ToString($digest, 0, 12).Replace('-', '').ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
}

function Get-XafsStore($notebookName, $profileKey) {
    $suffix = if ($profileKey) { "_${notebookName}_${profileKey}" }
              elseif ($notebookName -ne 'dp_005') { "_$notebookName" }
              else { '' }
    $stem = "venote_${Mode}_xafs${suffix}_test"
    return @{
        Database = "$stem.db"
        Volume = "${projectName}_xafs${suffix}_qdrant_data"
        Manifest = Join-Path $cacheDir "$notebookName/$stem.json"
    }
}

function Set-XafsEnvironment($notebookName, $store, $profile) {
    $env:VENOTE_XAFS_NOTEBOOK = $notebookName
    $env:VENOTE_XAFS_TEST_DATABASE = "data/$($store.Database)"
    $env:VENOTE_XAFS_TEST_QDRANT_VOLUME = $store.Volume
    $env:VENOTE_XAFS_EMBEDDER = $profile.embedding_model
    $env:VENOTE_XAFS_VECTOR_LENGTH = $profile.vector_size
    $env:VENOTE_XAFS_COLLECTION = $profile.collection_name
}

function Read-XafsManifest($path) {
    Get-Content -LiteralPath $path -Raw -Encoding utf8 | ConvertFrom-Json -ErrorAction Stop
}

function Get-XafsManifestFiles($ProfileMode = $Mode) {
    Get-ChildItem -LiteralPath $cacheDir -Recurse -Filter "venote_${ProfileMode}_xafs*_test.json" -File -ErrorAction SilentlyContinue
}

function Get-DefaultXafsProfile {
    $configJson = docker compose @composeArgs config --format json
    if ($LASTEXITCODE -ne 0) { throw 'Could not read the test Compose configuration.' }
    $backendEnvironment = (($configJson -join "`n") | ConvertFrom-Json).services.backend.environment
    $profile = [pscustomobject]@{
        embedding_model = $backendEnvironment.EMBEDDING_MODEL
        vector_size = $backendEnvironment.QDRANT_VECTOR_LENGTH
        collection_name = $backendEnvironment.QDRANT_COLLECTION_NAME
    }
    if ($null -eq $profile.collection_name) { $profile.collection_name = 'notes' }
    if (!$profile.embedding_model -or $profile.vector_size -notmatch '^[1-9][0-9]*$' -or !$profile.collection_name) {
        throw 'Set EMBEDDING_MODEL and QDRANT_VECTOR_LENGTH in the test stack environment.'
    }
    return $profile
}

function Show-XafsStatus($notebooks, $defaultProfile) {
    $filesByScope = @{}
    $pooledFiles = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($notebook in $notebooks) {
        $files = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        $dataPath = Join-Path $notebook.FullName 'data'
        foreach ($file in Get-ChildItem -LiteralPath $dataPath -File -Recurse -Force -ErrorAction SilentlyContinue) {
            $relativePath = $file.FullName.Substring($notebook.FullName.Length + 1).Replace('\', '/')
            [void]$files.Add($relativePath)
            [void]$pooledFiles.Add("$($notebook.Name)/$relativePath")
        }
        $filesByScope[$notebook.Name] = $files
    }
    $filesByScope['pooled'] = $pooledFiles
    $scopes = if ($XafsPooled) { 'pooled' } elseif ($XafsNotebook) { $XafsNotebook } else { @($notebooks.Name) + 'pooled' }

    $profiles = @{}
    if ($defaultProfile) { $profiles[(Get-XafsProfileKey $defaultProfile)] = $defaultProfile }
    $checkpoints = @{}
    $legacy = @{}
    foreach ($file in Get-XafsManifestFiles) {
        $manifest = Read-XafsManifest $file.FullName
        $checkpoints[$file.FullName] = $manifest
        if ($manifest.profile) {
            $profiles[(Get-XafsProfileKey $manifest.profile)] = $manifest.profile
        } elseif ($file.Directory.Name -match '^dp_[0-9]{3}$') {
            $store = Get-XafsStore $file.Directory.Name
            if ($store.Manifest -eq $file.FullName) { $legacy[$file.Directory.Name] = $store }
        }
    }
    $profiles = @($profiles.Values | Where-Object { !$Embedder -or $_.embedding_model -ceq $Embedder } |
        Sort-Object embedding_model, vector_size, collection_name)

    $volumes = @()
    $volumesVerified = $false
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        $volumes = @(docker volume ls --format '{{.Name}}' 2>$null)
        $volumesVerified = $LASTEXITCODE -eq 0
    }
    if (!$volumesVerified) { Write-Warning 'Docker volumes could not be checked. Showing the saved checkpoints and SQLite file status.' }

    function Get-StatusRow($scope, $store) {
        $expected = $filesByScope[$scope]
        $manifest = $checkpoints[$store.Manifest]
        $indexed = @($manifest.files.PSObject.Properties | Where-Object { $expected.Contains($_.Name) })
        $state = if (!$manifest) { 'Missing' }
                 elseif (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot "app/data/$($store.Database)") -PathType Leaf) -or
                    ($volumesVerified -and $volumes -notcontains $store.Volume)) { 'Storage missing' }
                 elseif (@($manifest.files.PSObject.Properties).Count -gt $indexed.Count) { 'Source files removed' }
                 elseif (!$indexed.Count) { 'Missing' }
                 elseif ($indexed.Count -eq $expected.Count) { 'Complete' }
                 else { 'Partial' }
        if ($state -eq 'Storage missing') { $indexed = @() }
        [pscustomobject]@{
            Notebook = $scope
            Status = $state
            Indexed = $indexed.Count
            Documents = $expected.Count
            Chunks = [long]($indexed.Value | Measure-Object -Property total_chunks -Sum).Sum
        }
    }

    Write-Host "xAFS cache status ($Mode)"
    foreach ($profile in $profiles) {
        $profileKey = Get-XafsProfileKey $profile
        $rows = foreach ($scope in $scopes) {
            $store = Get-XafsStore $scope $profileKey
            if ($scope -ne 'pooled') {
                $legacyStore = Get-XafsStore $scope
                $legacyProfile = $checkpoints[$legacyStore.Manifest].profile
                if ($legacyProfile -and (Get-XafsProfileKey $legacyProfile) -eq $profileKey) { $store = $legacyStore }
            }
            Get-StatusRow $scope $store
        }
        Write-Host "`n$($profile.embedding_model) | $($profile.vector_size) dimensions | $($profile.collection_name)"
        $rows | Format-Table -AutoSize | Out-Host
        $notebookRows = @($rows | Where-Object Notebook -ne 'pooled')
        if ($notebookRows.Count) {
            $complete = @($notebookRows | Where-Object Status -eq 'Complete').Count
            $indexed = ($notebookRows | Measure-Object -Property Indexed -Sum).Sum
            $documents = ($notebookRows | Measure-Object -Property Documents -Sum).Sum
            Write-Host "Complete notebooks: $complete/$($notebookRows.Count) | Indexed notes: $indexed/$documents"
        }
    }
    $legacyRows = @($scopes | Where-Object { $legacy.ContainsKey($_) } |
        ForEach-Object { Get-StatusRow $_ $legacy[$_] })
    if ($legacyRows.Count) {
        Write-Host "`nLegacy indexes with an unidentified embedder"
        $legacyRows | Format-Table -AutoSize | Out-Host
        Write-Host 'A regular xAFS run identifies these older indexes from Qdrant.'
    }
    if (!$profiles.Count -and !$legacyRows.Count) { Write-Host 'No matching xAFS profiles found.' }
}

function Register-LegacyXafsIndexes($notebookNames) {
    $volumeNames = $null
    foreach ($notebookName in $notebookNames) {
        $store = Get-XafsStore $notebookName
        $dbFile = Join-Path $PSScriptRoot "app/data/$($store.Database)"
        if (!(Test-Path -LiteralPath $dbFile -PathType Leaf) -or
            !(Test-Path -LiteralPath $store.Manifest -PathType Leaf) -or
            (Read-XafsManifest $store.Manifest).profile) {
            continue
        }
        if ($null -eq $volumeNames) {
            $volumeNames = @(docker volume ls --format '{{.Name}}')
            if ($LASTEXITCODE -ne 0) { throw 'Could not list Docker volumes.' }
        }
        if ($volumeNames -notcontains $store.Volume) { continue }

        Set-XafsEnvironment $notebookName $store $defaultProfile
        Write-Host "Checking the existing xAFS index for $notebookName..."
        try {
            docker compose @xafsComposeArgs up -d qdrant | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Could not start Qdrant for the legacy index.' }
            docker compose @xafsComposeArgs run --rm --no-deps -T backend python3 -m tests.xafs_cache | Out-Host
            if ($LASTEXITCODE -ne 0) {
                throw "Could not identify the existing xAFS index for $notebookName. Its data is preserved."
            }
        } finally {
            docker compose @xafsComposeArgs down | Out-Host
        }
        if ($LASTEXITCODE -ne 0) { throw 'Could not stop the legacy xAFS stack.' }
    }
}

$cacheDir = Join-Path $PSScriptRoot 'tests/.cache/xafs'
$xafsComposeArgs = $composeArgs + @('-f', (Join-Path $PSScriptRoot 'tests/docker-compose.xafs.test.yml'))
$previousXafsEnvironment = @{}
foreach ($name in @('NOTEBOOK', 'TEST_DATABASE', 'TEST_QDRANT_VOLUME', 'EMBEDDER', 'VECTOR_LENGTH', 'COLLECTION')) {
    $variable = "VENOTE_XAFS_$name"
    $previousXafsEnvironment[$variable] = [Environment]::GetEnvironmentVariable($variable)
}

try {
    if (!$isXafsTest -and ($AllEmbedders -or $Embedder)) {
        # A model can have manifests for several notebooks and the pooled index.
        $manifests = @(Get-XafsManifestFiles)
        if ($isBeirTest -and $Mode -eq 'cpu' -and !$manifests.Count) {
            # Reuse only model definitions. CPU indexes and results stay separate.
            $manifests = @(Get-XafsManifestFiles -ProfileMode gpu)
            if ($manifests.Count) { Write-Host 'No CPU xAFS manifests. Using GPU model profiles for BEIR on CPU.' }
        }
        $cached = foreach ($file in $manifests) {
            $profile = (Read-XafsManifest $file.FullName).profile
            if (!$profile) { continue }
            if (!$profile.embedding_model -or !$profile.collection_name -or $profile.vector_size -notmatch '^[1-9][0-9]*$') {
                throw "Invalid profile in $($file.FullName)"
            }
            if ($AllEmbedders -or $profile.embedding_model -ceq $Embedder) { $profile }
        }
        $profiles = @($cached | Sort-Object embedding_model, vector_size -Unique -CaseSensitive)
        if ($Embedder) {
            $configured = Get-DefaultXafsProfile
            if ($configured.embedding_model -ceq $Embedder) { $profiles = @($configured) }
            if ($profiles.Count -gt 1) { throw 'Ambiguous model profile. Set it in the test environment and omit -Embedder.' }
        }
        if (!$profiles.Count) { throw "No matching cached $Mode xAFS profiles found." }
    } elseif ($isBeirTest) {
        $profiles = @(Get-DefaultXafsProfile)
    }

    if (!$isXafsTest) {
        $stamp = [DateTime]::UtcNow.ToString("yyyyMMdd'T'HHmmssfffffff'Z'")
        $suiteExitCode = 0
        foreach ($profile in $profiles) {
            if ($isBeirTest) {
                # Only the model comes from xAFS. Each BEIR dataset/model owns its storage.
                $scope = "beir_$Dataset"
                $suffix = "${scope}_$(Get-XafsProfileKey $profile)"
                $store = @{
                    Database = "venote_${Mode}_${suffix}_test.db"
                    Volume = "${projectName}_${suffix}_qdrant_data"
                }
            } else {
                $scope = 'quality'
                $store = @{ Database = $sqliteFilename; Volume = $qdrantVolume }
            }
            Write-Host "$scope | $($profile.embedding_model) | $($profile.vector_size) dimensions"
            Set-XafsEnvironment $scope $store $profile
            if ((Invoke-TestStack $xafsComposeArgs $store.Database $store.Volume) -ne 0) {
                $suiteExitCode = 1
            }
        }
        exit $suiteExitCode
    }

    if ($Embedder -and $AllEmbedders) { throw 'Choose either -Embedder or -AllEmbedders.' }
    if ($XafsPooled -and $XafsNotebook) { throw 'Choose either -XafsPooled or -XafsNotebook.' }
    if ($XafsStatus -and $ResetData) { throw 'Choose either -XafsStatus or -ResetData.' }
    $xafsDir = Join-Path $PSScriptRoot 'tests/datasets/xafs'
    $notebooks = @(Get-ChildItem -LiteralPath $xafsDir -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^dp_[0-9]{3}$' -and (!$XafsNotebook -or $_.Name -eq $XafsNotebook) } |
        Sort-Object Name)
    if (!$notebooks.Count) {
        throw 'Download the selected xAFS notebook(s) into tests/datasets/xafs before running test_xafs.'
    }
    if ($XafsStatus) {
        $defaultProfile = $null
        try {
            $defaultProfile = Get-DefaultXafsProfile
        } catch {
            Write-Warning 'Could not read the configured embedder. Showing profiles from the cache.'
        }
        Show-XafsStatus $notebooks $defaultProfile
        exit 0
    }
    foreach ($notebook in $notebooks) {
        if (!(Test-Path -LiteralPath (Join-Path $notebook.FullName 'question.json') -PathType Leaf) -or
            !(Test-Path -LiteralPath (Join-Path $notebook.FullName 'data') -PathType Container)) {
            throw "Download the question.json and data folder for $($notebook.Name) first."
        }
    }

    $defaultProfile = Get-DefaultXafsProfile

    if ($Embedder -or $AllEmbedders) {
        $cachedNotebookNames = @(Get-ChildItem -LiteralPath $cacheDir -Directory -ErrorAction SilentlyContinue |
            Where-Object Name -Match '^dp_[0-9]{3}$' | Select-Object -ExpandProperty Name)
        Register-LegacyXafsIndexes $cachedNotebookNames
        $profilesByKey = @{}
        if ($defaultProfile.embedding_model -ceq $Embedder) {
            $profilesByKey[(Get-XafsProfileKey $defaultProfile)] = $defaultProfile
        }
        foreach ($manifestFile in Get-XafsManifestFiles) {
            $profile = (Read-XafsManifest $manifestFile.FullName).profile
            if ($profile -and ($AllEmbedders -or $profile.embedding_model -ceq $Embedder)) {
                $profilesByKey[(Get-XafsProfileKey $profile)] = $profile
            }
        }
        $profiles = @($profilesByKey.Values | Sort-Object embedding_model, vector_size, collection_name)
        if (!$profiles.Count) { throw 'No matching xAFS embedder cached for this mode. Run once with the model set in the test environment.' }
        if ($Embedder -and $profiles.Count -gt 1) {
            throw 'Several index configurations use this model. Set the desired configuration in the test environment and omit -Embedder.'
        }
    } else {
        if (!$XafsPooled) { Register-LegacyXafsIndexes @($notebooks.Name) }
        $profiles = @($defaultProfile)
    }

    $runNames = if ($XafsPooled) { 'pooled' } else { $notebooks.Name }
    $timestamp = [DateTime]::UtcNow.ToString("yyyyMMdd'T'HHmmssfffffff'Z'")
    $xafsResultsFile = "xafs_${Mode}_${timestamp}.json"
    $suiteExitCode = 0
    foreach ($profile in $profiles) {
        $profileKey = Get-XafsProfileKey $profile
        $totalQuestions = 0
        $totalAnswerDocuments = 0
        $totalNotes = 0
        $totalChunks = 0
        foreach ($runName in $runNames) {
            $store = Get-XafsStore $runName $profileKey
            if (!$XafsPooled) {
                $legacyStore = Get-XafsStore $runName
                if (Test-Path -LiteralPath $legacyStore.Manifest -PathType Leaf) {
                    $legacyProfile = (Read-XafsManifest $legacyStore.Manifest).profile
                    if ($legacyProfile -and (Get-XafsProfileKey $legacyProfile) -eq $profileKey) {
                        $store = $legacyStore
                    }
                }
            }
            Set-XafsEnvironment $runName $store $profile
            Write-Host "`nxAFS $runName | $($profile.embedding_model) | $($profile.vector_size) dimensions"
            if ((Invoke-TestStack $xafsComposeArgs $store.Database $store.Volume) -ne 0) {
                $suiteExitCode = 1
                continue
            }
            if ($XafsPooled) { continue }
            $questionFile = Join-Path $xafsDir "$runName/question.json"
            $questions = ConvertFrom-Json -InputObject (Get-Content -LiteralPath $questionFile -Raw -Encoding utf8)
            $totalQuestions += $questions.Count
            $totalAnswerDocuments += @($questions | ForEach-Object { $_.gold_file_ids } |
                Sort-Object -CaseSensitive -Unique).Count
            $indexedFiles = @((Read-XafsManifest $store.Manifest).files.PSObject.Properties)
            $totalNotes += $indexedFiles.Count
            $totalChunks += ($indexedFiles.Value | Measure-Object -Property total_chunks -Sum).Sum
        }
        if (!$XafsPooled) {
            Write-Host "`nxAFS totals (successful notebooks) | Queries: $totalQuestions | Answer documents: $totalAnswerDocuments | SQLite notes: $totalNotes | Total Qdrant chunks: $totalChunks"
        }
    }
    exit $suiteExitCode
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
} finally {
    foreach ($variable in $previousXafsEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($variable, $previousXafsEnvironment[$variable])
    }
}
