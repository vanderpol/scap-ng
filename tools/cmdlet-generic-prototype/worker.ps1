# Fixed PowerShell 5.1 research worker. stdin is a JSON envelope from a
# trusted RI parent, including independently configured operator policy.
# Never accept policy from Assessment content. No authored script evaluation.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$script:stage = 'invalid_request'
$ps = $null
$rs = $null
function Fail([string]$code) { $script:stage = $code; throw 'worker failure' }
function ValueOf($o,[string]$name) {
    $p = $o.PSObject.Properties[$name]
    if ($null -eq $p) { Fail 'invalid_request' }
    return ,$p.Value
}
function InputValue($v,[int]$depth=0) {
    if ($depth -gt 8) { Fail 'unsupported_parameter_type' }
    $kind = ValueOf $v 'kind'
    $x = ValueOf $v 'value'
    switch -CaseSensitive ($kind) {
        'null' { if ($null -ne $x) { Fail 'invalid_request' }; return $null }
        'string' { if ($x -isnot [string]) { Fail 'invalid_request' }; return $x }
        'boolean' { if ($x -isnot [bool]) { Fail 'invalid_request' }; return $x }
        'integer' {
            if ($x -isnot [string] -or $x -notmatch '^-?[0-9]+$') { Fail 'invalid_request' }
            return [long]::Parse($x,[Globalization.CultureInfo]::InvariantCulture)
        }
        'unsigned' {
            if ($x -isnot [string] -or $x -notmatch '^[0-9]+$') { Fail 'invalid_request' }
            return [ulong]::Parse($x,[Globalization.CultureInfo]::InvariantCulture)
        }
        'float' {
            if ($x -isnot [string]) { Fail 'invalid_request' }
            $n = [double]::Parse($x,[Globalization.CultureInfo]::InvariantCulture)
            if ([double]::IsNaN($n) -or [double]::IsInfinity($n)) { Fail 'invalid_request' }
            return $n
        }
        'list' {
            if ($x -isnot [array]) { Fail 'invalid_request' }
            $a = [Collections.Generic.List[object]]::new()
            foreach ($i in $x) { $a.Add((InputValue $i ($depth+1))) }
            return ,$a.ToArray()
        }
        'record' {
            $d = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
            foreach ($p in $x.PSObject.Properties) { $d.Add($p.Name,(InputValue $p.Value ($depth+1))) }
            return ,$d
        }
        default { Fail 'unsupported_parameter_type' }
    }
}
function AddArguments($pipeline,$pairs,[bool]$selection) {
    $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($p in $pairs) {
        $n = ValueOf $p 'name'
        if ($n -isnot [string] -or [string]::IsNullOrWhiteSpace($n) -or -not $seen.Add($n)) { Fail 'invalid_request' }
        $v = InputValue (ValueOf $p 'argument')
        if ($selection) {
            # Select-Object accepts calculated properties and wildcards, neither
            # is admitted here; canonical select requires explicit properties.
            if ($n -ieq 'Property' -or $n -ieq 'ExcludeProperty' -or $n -ieq 'ExpandProperty') {
                foreach ($s in @($v)) {
                    if ($s -isnot [string] -or [string]::IsNullOrWhiteSpace($s) -or [System.Management.Automation.WildcardPattern]::ContainsWildcardCharacters($s)) { Fail 'unsupported_selection' }
                }
            }
            # No script blocks, calculated properties, or arbitrary pipeline
            # commands are constructed by the worker.
        }
        [void]$pipeline.AddParameter($n,$v)
    }
}
function WireValue($v,[int]$depth=0) {
    if ($depth -gt 8) { Fail 'unsupported_output_type' }
    if ($null -eq $v) { return @{kind='null';value=$null} }
    $t=$v.GetType()
    if ($v -is [string] -or $v -is [char]) { return @{kind='string';value=[string]$v} }
    if ($v -is [bool]) { return @{kind='boolean';value=$v} }
    if ($t.IsEnum) { return @{kind='enum';value=$v.ToString();native_type=$t.FullName} }
    if ($v -is [byte] -or $v -is [uint16] -or $v -is [uint32] -or $v -is [uint64]) { return @{kind='unsigned';value=$v.ToString([Globalization.CultureInfo]::InvariantCulture)} }
    if ($v -is [sbyte] -or $v -is [int16] -or $v -is [int32] -or $v -is [int64]) { return @{kind='integer';value=$v.ToString([Globalization.CultureInfo]::InvariantCulture)} }
    if ($v -is [float] -or $v -is [double]) {
        if ([double]::IsNaN($v) -or [double]::IsInfinity($v)) { Fail 'unsupported_output_type' }
        return @{kind='float';value=$v.ToString('R',[Globalization.CultureInfo]::InvariantCulture)}
    }
    if ($v -is [decimal]) { return @{kind='decimal';value=$v.ToString([Globalization.CultureInfo]::InvariantCulture)} }
    if ($v -is [datetime] -or $v -is [datetimeoffset]) { return @{kind='datetime';value=$v.ToString('o',[Globalization.CultureInfo]::InvariantCulture)} }
    if ($v -is [guid] -or $v -is [version]) { return @{kind=$t.Name.ToLowerInvariant();value=$v.ToString()} }
    if ($v -is [array]) {
        if ($v.Rank -ne 1 -or $v.Length -gt 10000) { Fail 'output_limit' }
        $a=[Collections.Generic.List[object]]::new()
        foreach ($i in $v) { $a.Add((WireValue $i ($depth+1))) }
        return @{kind='list';value=$a.ToArray()}
    }
    if ($v -is [Collections.IDictionary]) {
        if ($v.Count -gt 10000) { Fail 'output_limit' }
        $a=[Collections.Generic.List[object]]::new()
        foreach ($k in $v.Keys) {
            if ($k -isnot [string]) { Fail 'unsupported_output_type' }
            $a.Add(@{name=$k;value=(WireValue $v[$k] ($depth+1))})
        }
        return @{kind='record';value=$a.ToArray()}
    }
    if ($v -is [pscustomobject]) {
        $a=[Collections.Generic.List[object]]::new()
        foreach ($p in $v.PSObject.Properties) {
            if ($a.Count -ge 10000) { Fail 'output_limit' }
            $a.Add(@{name=$p.Name;value=(WireValue $p.Value ($depth+1))})
        }
        return @{kind='record';value=$a.ToArray()}
    }
    Fail 'unsupported_output_type'
}
# PowerShell hosting can wrap binding exceptions in MethodInvocationException.
# Walk the bounded exception chain; use typed exceptions, not message text.
function IsBindingFailure($record) {
    $e=$record.Exception
    for($i=0; $null -ne $e -and $i -lt 16; $i++) {
        if ($e -is [System.Management.Automation.ParameterBindingException]) { return $true }
        $e=$e.InnerException
    }
    return $false
}

function InvokeChecked([string]$failure) {
    $script:stage = $failure
    $result = $ps.Invoke()
    if ($ps.HadErrors -or $ps.Streams.Error.Count -ne 0) { Fail $failure }
    $ps.Commands.Clear()
    $ps.Streams.ClearStreams()
    return ,$result
}
try {
    $raw=[Console]::In.ReadToEnd().TrimStart([char]0xFEFF)
    if ($raw.Length -gt 1048576) { Fail 'request_limit' }
    $envlp=ConvertFrom-Json -InputObject $raw
    $request=ValueOf $envlp 'request'
    $policy=ValueOf $envlp 'policy'
    $verb=ValueOf $request 'verb'; $noun=ValueOf $request 'noun'
    $module=ValueOf $request 'module_name'
    $guid=ValueOf $request 'module_id'
    $version=ValueOf $request 'module_version'
    $parameters=ValueOf $request 'parameters'
    $select=ValueOf $request 'select'
    if ($verb -isnot [string] -or $noun -isnot [string] -or $verb -notmatch '^[A-Za-z]+$' -or $noun -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]*$') { Fail 'invalid_request' }
    $commandName=$verb+'-'+$noun
    if ($null -ne $guid) { $guid=[guid]::Parse($guid) }
    if ($null -ne $version) { $version=[version]::Parse($version) }
    $maxRows=ValueOf $policy 'max_rows'; $maxBytes=ValueOf $policy 'max_bytes'
    if ($maxRows -lt 1 -or $maxRows -gt 10000 -or $maxBytes -lt 1 -or $maxBytes -gt 16777216) { Fail 'invalid_request' }
    $admitted=[Collections.Generic.List[object]]::new()
    foreach ($entry in (ValueOf $policy 'modules')) {
        if (($null -eq $module -or $entry.name -ieq $module) -and @($entry.commands) -icontains $commandName) { $admitted.Add($entry) }
    }
    if ($admitted.Count -eq 0) { Fail 'execution_not_authorized' }
    $script:stage='worker_initialization_failed'
    $rs=[runspacefactory]::CreateRunspace([System.Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())
    $rs.Open()
    $rs.SessionStateProxy.SetVariable('PSModuleAutoLoadingPreference','None')
    $ps=[powershell]::Create()
    $ps.Runspace=$rs
    # Discover manifest metadata in the target runspace before command invocation.
    $candidates=[Collections.Generic.List[object]]::new()
    $installed=0; $identityMatch=0; $versionMatch=0
    foreach ($entry in $admitted) {
        $script:stage='module_discovery_failed'
        $path=$entry.manifest
        if ($path -isnot [string] -or $path -notmatch '^[A-Za-z]:\\' -or [IO.Path]::GetExtension($path) -ine '.psd1') { Fail 'execution_not_authorized' }
        try { $manifest=Get-Item -LiteralPath $path -ErrorAction Stop }
        catch [System.Management.Automation.ItemNotFoundException] { continue }
        if ($manifest.PSIsContainer) { Fail 'module_discovery_failed' }
        $installed++
        [void]$ps.AddCommand('Test-ModuleManifest').AddParameter('Path',$manifest.FullName).AddParameter('ErrorAction','Stop')
        $metadata=InvokeChecked 'module_discovery_failed'
        if ($metadata.Count -ne 1) { Fail 'module_discovery_failed' }
        $m=$metadata[0]
        if ($m.Name -ine $entry.name -or ($null -ne $guid -and $m.Guid -ne $guid)) { continue }
        $identityMatch++
        if ($null -ne $version -and $m.Version -ne $version) { continue }
        $versionMatch++
        # Manifest/dependency trust must be established by the operator and
        # deployment before this point; import can run module initialization.
        [void]$ps.AddCommand('Import-Module').AddParameter('Name',$manifest.FullName).AddParameter('PassThru').AddParameter('ErrorAction','Stop')
        $loaded=InvokeChecked 'module_import_failed'
        foreach ($lm in $loaded) {
            if ($lm.Name -ine $entry.name -or $lm.Guid -ne $m.Guid -or $lm.Version -ne $m.Version) { continue }
            foreach ($kv in $lm.ExportedCommands.GetEnumerator()) {
                if ($kv.Key -ine $commandName) { continue }
                $ci=$kv.Value
                if ($ci.CommandType -eq [System.Management.Automation.CommandTypes]::Cmdlet -or ($ci -is [System.Management.Automation.FunctionInfo] -and $ci.CmdletBinding)) {
                    $candidates.Add(@{command=$ci;metadata=$lm})
                }
            }
        }
    }
    if ($installed -eq 0) { Fail 'module_not_found' }
    if ($identityMatch -eq 0) { Fail 'module_identity_mismatch' }
    if ($versionMatch -eq 0) { Fail 'module_version_mismatch' }
    if ($candidates.Count -eq 0) { Fail 'cmdlet_not_found' }
    if ($candidates.Count -ne 1) { Fail 'cmdlet_ambiguous' }
    $chosen=$candidates[0]
    if ($null -ne $select) {
        # Select-Object is a fixed trusted host command, not content.
        $utility=Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1'
        [void]$ps.AddCommand('Import-Module').AddParameter('Name',$utility).AddParameter('PassThru').AddParameter('ErrorAction','Stop')
        $util=InvokeChecked 'worker_initialization_failed'
        if ($util.Count -ne 1 -or -not $util[0].ExportedCommands.ContainsKey('Select-Object')) { Fail 'worker_initialization_failed' }
        $selector=$util[0].ExportedCommands['Select-Object']
    }
    $script:stage='parameter_binding_failed'
    [void]$ps.AddCommand($chosen.command)
    if ($null -ne $parameters) { AddArguments $ps $parameters $false }
    if ($null -ne $select) { [void]$ps.AddCommand($selector); AddArguments $ps $select $true }
    $script:stage='cmdlet_execution_failed'
    # Initial prototype buffers Invoke output. A production worker must have
    # parent-enforced process/job limits and bounded streaming IPC.
    $result=$ps.Invoke()
    if ($ps.HadErrors -or $ps.Streams.Error.Count -ne 0) {
        foreach ($e in $ps.Streams.Error) { if (IsBindingFailure $e) { Fail 'parameter_binding_failed' } }
        Fail 'cmdlet_execution_failed'
    }
    if ($result.Count -gt $maxRows) { Fail 'output_limit' }
    $script:stage='output_projection_failed'
    $rows=[Collections.Generic.List[object]]::new()
    foreach ($item in $result) {
        $fields=[Collections.Generic.List[object]]::new()
        foreach ($prop in $item.PSObject.Properties) {
            if ($fields.Count -ge 10000) { Fail 'output_limit' }
            $fields.Add(@{name=$prop.Name;value=(WireValue $prop.Value)})
        }
        $rows.Add(@{value=$fields.ToArray()})
    }
    $response=@{status='success';module_name=$chosen.metadata.Name;module_id=$chosen.metadata.Guid.ToString();module_version=$chosen.metadata.Version.ToString();command=$chosen.command.Name;rows=$rows.ToArray()}
    $json=ConvertTo-Json -InputObject $response -Depth 32 -Compress
    if ([Text.Encoding]::UTF8.GetByteCount($json) -gt $maxBytes) { Fail 'output_limit' }
    [Console]::WriteLine($json)
} catch {
    # No raw exception message or authored parameter values in diagnostic.
    if ($script:stage -eq 'cmdlet_execution_failed' -and (IsBindingFailure $_)) { $script:stage='parameter_binding_failed' }
    [Console]::WriteLine((ConvertTo-Json -InputObject @{status='error';code=$script:stage;exception_type=$_.Exception.GetType().FullName;worker_line=$_.InvocationInfo.ScriptLineNumber;rows=@()} -Compress))
} finally {
    if ($null -ne $ps) { $ps.Dispose() }
    if ($null -ne $rs) { $rs.Dispose() }
}
