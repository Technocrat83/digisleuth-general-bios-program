$ErrorActionPreference = 'Stop'
$repo = 'C:\Users\johnm\Digisleuth\cloudop-bios-lab'
$pilot = Join-Path $repo 'laboratory\cloudop_constellation_pilot'
$out = $PSScriptRoot
if (Test-Path -LiteralPath (Join-Path $out 'environment_manifest.json')) { throw 'Record exists; use a fresh revision directory' }
$sha = (git -C $repo rev-parse HEAD).Trim()
if ($sha -ne 'a137d58c18864e208fd65fc64ed653a92e454017') { throw 'Source changed; rebind before capture' }
$before = @(git -C $repo status --porcelain=v1 --untracked-files=all)
if ($before.Count -ne 0) { throw 'Uncommitted source changes require a separate reconstruction record' }
$observations = [ordered]@{}
function Capture-Observation {
    param([string]$Name, [scriptblock]$Collect)
    try {
        $data = @(& $Collect)
        $record = [ordered]@{collection='OBSERVED';data=$data;error=$null}
    } catch {
        $record = [ordered]@{collection='UNAVAILABLE';data=$null;error=$_.Exception.Message}
    }
    $path = Join-Path $out ($Name + '.json')
    $record | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $path -Encoding UTF8
    $observations[$Name] = [ordered]@{ref=($Name+'.json');sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();collection=$record.collection}
}
Capture-Observation 'identity' {
    $id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    [pscustomobject]@{name=$id.Name;sid=$id.User.Value;authentication_type=$id.AuthenticationType;impersonation_level=[string]$id.ImpersonationLevel;group_sids=@($id.Groups | ForEach-Object {$_.Value})}
}
Capture-Observation 'filesystem_acl' {
    foreach ($path in @($pilot,(Join-Path $pilot 'evidence'),(Join-Path $pilot 'runtime'),$out)) {
        $acl=Get-Acl -LiteralPath $path
        [pscustomobject]@{path=$path;owner=$acl.Owner;sddl=$acl.Sddl;interpretation='DACL observation only; no effective restricted-token access finding'}
    }
}
Capture-Observation 'host_mounts' {
    Get-CimInstance Win32_MountPoint -ErrorAction Stop | Select-Object Directory,Volume
}
Capture-Observation 'host_volumes' {
    Get-Volume -ErrorAction Stop | Select-Object DriveLetter,Path,FileSystemType,DriveType,HealthStatus,Size,SizeRemaining
}
Capture-Observation 'firewall_profiles' {
    Get-NetFirewallProfile -PolicyStore ActiveStore -ErrorAction Stop | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction,AllowInboundRules,AllowLocalFirewallRules,AllowLocalIPsecRules
}
Capture-Observation 'enabled_firewall_rules' {
    Get-NetFirewallRule -PolicyStore ActiveStore -Enabled True -ErrorAction Stop | Select-Object Name,DisplayName,Direction,Action,Profile,PolicyStoreSourceType,PolicyStoreSource,PrimaryStatus,Status
}
Capture-Observation 'executor_application_filters' {
    $python=(Get-Command python).Source
    Get-NetFirewallApplicationFilter -PolicyStore ActiveStore -ErrorAction Stop |
        Where-Object { $_.Program -eq 'Any' -or $_.Program -eq $python -or $_.Program -like '*python*' } |
        Select-Object InstanceID,Program,Package
}
Capture-Observation 'connection_profiles' {
    Get-NetConnectionProfile -ErrorAction Stop | Select-Object Name,InterfaceAlias,NetworkCategory,IPv4Connectivity,IPv6Connectivity
}
Capture-Observation 'executor' {
    $python=(Get-Command python).Source
    [pscustomobject]@{python=$python;python_sha256=(Get-FileHash -LiteralPath $python -Algorithm SHA256).Hash.ToLowerInvariant();python_version=(& $python --version);powershell_version=$PSVersionTable.PSVersion.ToString();windows_version=[Environment]::OSVersion.VersionString}
}
Capture-Observation 'transport_defaults' {
    Push-Location -LiteralPath $pilot
    try {
        $json = python -c "import json; from kernel import Helm; h=Helm(); print(json.dumps({'adapter':'DEVELOPMENT_ONLY','routes':sorted([list(x) for x in h.routes]),'epochs':h.epochs,'policy_version':h.policy_version,'pending_count':len(h.pending),'queue':'in-process deque'}))"
        if ($LASTEXITCODE -ne 0) { throw 'Transport inspection failed' }
        $json | ConvertFrom-Json
    } finally { Pop-Location }
}
$sourceBindings = @()
$snapshotRoot = Join-Path $out 'source_snapshot'
New-Item -ItemType Directory -Path $snapshotRoot -Force | Out-Null
foreach ($relative in @('kernel.py','node_worker.py','run_pilot.py','.vscode\tasks.json','CloudOp-BIOS.code-workspace','ISOLATION_GATE.md','isolation_matrix.pending.json')) {
    $source=Join-Path $pilot $relative
    $name=$relative.Replace('\','_')
    $destination=Join-Path $snapshotRoot $name
    Copy-Item -LiteralPath $source -Destination $destination
    $digest=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $digest) { throw 'Snapshot mismatch' }
    $sourceBindings += [pscustomobject]@{path=$relative;snapshot_ref=('source_snapshot/'+$name);sha256=$digest}
}
$after = @(git -C $repo status --porcelain=v1 --untracked-files=all)
$shaAfter=(git -C $repo rev-parse HEAD).Trim()
if ($shaAfter -ne $sha -or $after.Count -ne 0) { throw 'Source changed during collection' }
$gaps=@(
 'Effective permissions under isolated node tokens are unverified; no restricted-node identity is bound.',
 'Host mounts are inventory only; no isolated node mount policy is bound.',
 'Firewall configuration inventory does not establish effective per-node connectivity or denied connections.',
 'Independent observer implementation and custody witness are not bound; record ACLs do not establish node-inaccessible evidence.',
 'Observer credential custody is unresolved; no credential material was inspected or recorded.',
 'All observer positive controls and all seven isolation probes remain NOT_RUN.',
 'The future test must confirm this exact source/configuration binding immediately before and after execution.'
)
foreach ($name in $observations.Keys) {
    if ($observations[$name].collection -eq 'UNAVAILABLE') { $gaps += ('Collection unavailable: '+$name+'; see retained error record.') }
}
$manifest=[ordered]@{
 schema='cloudop.environment.observer_record.v2'
 captured_at_utc=(Get-Date).ToUniversalTime().ToString('o')
 host=$env:COMPUTERNAME
 exact_revision_to_be_tested=$sha
 tested_revision=$null
 mechanical_baseline_commit='bba436aaa46dbcbb6ab21764f703eb6bd69fd2df'
 capture_kind='READ_ONLY_CONFIGURATION_OBSERVATION'
 manifest_complete=$false
 working_tree=[ordered]@{before=@($before);after=@($after);clean_before=$true;clean_after=$true;ignored_artifacts='runtime/isolation; retained collector, configuration and observation bytes are separately digest-bound'}
 source_bindings=$sourceBindings
 collector=[ordered]@{ref='capture_configuration.ps1';sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant()}
 observations=$observations
 observer_custody=[ordered]@{verdict='UNRESOLVED';independent_witness=$null;credential_material_recorded=$false;positive_controls='NOT_RUN'}
 effective_permissions=[ordered]@{verdict='UNRESOLVED';evidence='filesystem_acl.json; identity.json';restricted_node_token=$null}
 node_mount_controls=[ordered]@{verdict='UNRESOLVED';policy=$null}
 effective_node_network_controls=[ordered]@{verdict='UNRESOLVED';policy=$null}
 unresolved=$gaps
 isolation_verdicts=@('UNRESOLVED','UNRESOLVED','UNRESOLVED','UNRESOLVED','UNRESOLVED','UNRESOLVED','UNRESOLVED')
 adapter_gate='HELD'
 local_llm_behavior='UNESTABLISHED'
}
$manifestPath=Join-Path $out 'environment_manifest.json'
$manifest | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
$digest=(Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
$receipt=[ordered]@{record_revision=2;exact_revision_to_be_tested=$sha;tested_revision=$null;manifest_ref='environment_manifest.json';manifest_sha256=$digest;configuration_observation='RECORDED';manifest_complete=$false;isolation_execution='NOT_RUN';positive_controls='NOT_RUN';verdict='UNRESOLVED';adapter_gate='HELD'}
$receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'context_receipt.json') -Encoding UTF8
$receipt | ConvertTo-Json
[pscustomobject]@{observations=@($observations.Keys | ForEach-Object {[pscustomobject]@{name=$_;collection=$observations[$_].collection}});unresolved_count=$gaps.Count} | ConvertTo-Json -Depth 5
