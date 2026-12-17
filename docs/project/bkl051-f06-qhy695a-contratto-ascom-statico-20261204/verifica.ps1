param(
    [Parameter(Mandatory=$true)][string]$AscomRoot,
    [Parameter(Mandatory=$true)][string]$Report
)
$ErrorActionPreference='Stop'
$readerType=[System.Reflection.Metadata.PEReaderExtensions]
$tokenType=[System.Reflection.Metadata.Ecma335.MetadataTokens]
$fmt=[System.Text.Encoding]::ASCII
$opcodes=@{}
foreach($item in [Reflection.Emit.OpCodes].GetFields([Reflection.BindingFlags]'Public,Static')){
    if($item.FieldType -ne [Reflection.Emit.OpCode]){continue}
    $op=$item.GetValue($null)
    $opcodes[([int]$op.Value -band 65535)]=$op
}
function Inspect-Native($Path){
    $stream=[IO.File]::OpenRead($Path)
    $pe=[System.Reflection.PortableExecutable.PEReader]::new($stream)
    try{
        if($pe.PEHeaders.CoffHeader.Machine -ne 'Amd64' -or $pe.HasMetadata){throw 'DLL nativa non AMD64.'}
        $directory=$pe.PEHeaders.PEHeader.ExportTableDirectory
        $reader=$pe.GetSectionData($directory.RelativeVirtualAddress).GetReader()
        $reader.Offset=24
        $count=$reader.ReadUInt32()
        $null=$reader.ReadUInt32()
        $rva=$reader.ReadUInt32()
        if($count -lt 1 -or $count -gt 10000){throw 'Censimento export inatteso.'}
        $addresses=$pe.GetSectionData([int]$rva).GetReader()
        $names=@(
            for($i=0;$i -lt $count;$i++){
                $offset=$addresses.ReadUInt32()
                $value=$pe.GetSectionData([int]$offset).GetReader()
                $bytes=[Collections.Generic.List[byte]]::new()
                while($true){
                    $b=$value.ReadByte()
                    if($b -eq 0){break}
                    if($bytes.Count -ge 512){throw 'Nome export troppo lungo.'}
                    $bytes.Add($b)
                }
                $fmt.GetString($bytes.ToArray())
            }
        )
        [ordered]@{
            machine=[string]$pe.PEHeaders.CoffHeader.Machine
            names=$names
            sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()
        }
    }finally{$pe.Dispose();$stream.Dispose()}
}
function Resolve-Call($Meta,[int]$Token){
    $h=$tokenType::EntityHandle($Token)
    switch([string]$h.Kind){
        'MethodDefinition' {
            $d=$Meta.GetMethodDefinition([System.Reflection.Metadata.MethodDefinitionHandle]$h)
            $type=$Meta.GetTypeDefinition($d.GetDeclaringType())
            return "$($Meta.GetString($type.Name)).$($Meta.GetString($d.Name))"
        }
        'MemberReference' {
            $d=$Meta.GetMemberReference([System.Reflection.Metadata.MemberReferenceHandle]$h)
            $p=$d.Parent
            $owner=if($p.Kind -eq 'TypeReference'){
                $Meta.GetString($Meta.GetTypeReference([System.Reflection.Metadata.TypeReferenceHandle]$p).Name)
            }elseif($p.Kind -eq 'TypeDefinition'){
                $Meta.GetString($Meta.GetTypeDefinition([System.Reflection.Metadata.TypeDefinitionHandle]$p).Name)
            }else{[string]$p.Kind}
            return "$owner.$($Meta.GetString($d.Name))"
        }
        'MethodSpecification' {
            $underlying=$Meta.GetMethodSpecification([System.Reflection.Metadata.MethodSpecificationHandle]$h).Method
            return Resolve-Call $Meta ($tokenType::GetToken($underlying))
        }
        default{throw "Operando CIL inatteso: $($h.Kind)"}
    }
}
function Read-Calls($Pe,$Meta,$Method){
    $calls=[Collections.Generic.List[string]]::new()
    $constants=[Collections.Generic.List[int]]::new()
    $fields=[Collections.Generic.List[string]]::new()
    $strings=[Collections.Generic.List[string]]::new()
    if($Method.RelativeVirtualAddress -eq 0){return @{calls=@();int32Constants=@();throwOpcode=$false}}
    $b=$readerType::GetMethodBody($Pe,$Method.RelativeVirtualAddress).GetILBytes()
    $throw=$false
    $i=0
    while($i -lt $b.Length){
        $code=[int]$b[$i]
        $i++
        if($code -eq 254){$code=65024+[int]$b[$i];$i++}
        if(!$opcodes.ContainsKey($code)){throw ('Opcode CIL sconosciuto 0x{0:X}' -f $code)}
        $op=$opcodes[$code]
        if($op.Name -eq 'throw'){$throw=$true}
        if($op.Name -match '^ldc\.i4\.([0-8])$'){$constants.Add([int]$Matches[1])}
        if($op.Name -eq 'ldc.i4.s'){
            $v=[int]$b[$i]
            if($v -ge 128){$v-=256}
            $constants.Add($v)
        }
        if($op.Name -eq 'ldc.i4'){$constants.Add([BitConverter]::ToInt32($b,$i))}
        if($op.Name -in 'call','callvirt','newobj'){
            $calls.Add((Resolve-Call $Meta ([BitConverter]::ToInt32($b,$i))))
        }
        if($op.Name -in 'ldfld','ldflda','stfld','ldsfld','stsfld'){
            $handle=$tokenType::Handle([BitConverter]::ToInt32($b,$i))
            if($handle.Kind -eq 'FieldDefinition'){
                $field=$Meta.GetFieldDefinition([System.Reflection.Metadata.FieldDefinitionHandle]$handle)
                $fields.Add($Meta.GetString($field.Name))
            }
        }
        if($op.Name -eq 'ldstr'){
            $handle=$tokenType::Handle([BitConverter]::ToInt32($b,$i))
            $strings.Add($Meta.GetUserString([System.Reflection.Metadata.UserStringHandle]$handle))
        }
        $i+=switch([string]$op.OperandType){
            'InlineNone'{0}
            {$_ -in 'ShortInlineBrTarget','ShortInlineI','ShortInlineVar'}{1}
            'InlineVar'{2}
            {$_ -in 'InlineBrTarget','InlineField','InlineI','InlineMethod','InlineSig','InlineString','InlineTok','InlineType','ShortInlineR'}{4}
            {$_ -in 'InlineI8','InlineR'}{8}
            'InlineSwitch'{4*(1+[BitConverter]::ToInt32($b,$i))}
            default{throw "Operando CIL non supportato: $_"}
        }
    }
    if($i -ne $b.Length){throw 'Offset finale CIL difforme.'}
    [ordered]@{calls=@($calls|Sort-Object -Unique);int32Constants=@($constants|Sort-Object -Unique);fields=@($fields|Sort-Object -Unique);strings=@($strings|Sort-Object -Unique);throwOpcode=$throw}
}
$variants=@(
    @{assembly='ASCOM.QHYCCD.Camera.dll';expected='eb2664577b8f8f3a4cfb038feb0d961ecb80b9bb239f110fb66223b7da74c328';dll='qhyccd1.dll'},
    @{assembly='ASCOM.QHYCCD_CAM2.Camera.dll';expected='74d36783be10957b67bad8c46d6de966b20fc2ed3fe5f61627828a127252975c';dll='qhyccd2.dll'},
    @{assembly='ASCOM.QHYCCD_GUIDER.Camera.dll';expected='3566f252eb741f3da087d5bef7b46deca7fbb6e11f7c4d74e3cf44d56437e3ce';dll='qhyccdguider.dll'}
)
$required=@('get_Connected','set_Connected','get_CanSetCCDTemperature','get_CCDTemperature','get_CoolerOn','set_CoolerOn',
    'get_SetCCDTemperature','set_SetCCDTemperature','get_Gain','set_Gain','get_GainMin','get_GainMax',
    'get_Offset','set_Offset','get_OffsetMin','get_OffsetMax','get_BinX','set_BinX','get_BinY','set_BinY',
    'get_ImageReady','get_ImageArray','get_LastExposureStartTime','get_LastExposureDuration',
    'get_SensorName','StartExposure','StopExposure','AbortExposure')
$records=foreach($variant in $variants){
    $assembly=Join-Path $AscomRoot $variant.assembly
    $pin=(Get-FileHash -LiteralPath $assembly).Hash.ToLowerInvariant()
    if($pin -cne $variant.expected){throw 'Assembly QHY diverso dal pacchetto congelato.'}
    $native=Inspect-Native (Join-Path $AscomRoot "x64\$($variant.dll)")
    if($native.sha256 -cne 'c84866c9cd7c0d5213d407d0dc65fc156408aa4b71bf513ce0d7b71f3418fbbc'){
        throw 'SDK x64 diverso dal pacchetto congelato.'
    }
    $stream=[IO.File]::OpenRead($assembly)
    $pe=[System.Reflection.PortableExecutable.PEReader]::new($stream)
    try{
        $m=$readerType::GetMetadataReader($pe)
        $control=[ordered]@{}
        $methods=[ordered]@{}
        $workers=[ordered]@{}
        $imports=[Collections.Generic.List[string]]::new()
        $interfaces=[Collections.Generic.List[string]]::new()
        foreach($th in $m.TypeDefinitions){
            $t=$m.GetTypeDefinition($th)
            $name=$m.GetString($t.Name)
            if($name -eq 'CONTROL_ID'){
                foreach($fh in $t.GetFields()){
                    $fd=$m.GetFieldDefinition($fh)
                    $field=$m.GetString($fd.Name)
                    if($field -notin 'CONTROL_GAIN','CONTROL_OFFSET','CONTROL_EXPOSURE','CONTROL_CURTEMP','CONTROL_CURPWM','CONTROL_COOLER'){continue}
                    $constant=$m.GetConstant($fd.GetDefaultValue())
                    $control[$field]=$m.GetBlobReader($constant.Value).ReadInt32()
                }
            }
            if($name -eq 'Camera'){
                foreach($ih in $t.GetInterfaceImplementations()){
                    $id=$m.GetInterfaceImplementation($ih).Interface
                    if($id.Kind -ne 'TypeReference'){continue}
                    $ref=$m.GetTypeReference([System.Reflection.Metadata.TypeReferenceHandle]$id)
                    $interfaces.Add($m.GetString($ref.Namespace)+'.'+$m.GetString($ref.Name))
                }
            }
            foreach($mh in $t.GetMethods()){
                $method=$m.GetMethodDefinition($mh)
                if($name -eq 'Camera' -and ($key=$m.GetString($method.Name)) -cin $required){
                    if($methods.Contains($key)){throw "Accessor duplicato: $key"}
                    $methods[$key]=Read-Calls $pe $m $method
                }
                if($m.GetString($method.Name) -match '^<StartExposure>b__'){$workers[$m.GetString($method.Name)]=Read-Calls $pe $m $method}
                $import=$method.GetImport()
                if($import.Module.IsNil){continue}
                $dll=$m.GetString($m.GetModuleReference($import.Module).Name)
                if($dll -ieq $variant.dll){$imports.Add($m.GetString($import.Name))}
            }
        }
        if($methods.Count -ne $required.Count -or 'ASCOM.DeviceInterface.ICameraV3' -cnotin $interfaces){
            throw 'Interfaccia Camera o elenco metodi difforme.'
        }
        $timeGetter=$methods['get_LastExposureStartTime']
        if('DateTime.get_UtcNow' -cnotin $timeGetter.calls -or 'cameraImageReady' -cnotin $timeGetter.fields -or
           'yyyy-MM-ddTHH:mm:ss' -cnotin $timeGetter.strings -or @($timeGetter.fields).Count -ne 1 -or
           @($timeGetter.calls|Where-Object {$_ -notin 'DateTime.get_UtcNow','DateTime.ToString','InvalidOperationException..ctor'}).Count -ne 0){
            throw 'Implementazione timestamp ASCOM diversa dal riscontro.'
        }
        $importSet=@($imports|Sort-Object -Unique)
        $missing=@($importSet|Where-Object {$_ -cnotin $native.names})
        if($missing.Count -ne 0 -or $importSet.Count -lt 34){
            throw "Import SDK non verificati per $($variant.assembly): $missing"
        }
        $references=@(foreach($a in $m.AssemblyReferences){
            $an=$m.GetAssemblyReference($a)
            [ordered]@{name=$m.GetString($an.Name);version=[string]$an.Version}
        })
        [ordered]@{
            assembly=$variant.assembly;assemblySha256=$pin;interfaces=@($interfaces)
            clrFlags=[string]$pe.PEHeaders.CorHeader.Flags;references=$references
            nativeDll=$variant.dll;nativeSha256=$native.sha256;nativeMachine=$native.machine
            nativeNamedExports=$native.names.Count;qhyPInvokeNames=$importSet
            missingQhyPInvokeNames=$missing;sdkControlIds=$control;cameraMethods=$methods;cameraExposureWorkers=$workers
        }
    }finally{$pe.Dispose();$stream.Dispose()}
}
$result=[ordered]@{
    schema='BKL051_F06_QHY695A_ASCOM_STATIC_CONTRACT_V1'
    assemblies=@($records)
    inspectedMetadataOnly=$true
    interfaceRegistrationVerified=$false
    hardwareControlsVerified=$false
    exposureStartPropertyClockSource='host_utc_read_at_getter'
    exposureStartPropertyFormat='yyyy-MM-ddTHH:mm:ss'
    frameTimeProvenanceVerified=$false
    cameraAcquired=$false
    nativeAdmissionRequested=$false
    scientificClosures=0
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 15)+[char]10)
$handle=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$handle.Write($bytes,0,$bytes.Length);$handle.Flush($true)}finally{$handle.Dispose()}
