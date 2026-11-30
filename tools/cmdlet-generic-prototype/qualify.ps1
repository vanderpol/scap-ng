# One-shot local/runner qualification, no real host mutation.
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$root=Join-Path ([IO.Path]::GetTempPath()) ('ri-cmdlet-'+[guid]::NewGuid().ToString('N'))
$moduleDir=Join-Path $root 'RIQualification'
[void](New-Item -ItemType Directory -Path $moduleDir -Force)
try {
    $dll=Join-Path $moduleDir 'RIQualification.dll'
    $code=@'
using System;
using System.Management.Automation;
[Cmdlet(VerbsCommon.Get, "RIQualificationWitness")]
public sealed class WitnessCommand : PSCmdlet {
    [Parameter] public string Literal { get; set; }
    [Parameter] public int Count { get; set; }
    [Parameter] public SwitchParameter Fail { get; set; }
    protected override void ProcessRecord() {
        for(int i=0;i<Count;i++){
            var row=new PSObject();
            row.Properties.Add(new PSNoteProperty("Literal", Literal));
            row.Properties.Add(new PSNoteProperty("Index", i));
            row.Properties.Add(new PSNoteProperty("Large", UInt64.MaxValue));
            row.Properties.Add(new PSNoteProperty("Vector", new int[]{1,11}));
            WriteObject(row);
        }
        if(Fail) WriteError(new ErrorRecord(new InvalidOperationException("synthetic error"),"FixtureError",ErrorCategory.InvalidOperation,null));
    }
}
'@
    Add-Type -TypeDefinition $code -ReferencedAssemblies ([psobject].Assembly.Location) -OutputAssembly $dll
    $manifest=Join-Path $moduleDir 'RIQualification.psd1'
    $id=[guid]'c7ace36a-75c6-48c4-8f57-74c225e69d41'
    New-ModuleManifest -Path $manifest -RootModule 'RIQualification.dll' -ModuleVersion '1.2.3' -Guid $id -CmdletsToExport 'Get-RIQualificationWitness' -FunctionsToExport @() -AliasesToExport @() -VariablesToExport @()
    $worker=Join-Path $PSScriptRoot 'worker.ps1'
    function Arg($name,$kind,$value) { @{name=$name;argument=@{kind=$kind;value=$value}} }
    function Request {
        @{
            module_name='RIQualification';module_id=$null;module_version=$null;verb='Get';noun='RIQualificationWitness'
            parameters=@((Arg 'Literal' 'string' 'literal ; $([not code]) " quoted'),(Arg 'Count' 'integer' '2'))
            select=@((Arg 'Property' 'list' @(@{kind='string';value='Literal'},@{kind='string';value='Index'},@{kind='string';value='Large'},@{kind='string';value='Vector'})))
        }
    }
    $policy=@{max_rows=100;max_bytes=1048576;modules=@(@{name='RIQualification';manifest=$manifest;commands=@('Get-RIQualificationWitness','Get-RIAbsent')})}
    function Run($request,$p=$policy) {
        $payload=ConvertTo-Json -InputObject @{request=$request;policy=$p} -Depth 15 -Compress
        $start=[Diagnostics.ProcessStartInfo]::new()
        $start.FileName=Join-Path $PSHOME 'powershell.exe'
        $start.Arguments='-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+$worker+'"'
        $start.UseShellExecute=$false
        $start.RedirectStandardInput=$true; $start.RedirectStandardOutput=$true; $start.RedirectStandardError=$true
        $start.StandardOutputEncoding=[Text.UTF8Encoding]::new($false)
        $start.StandardErrorEncoding=[Text.UTF8Encoding]::new($false)
        $proc=[Diagnostics.Process]::Start($start)
        try {
            $out=$proc.StandardOutput.ReadToEndAsync();$err=$proc.StandardError.ReadToEndAsync()
            $proc.StandardInput.Write($payload);$proc.StandardInput.Close()
            if (-not $proc.WaitForExit(45000)) { $proc.Kill();$proc.WaitForExit();throw 'worker timeout' }
            if ($proc.ExitCode -ne 0) { throw ('worker process failure '+$proc.ExitCode) }
            return ConvertFrom-Json -InputObject ($out.GetAwaiter().GetResult())
        } finally { $proc.Dispose() }
    }
    function Check($r,$status,$code='') {
        if ($r.status -cne $status) { throw ('unexpected status: '+($r | ConvertTo-Json -Depth 5 -Compress)) }
        if ($status -eq 'error' -and ($r.code -cne $code -or @($r.rows).Count -ne 0)) { throw ('unexpected diagnostic: '+$r.code+' expected '+$code+' type='+$r.exception_type+' line='+$r.worker_line) }
        Write-Output ('PASS '+$status+' '+$code)
    }
    $q=Request;$r=Run $q;Check $r 'success'
    if (@($r.rows).Count -ne 2 -or $r.module_version -cne '1.2.3' -or $r.module_id -ine $id.ToString()) { throw 'identity or row cardinality mismatch' }
    $fields=@{};foreach($f in $r.rows[0].value){$fields[$f.name]=$f.value}
    if ($fields.Literal.value -cne $q.parameters[0].argument.value -or $fields.Large.value -cne '18446744073709551615' -or $fields.Large.kind -cne 'unsigned' -or $fields.Vector.value.Count -ne 2) {throw 'typed evidence mismatch'}
    $q=Request;$q.module_id=$id.ToString();$q.module_version='1.2.3';Check (Run $q) 'success'
    $q=Request;$q.noun='RIAbsent';Check (Run $q) 'error' 'cmdlet_not_found'
    $q=Request;$q.module_id=[guid]::Empty.ToString();Check (Run $q) 'error' 'module_identity_mismatch'
    $q=Request;$q.module_version='99.0.0';Check (Run $q) 'error' 'module_version_mismatch'
    $q=Request;$p=@{max_rows=100;max_bytes=1048576;modules=@(@{name='RIQualification';manifest=(Join-Path $root 'Absent.psd1');commands=@('Get-RIQualificationWitness')})};Check (Run $q $p) 'error' 'module_not_found'
    $q=Request;$q.parameters=@((Arg 'Count' 'integer' '0'));Check (Run $q) 'success'
    $r=Run $q;if(@($r.rows).Count -ne 0){throw 'empty population mismatch'}
    $q=Request;$q.parameters+=Arg 'Fail' 'boolean' $true;Check (Run $q) 'error' 'cmdlet_execution_failed'
    $q=Request;$q.parameters+=Arg 'NonexistentParameter' 'string' 'x';Check (Run $q) 'error' 'parameter_binding_failed'
    $q=Request;$q.select=@((Arg 'Property' 'string' '*'));Check (Run $q) 'error' 'unsupported_selection'
    $q=Request;$q.noun='Unauthorized';Check (Run $q) 'error' 'execution_not_authorized'
    $q=Request;$q.select+=Arg 'First' 'integer' '1';$r=Run $q;Check $r 'success';if(@($r.rows).Count -ne 1){throw 'Select-Object First mismatch'}
    Write-Output 'Generic cmdlet discovery and invocation fixture PASS'
} finally { Remove-Item -LiteralPath $root -Recurse -Force }
